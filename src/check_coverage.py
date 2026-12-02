import pandas as pd

cov = pd.read_csv("data/processed/coverage_by_year.csv")

for station_id, g in cov.groupby("id"):
    print(f"\n{station_id}")
    for el in ["TAVG", "TMAX", "TMIN", "PRCP"]:
        ok = g[g[el] >= 300]["year"].tolist()
        periodo = f"({ok[0]}-{ok[-1]})" if ok else ""
        print(f"  {el}: {len(ok)} anni buoni {periodo}")
    print("  anni buoni TMAX:", g[g["TMAX"] >= 300]["year"].tolist())