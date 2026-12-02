import time
from pathlib import Path

import pandas as pd
import requests

BASE_URL = "https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_station"
OUT_DIR = Path("data/raw/stations")
STATIONS_CSV = Path("data/processed/it_stations_selected.csv")


def download_station(station_id, retries=3, wait=2):
    dest = OUT_DIR / f"{station_id}.csv.gz"
    if dest.exists():
        print(f"{station_id}: già scaricata, salto")
        return dest

    url = f"{BASE_URL}/{station_id}.csv.gz"
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, timeout=60)
            r.raise_for_status()
            dest.write_bytes(r.content)
            print(f"{station_id}: scaricata ({len(r.content) // 1024} KB)")
            return dest
        except requests.RequestException as e:
            print(f"{station_id}: tentativo {attempt}/{retries} fallito ({e})")
            time.sleep(wait * attempt)

    print(f"{station_id}: DOWNLOAD FALLITO")
    return None


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ids = pd.read_csv(STATIONS_CSV)["id"]
    failed = [i for i in ids if download_station(i) is None]
    print(f"\nFatto: {len(ids) - len(failed)}/{len(ids)} stazioni disponibili")
    if failed:
        print("Fallite:", failed)


if __name__ == "__main__":
    main()