import os

import matplotlib.pyplot as plt
import pandas as pd
from dotenv import load_dotenv
from scipy import stats
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(os.environ["DATABASE_URL"])

NAMES = {"ITM00016429": "Trapani (main)", "ITM00016158": "Pisa (control)"}


import os

import matplotlib.pyplot as plt
import pandas as pd
from dotenv import load_dotenv
from scipy import stats
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(os.environ["DATABASE_URL"])

NAMES = {"ITM00016429": "Trapani (main)", "ITM00016158": "Pisa (control)"}


def run(sql):
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn)


raw = run("SELECT station_id, year, tavg_mean FROM annual_tavg_raw")
anom = run("SELECT station_id, year, anomaly FROM tavg_anomaly")
raw["tavg_mean"] = raw["tavg_mean"].astype(float)
anom["anomaly"] = anom["anomaly"].astype(float)


def trend(d):
    r = stats.linregress(d["year"], d["tavg_mean"])
    t = stats.t.ppf(0.975, len(d) - 2)
    return r.slope * 10, t * r.stderr * 10, len(d)


# Pendenza con intervallo di confidenza al 95%, al variare dell'anno di partenza
rows = []
for sid, g in raw.groupby("station_id"):
    for start in [1966, 1976, 1986, 1996]:
        slope, ci, n = trend(g[g["year"] >= start])
        rows.append({"stazione": NAMES[sid], "da": start, "anni": n,
                     "pendenza": round(slope, 2), "ci95": round(ci, 2)})
print("Pendenza TAVG (°C/decennio), dati grezzi")
print(pd.DataFrame(rows).to_string(index=False))

# Grafico delle anomalie (periodi sospetti esclusi), rette dal 1966
os.makedirs("reports/figures", exist_ok=True)
fig, ax = plt.subplots(figsize=(10, 5))
for sid, g in anom.groupby("station_id"):
    g = g.sort_values("year")
    (pts,) = ax.plot(g["year"], g["anomaly"], ".", label=NAMES[sid])
    g66 = g[g["year"] >= 1966]
    r = stats.linregress(g66["year"], g66["anomaly"])
    ax.plot(g66["year"], r.intercept + r.slope * g66["year"], "-",
            color=pts.get_color(), alpha=0.7)
ax.axhline(0, color="gray", lw=0.5)
ax.set_ylabel("Anomalia TAVG rispetto a 1981-2010 (°C)")
ax.set_title("Linee di tendenza dal 1966")
ax.legend()
plt.tight_layout()
plt.savefig("reports/figures/trend_anomalies.png", dpi=120)
print("\nGrafico salvato in reports/figures/trend_anomalies.png")