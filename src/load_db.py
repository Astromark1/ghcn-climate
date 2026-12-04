import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()
engine = create_engine(os.environ["DATABASE_URL"])

ROLES = {"ITM00016429": "main", "ITM00016158": "control"}   # Trapani, Pisa

# Stazioni (anagrafica a larghezza fissa)
stations = pd.read_fwf(
    "data/raw/ghcnd-stations.txt",
    colspecs=[(0, 11), (12, 20), (21, 30), (31, 37), (38, 40), (41, 71)],
    names=["id", "lat", "lon", "elev_m", "state", "name"],
)
stations = stations[stations["id"].isin(ROLES)].copy()
stations["role"] = stations["id"].map(ROLES)
stations = stations[["id", "name", "lat", "lon", "elev_m", "role"]]

# Osservazioni: solo TAVG, TMAX, PRCP delle due stazioni
obs = pd.read_csv("data/processed/observations.csv", parse_dates=["date"])
obs = obs[obs["id"].isin(ROLES)].rename(
    columns={"id": "station_id", "TAVG": "tavg", "TMAX": "tmax", "PRCP": "prcp"}
)[["station_id", "date", "tavg", "tmax", "prcp"]]

# Flag di qualità
flags = pd.read_csv("data/processed/quality_flags.csv", parse_dates=["start", "end"])
flags = flags.rename(
    columns={"id": "station_id", "variable": "variable",
             "start": "start_date", "end": "end_date"}
)[["station_id", "variable", "start_date", "end_date", "reason"]]

with engine.begin() as conn:
    conn.exec_driver_sql(open("sql/schema.sql").read())
    stations.to_sql("stations", conn, if_exists="append", index=False)
    obs.to_sql("observations", conn, if_exists="append", index=False,
               method="multi", chunksize=5000)
    flags.to_sql("quality_flags", conn, if_exists="append", index=False)

print(len(stations), "stazioni,", len(obs), "osservazioni,", len(flags), "flag caricati")