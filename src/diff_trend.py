import os

import pandas as pd
from dotenv import load_dotenv
from scipy import stats
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(os.environ["DATABASE_URL"])
PISA, TRAPANI = "ITM00016158", "ITM00016429"


def diff_trend(view, start=1966):
    with engine.connect() as conn:
        d = pd.read_sql(text(f"SELECT station_id, year, tavg_mean FROM {view}"), conn)
    d["tavg_mean"] = d["tavg_mean"].astype(float)
    w = d.pivot(index="year", columns="station_id", values="tavg_mean").dropna()
    diff = (w[PISA] - w[TRAPANI])[w.index >= start]

    fit = stats.linregress(diff.index, diff.values)
    t = stats.t.ppf(0.975, len(diff) - 2)

    # autocorrelazione lag 1 dei residui, solo su anni consecutivi
    res = pd.Series(diff.values - (fit.intercept + fit.slope * diff.index.values),
                    index=diff.index)
    nxt = res.copy()
    nxt.index = nxt.index - 1
    r1 = pd.concat([res, nxt], axis=1, join="inner").dropna().corr().iloc[0, 1]

    return {"dati": view, "anni": len(diff),
            "pendenza_diff": round(fit.slope * 10, 2),
            "ci95": round(t * fit.stderr * 10, 2),
            "p_value": round(fit.pvalue, 4),
            "r1_residui": round(r1, 2)}


rows = [diff_trend("annual_tavg_raw"), diff_trend("annual_tavg")]
print("Pendenza di (Pisa - Trapani), °C per decennio, dal 1966")
print(pd.DataFrame(rows).to_string(index=False))