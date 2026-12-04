import pandas as pd

obs = pd.read_csv("data/processed/observations.csv", parse_dates=["date"])

# Finestre sospette: (stazione, variabile, inizio, fine, motivo)
FLAGS = [
    ("ITM00016429", "TAVG", "2008-01-01", "2010-12-31",
     "TMAX-TAVG anomalo: calo graduale e ritorno brusco nel 2011"),
    ("ITM00016429", "TMAX", "2008-01-01", "2010-12-31",
     "TMAX-TAVG anomalo: calo graduale e ritorno brusco nel 2011"),
    ("ITM00016158", "TMAX", "1973-01-01", "1976-12-31",
     "TMAX-TAVG alto, rientra nel 1977"),
]

flags = pd.DataFrame(FLAGS, columns=["id", "variable", "start", "end", "reason"])
flags[["start", "end"]] = flags[["start", "end"]].apply(pd.to_datetime)
flags.to_csv("data/processed/quality_flags.csv", index=False)

# Una colonna booleana per variabile: True se il valore cade in una finestra sospetta
for var in ["TAVG", "TMAX"]:
    obs[f"{var}_suspect"] = False
    for _, f in flags[flags["variable"] == var].iterrows():
        mask = (obs["id"] == f["id"]) & obs["date"].between(f["start"], f["end"])
        obs.loc[mask, f"{var}_suspect"] = True

obs.to_csv("data/processed/observations_flagged.csv", index=False)
print(obs[["TAVG_suspect", "TMAX_suspect"]].sum(), "righe segnalate")
print(flags)