from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw/stations")
OUT_DIR = Path("data/processed")
ELEMENTS = ["TAVG", "TMAX", "TMIN", "PRCP"]
COLS = ["id", "date", "element", "value", "m_flag", "q_flag", "s_flag", "obs_time"]


def load_station(path):
    df = pd.read_csv(
        path,
        names=COLS,
        usecols=["id", "date", "element", "value", "q_flag"],
        dtype={"q_flag": str},
    )
    df = df[df["element"].isin(ELEMENTS)]   # tieni solo gli elementi scelti
    df = df[df["q_flag"].isna()]            # scarta le misure con flag di qualità
    df["date"] = pd.to_datetime(df["date"].astype(str), format="%Y%m%d")
    df["value"] = df["value"] / 10          # decimi -> °C e mm
    return df[["id", "date", "element", "value"]]


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    long = pd.concat(
        [load_station(p) for p in sorted(RAW_DIR.glob("*.csv.gz"))],
        ignore_index=True,
    )
    print(len(long), "misure valide")

    # Da formato "lungo" a una riga per stazione e giorno
    wide = long.pivot_table(index=["id", "date"], columns="element", values="value")
    wide = wide.reset_index()
    wide.columns.name = None
    wide.to_csv(OUT_DIR / "observations.csv", index=False)
    print(len(wide), "righe (stazione, giorno) salvate in observations.csv")

    # Copertura: quanti giorni di dati per stazione, anno ed elemento
    wide["year"] = wide["date"].dt.year
    coverage = wide.groupby(["id", "year"])[ELEMENTS].count().reset_index()
    coverage.to_csv(OUT_DIR / "coverage_by_year.csv", index=False)

    # Riepilogo per stazione
    for station_id, g in coverage.groupby("id"):
        buoni = (g["TMAX"] >= 300).sum()
        print(
            f"{station_id}: anni {g['year'].min()}-{g['year'].max()}, "
            f"{buoni} anni con almeno 300 giorni di TMAX"
        )


if __name__ == "__main__":
    main()