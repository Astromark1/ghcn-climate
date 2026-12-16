import argparse
import os
import time
from datetime import date

import pandas as pd
import requests
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(os.environ["DATABASE_URL"])

URL = "https://www.ncei.noaa.gov/access/services/data/v1"
STATIONS = {"ITM00016429": "Trapani", "ITM00016158": "Pisa"}
VARS = ["tavg", "tmax", "prcp"]


def fetch(station_id, start, end, retries=3, wait=2):
    """Scarica i giorni di una stazione dall'API NCEI, con retry."""
    params = {
        "dataset": "daily-summaries",
        "stations": station_id,
        "startDate": start,
        "endDate": end,
        "dataTypes": "TAVG,TMAX,PRCP",
        "units": "metric",
        "format": "json",
    }
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(URL, params=params, timeout=120)
            r.raise_for_status()
            data = r.json()
            break
        except (requests.RequestException, ValueError) as e:
            print(f"  tentativo {attempt}/{retries} fallito ({e})")
            time.sleep(wait * attempt)
    else:
        raise RuntimeError(f"Download fallito per {station_id}")

    if not data:
        return pd.DataFrame(columns=["date"] + VARS)

    df = pd.DataFrame(data).rename(
        columns={"DATE": "date", "TAVG": "tavg", "TMAX": "tmax", "PRCP": "prcp"}
    )
    df = df.reindex(columns=["date"] + VARS)           # colonne assenti -> NaN
    df["date"] = pd.to_datetime(df["date"])
    df[VARS] = df[VARS].apply(pd.to_numeric, errors="coerce")   # testo -> numeri
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2023-01-01")
    ap.add_argument("--end", default=str(date.today()))
    ap.add_argument("--insert", action="store_true",
                    help="inserisce nel DB i giorni successivi all'ultimo presente")
    args = ap.parse_args()

    for sid, name in STATIONS.items():
        print(f"\n=== {name} ({sid}), {args.start} -> {args.end} ===")
        api = fetch(sid, args.start, args.end)
        print(f"API: {len(api)} giorni")

        with engine.connect() as conn:
            db = pd.read_sql(
                text("SELECT date, tavg, tmax, prcp FROM observations "
                     "WHERE station_id = :sid AND date BETWEEN :s AND :e"),
                conn, params={"sid": sid, "s": args.start, "e": args.end},
                parse_dates=["date"],
            )
            last = conn.execute(
                text("SELECT MAX(date) FROM observations WHERE station_id = :sid"),
                {"sid": sid},
            ).scalar()
        print(f"DB:  {len(db)} giorni nella stessa finestra; ultimo giorno nel DB: {last}")

        # Confronto giorno per giorno (tolleranza 0,05: i valori hanno 1 decimale)
        m = api.merge(db, on="date", how="outer", suffixes=("_api", "_db"))
        for v in VARS:
            a, d = m[f"{v}_api"], m[f"{v}_db"]
            both = a.notna() & d.notna()
            n_diff = ((a[both] - d[both]).abs() > 0.05).sum()
            print(f"  {v.upper()}: confrontabili {both.sum()}, diversi {n_diff}, "
                  f"solo API {(a.notna() & d.isna()).sum()}, "
                  f"solo DB {(a.isna() & d.notna()).sum()}")

        # Giorni più recenti dell'ultimo presente nel DB
        new = api[api["date"] > pd.Timestamp(last)] if last is not None else api
        print(f"  giorni dell'API successivi al {last}: {len(new)}")

        if args.insert and len(new):
            rows = [
                {"sid": sid, "date": r.date.date(),
                 "tavg": None if pd.isna(r.tavg) else float(r.tavg),
                 "tmax": None if pd.isna(r.tmax) else float(r.tmax),
                 "prcp": None if pd.isna(r.prcp) else float(r.prcp)}
                for r in new.itertuples()
            ]
            with engine.begin() as conn:
                conn.execute(
                    text("INSERT INTO observations (station_id, date, tavg, tmax, prcp) "
                         "VALUES (:sid, :date, :tavg, :tmax, :prcp) "
                         "ON CONFLICT (station_id, date) DO NOTHING"),
                    rows,
                )
            print(f"  inseriti {len(rows)} giorni")


if __name__ == "__main__":
    main()