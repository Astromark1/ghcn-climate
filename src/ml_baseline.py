import os

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(os.environ["DATABASE_URL"])
rng = np.random.default_rng(0)

NAMES = {"ITM00016429": "Trapani (main)", "ITM00016158": "Pisa (control)"}
START = "1966-01-01"
SPLIT = "2015-01-01"   # addestramento: prima di questa data; test: da qui in poi
FEATURES = ["a1", "a2", "a3", "a7", "sin", "cos", "year"]

with engine.connect() as conn:
    obs = pd.read_sql(
        text("SELECT station_id, date, tavg FROM observations_clean WHERE date >= :s"),
        conn, params={"s": START}, parse_dates=["date"],
    )
obs["tavg"] = obs["tavg"].astype(float)


def climatology(s_train, half=7):
    """Media di TAVG per giorno dell'anno, solo sull'addestramento, lisciata."""
    doy = np.minimum(s_train.index.dayofyear, 365)
    mean = s_train.groupby(doy).mean().reindex(range(1, 366))
    ext = pd.concat([mean.iloc[-half:], mean, mean.iloc[:half]])   # finestra circolare
    smooth = ext.rolling(2 * half + 1, center=True, min_periods=1).mean().iloc[half:-half]
    smooth.index = range(1, 366)
    return smooth


def build(g):
    s = g.set_index("date")["tavg"].asfreq("D")      # calendario completo, NaN dove manca
    clim = climatology(s[s.index < SPLIT])           # nessuna informazione dal test
    doy = np.minimum(s.index.dayofyear, 365)
    c = pd.Series(clim.reindex(doy).values, index=s.index)
    anom = s - c

    d = pd.DataFrame(index=s.index)
    d["a1"] = anom.shift(1)                          # solo informazioni fino a ieri
    d["a2"] = anom.shift(2)
    d["a3"] = anom.shift(3)
    d["a7"] = anom.shift(1).rolling(7, min_periods=5).mean()
    d["sin"] = np.sin(2 * np.pi * doy / 365)
    d["cos"] = np.cos(2 * np.pi * doy / 365)
    d["year"] = s.index.year + s.index.dayofyear / 365 - 1990
    d["y_anom"] = anom
    d["clim"] = c
    d["y"] = s
    d["prev"] = s.shift(1)
    return d.dropna()


def metrics(y, pred):
    e = pred - y
    return {"RMSE": np.sqrt((e ** 2).mean()), "MAE": e.abs().mean(), "bias": e.mean()}


def rmse_gain_ci(y, p_ref, p_new, n_boot=2000):
    """RMSE(riferimento) - RMSE(nuovo), con intervallo 95% da bootstrap a blocchi mensili."""
    df = pd.DataFrame({"ref": (p_ref - y) ** 2, "new": (p_new - y) ** 2})
    g = df.groupby(df.index.to_period("M"))
    ref, new, n = g["ref"].sum().values, g["new"].sum().values, g.size().values
    idx = rng.integers(0, len(n), size=(n_boot, len(n)))
    tot = n[idx].sum(axis=1)
    gains = np.sqrt(ref[idx].sum(axis=1) / tot) - np.sqrt(new[idx].sum(axis=1) / tot)
    point = np.sqrt(ref.sum() / n.sum()) - np.sqrt(new.sum() / n.sum())
    return point, np.percentile(gains, [2.5, 97.5])


rows = []
for sid, g in obs.groupby("station_id"):
    d = build(g)
    train, test = d[d.index < SPLIT], d[d.index >= SPLIT]
    print(f"\n{NAMES[sid]}: {len(train)} giorni di addestramento, {len(test)} di test")

    preds = {
        "Climatologia": test["clim"],
        "Persistenza (ieri)": test["prev"],
    }
    models = {}
    for name, model in [("Ridge", Ridge(alpha=1.0)),
                        ("Gradient boosting", HistGradientBoostingRegressor(random_state=0))]:
        model.fit(train[FEATURES], train["y_anom"])      # <-- addestramento
        models[name] = model
        preds[name] = test["clim"] + model.predict(test[FEATURES])

    print("  pesi Ridge:", dict(zip(FEATURES, models["Ridge"].coef_.round(3))))
    print("  iterazioni del boosting:", models["Gradient boosting"].n_iter_)
    for name in ["Ridge", "Gradient boosting"]:
        gain, (lo, hi) = rmse_gain_ci(test["y"], preds["Persistenza (ieri)"], preds[name])
        print(f"  RMSE persistenza - {name}: {gain:.2f} °C (IC 95%: {lo:.2f} / {hi:.2f})")

    for name, p in preds.items():
        rows.append({"stazione": NAMES[sid], "modello": name,
                     **{k: round(v, 2) for k, v in metrics(test["y"], p).items()}})

print("\nErrore sulla temperatura media giornaliera (°C), periodo di test")
print(pd.DataFrame(rows).to_string(index=False))