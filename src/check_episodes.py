import pandas as pd

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", None)

obs = pd.read_csv("data/processed/observations.csv", parse_dates=["date"])
obs["year"] = obs["date"].dt.year
obs["month"] = obs["date"].dt.month

CASES = [
    ("ITM00016429", "Trapani", 2006, 2013),
    ("ITM00016158", "Pisa", 1971, 1979),
]

for sid, name, y0, y1 in CASES:
    s = obs[(obs["id"] == sid) & obs["year"].between(y0, y1)]
    print(f"\n=== {name} {y0}-{y1} ===")

    print("Medie annue (mean) e giorni disponibili (count)")
    print(s.groupby("year")[["TAVG", "TMAX"]].agg(["mean", "count"]).round(1))

    both = s.dropna(subset=["TAVG", "TMAX"]).copy()
    both["diff"] = both["TMAX"] - both["TAVG"]
    m = both.groupby(["year", "month"])["diff"].agg(["mean", "count"]).reset_index()
    m = m[m["count"] >= 20]   # solo mesi con almeno 20 giorni
    print("\nTMAX - TAVG per mese (mesi con almeno 20 giorni)")
    print(m.pivot(index="year", columns="month", values="mean").round(1))