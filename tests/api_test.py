import requests

URL = "https://www.ncei.noaa.gov/access/services/data/v1"


for start, end in [("2025-08-20", "2025-08-31"), ("2025-09-01", "2026-12-01")]:
    params = {
        "dataset": "daily-summaries",
        "stations": "ITM00016429",
        "startDate": start,
        "endDate": end,
        "dataTypes": "TAVG,TMAX,PRCP",
        "units": "metric",
        "format": "json",
    }
    r = requests.get(URL, params=params, timeout=60)
    print(f"\n=== {start} -> {end} ===")
    print("Indirizzo:", r.url)
    print("Stato HTTP:", r.status_code)
    print("Risposta (primi 800 caratteri):")
    print(r.text[:800])