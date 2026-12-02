import pandas as pd

cols = ["id", "date", "element", "value", "m_flag", "q_flag", "s_flag", "obs_time"]
df = pd.read_csv(
    "data/raw/stations/ITM00016158.csv.gz",
    names=cols,
    dtype={"m_flag": str, "q_flag": str, "s_flag": str},
)
print(len(df), "righe")
print("dal", df["date"].min(), "al", df["date"].max())
print(df["element"].value_counts().head(10))