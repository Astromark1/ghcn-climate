
# GHCN-Daily climate analysis

## Data source
NOAA GHCN-Daily (https://www.ncei.noaa.gov/pub/data/ghcn/daily/)

## Data exploration (Italy, 2023 sample)
- Stazioni italiane in anagrafica: 104
- Stazioni con dati nel 2023: 42
- Stazioni con almeno 300 giorni di TMAX: 6
- Valori in decimi di unità (352 = 35,2 °C)
- Righe con flag di qualità: 11 su ~31.000
- Alcune stazioni misurano solo PRCP

## Decisioni
- tieni TMAX, TMIN e PRCP.
- tieni solo quelle con almeno 300 giorni di TMAX nel 2023. Una stazione che funziona bene in un anno ha buone probabilità di avere una serie utile anche negli altri.
- scarta le righe con q_flag valorizzato.
- converti da decimi a unità reali una volta sola, nella fase di pulizia.

## Dati raw
dal 1944/11/24 al 2025/08/24
element
TAVG    23167
TMAX    17892
PRCP    16191
TMIN    13131
SNWD       10 flag 

Stazione	Periodo	Anni buoni T>300
Cagliari	1943-2025	56
Pisa	1944-2025	42
Messina	1957-2025	42
Trapani	1965-2025	41
Ghedi	1966-2025	16
Rivolto	1958-2025	11
129445 rows


