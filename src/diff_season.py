import os

import pandas as pd
from dotenv import load_dotenv
from scipy import stats
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(os.environ["DATABASE_URL"])
PISA, TRAPANI = "ITM00016158", "ITM00016429"

with engine.connect() as conn:
    d = pd.read_sql(
        text("SELECT station_id, date, tavg FROM observations_clean WHERE tavg IS NOT NULL"),
        conn,
    )
d["date"] = pd.to_datetime(d["date"])
d["tavg"] = d["tavg"].astype(float)
d["month"] = d["date"].dt.month
SEASON = {12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM",
          6: "JJA", 7: "JJA", 8: "JJA", 9: "SON", 10: "SON", 11: "SON"}
d["season"] = d["month"].map(SEASON)
d["syear"] = d["date"].dt.year + (d["month"] == 12).astype(int)  # dicembre conta per l'anno dopo


def diff_slope(w, start):
    diff = (w[PISA] - w[TRAPANI]).dropna()
    diff = diff[diff.index >= start]
    fit = stats.linregress(diff.index, diff.values)
    t = stats.t.ppf(0.975, len(diff) - 2)
    return len(diff), round(fit.slope * 10, 2), round(t * fit.stderr * 10, 2)


rows = []

# A) differenza annuale, al variare dell'anno di partenza
ann = (d.groupby(["station_id", d["date"].dt.year.rename("year")])["tavg"]
         .agg(["mean", "count"]).reset_index())
ann = ann[ann["count"] >= 300]
w = ann.pivot(index="year", columns="station_id", values="mean")
for start in [1966, 1976, 1986, 1996]:
    n, s, ci = diff_slope(w, start)
    rows.append({"periodo": "anno", "da": start, "anni": n, "pendenza_diff": s, "ci95": ci})

# B) differenza per stagione, dal 1966 (stagioni con almeno 80 giorni)
sea = (d.groupby(["station_id", "season", "syear"])["tavg"]
         .agg(["mean", "count"]).reset_index())
sea = sea[sea["count"] >= 80]
for season in ["DJF", "MAM", "JJA", "SON"]:
    g = sea[sea["season"] == season]
    w = g.pivot(index="syear", columns="station_id", values="mean")
    n, s, ci = diff_slope(w, 1966)
    rows.append({"periodo": season, "da": 1966, "anni": n, "pendenza_diff": s, "ci95": ci})

print("Pendenza di (Pisa - Trapani), °C per decennio")
print(pd.DataFrame(rows).to_string(index=False))