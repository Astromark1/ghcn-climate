import pandas as pd
import os
# Anagrafica stazioni (formato a larghezza fissa)
stations = pd.read_fwf(
    "data/raw/ghcnd-stations.txt",
    colspecs=[(0, 11), (12, 20), (21, 30), (31, 37), (38, 40), (41, 71)],
    names=["id", "lat", "lon", "elev", "state", "name"],
)
print(stations.head())
print(len(stations), "stazioni")

# Osservazioni 2023: il file non ha intestazione, e lo leggiamo a pezzi
cols = ["id", "date", "element", "value", "m_flag", "q_flag", "s_flag", "obs_time"]
chunks = pd.read_csv(
    "data/raw/2023.csv.gz",
    names=cols,
    usecols=["id", "date", "element", "value", "q_flag"],
    chunksize=1_000_000,
)

parts = []
for chunk in chunks:
    # i primi 2 caratteri dell'ID sono il codice paese; esempio: "IT"
    sel = chunk[chunk["id"].str.startswith("IT") & chunk["element"].isin(["TMAX", "TMIN", "PRCP"])]
    parts.append(sel)

df = pd.concat(parts)
print(df.head(10))
print(df["element"].value_counts())
print("righe con flag di qualità:", df["q_flag"].notna().sum())

# 1) Stazioni italiane presenti nell'anagrafica
it_stations = stations[stations["id"].str.startswith("IT")]
print(len(it_stations), "stazioni IT in anagrafica")

# 2) Stazioni italiane che hanno almeno una riga nel 2023
print(df["id"].nunique(), "stazioni IT con dati 2023")

# 3) Stazioni italiane che hanno almeno 300 giorni di TMAX
giorni_tmax = df[df["element"] == "TMAX"].groupby("id")["date"].nunique()
print((giorni_tmax >= 300).sum(), "stazioni con almeno 300 giorni di TMAX")

## 4) Stazioni selezionate
selected = giorni_tmax[giorni_tmax >= 300].index

os.makedirs("data/processed", exist_ok=True)
sel_stations = stations[stations["id"].isin(selected)]
sel_stations.to_csv("data/processed/it_stations_selected.csv", index=False)
print(len(sel_stations), "stazioni salvate")
print(sel_stations.head())

