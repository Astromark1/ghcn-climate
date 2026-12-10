import os

import matplotlib.pyplot as plt
import pandas as pd
from dotenv import load_dotenv
from scipy import stats
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(os.environ["DATABASE_URL"])

NAMES = {"ITM00016429": "Trapani (main)", "ITM00016158": "Pisa (control)"}

with engine.connect() as conn:
    raw = pd.read_sql(
        text("SELECT station_id, year, tavg_mean FROM annual_tavg_raw"), conn
    )
raw["tavg_mean"] = raw["tavg_mean"].astype(float)

rows = []
fig, axes = plt.subplots(2, 1, figsize=(10, 6), sharex=True)

for ax, (sid, g) in zip(axes, raw.groupby("station_id")):
    g = g[g["year"] >= 1966].sort_values("year")
    n = len(g)
    fit = stats.linregress(g["year"], g["tavg_mean"])
    res = pd.Series(
        g["tavg_mean"].values - (fit.intercept + fit.slope * g["year"].values),
        index=g["year"].values,
    )

    # Autocorrelazione a lag 1, solo su coppie di anni consecutivi
    nxt = res.copy()
    nxt.index = nxt.index - 1          # valore dell'anno t+1 messo all'indice t
    pairs = pd.concat([res, nxt], axis=1, join="inner").dropna()
    r1 = pairs.corr().iloc[0, 1]

    # Numero effettivo di anni (non maggiore di n)
    n_eff = n * (1 - r1) / (1 + r1) if r1 > 0 else n
    n_eff = max(min(n_eff, n), 3.0)

    ci_naive = stats.t.ppf(0.975, n - 2) * fit.stderr * 10
    ci_corr = stats.t.ppf(0.975, n_eff - 2) * fit.stderr * (n / n_eff) ** 0.5 * 10

    rows.append({
        "stazione": NAMES[sid], "anni": n, "coppie_lag1": len(pairs),
        "pendenza": round(fit.slope * 10, 2), "r1": round(r1, 2),
        "n_eff": round(n_eff, 1),
        "ci95_naive": round(ci_naive, 2), "ci95_corretto": round(ci_corr, 2),
    })

    ax.plot(res.index, res.values, ".-", lw=0.5)
    ax.axhline(0, color="gray", lw=0.5)
    ax.set_ylabel(f"Residui {NAMES[sid]} (°C)")

axes[1].set_xlabel("Anno")
os.makedirs("reports/figures", exist_ok=True)
plt.tight_layout()
plt.savefig("reports/figures/residuals.png", dpi=120)

print(pd.DataFrame(rows).to_string(index=False))
print("\nGrafico salvato in reports/figures/residuals.png")