DROP VIEW  IF EXISTS observations_clean;
DROP TABLE IF EXISTS quality_flags;
DROP TABLE IF EXISTS observations;
DROP TABLE IF EXISTS stations;

CREATE TABLE stations (
    id      TEXT PRIMARY KEY,
    name    TEXT NOT NULL,
    lat     NUMERIC(7,4) NOT NULL,
    lon     NUMERIC(7,4) NOT NULL,
    elev_m  REAL,
    role    TEXT NOT NULL CHECK (role IN ('main', 'control'))
);

CREATE TABLE observations (
    station_id TEXT NOT NULL REFERENCES stations(id),
    date       DATE NOT NULL,
    tavg       REAL,   -- °C
    tmax       REAL,   -- °C
    prcp       REAL,   -- mm
    PRIMARY KEY (station_id, date)
);

CREATE TABLE quality_flags (
    flag_id    SERIAL PRIMARY KEY,
    station_id TEXT NOT NULL REFERENCES stations(id),
    variable   TEXT NOT NULL CHECK (variable IN ('TAVG', 'TMAX')),
    start_date DATE NOT NULL,
    end_date   DATE NOT NULL,
    reason     TEXT NOT NULL
);

-- Osservazioni con i periodi sospetti messi a NULL
CREATE VIEW observations_clean AS
SELECT
    o.station_id,
    o.date,
    CASE WHEN EXISTS (
        SELECT 1 FROM quality_flags f
        WHERE f.station_id = o.station_id AND f.variable = 'TAVG'
          AND o.date BETWEEN f.start_date AND f.end_date
    ) THEN NULL ELSE o.tavg END AS tavg,
    CASE WHEN EXISTS (
        SELECT 1 FROM quality_flags f
        WHERE f.station_id = o.station_id AND f.variable = 'TMAX'
          AND o.date BETWEEN f.start_date AND f.end_date
    ) THEN NULL ELSE o.tmax END AS tmax,
    o.prcp
FROM observations o;