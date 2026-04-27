---
name: ideam-weather
description: Query Colombian weather/climate data from any city using IDEAM's public API (datos.gov.co). Use this skill whenever the user asks about weather, temperature, precipitation, humidity, wind, or meteorological data for any Colombian city. Also triggers on mentions of IDEAM, datos.gov.co, or Colombian weather stations.
---

# IDEAM Weather Data Colombia

Busca, consulta y analiza datos meteorológicos de cualquier ciudad de Colombia usando la API Socrata del IDEAM (datos.gov.co).

## When to use

Use this skill whenever the user asks about weather, climate, meteorological data, temperature, precipitation, humidity, or wind conditions for any Colombian city. Also use when they mention IDEAM, datos.gov.co, Colombian meteorological data, or weather stations in Colombia.

## How it works

1. Search city name in the station catalog (dataset `hp9r-jxuu`)
2. Filter to only **active automatic** stations (category contains "AUT", status = "Activa")
3. For each active station, query 8 variable datasets to find which ones have data
4. Retrieve hourly data for the requested date (default: yesterday, because IDEAM data has a 1-day delay)
5. Present results organized by station, showing only variables that returned data

## Quick start

```bash
# Run the script directly (Python 3.8+, requires: requests, pandas)
python scripts/ideam.py "Sogamoso"
python scripts/ideam.py "Bogotá"
python scripts/ideam.py "Medellín" "2026-04-20"
```

### Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `city` | Colombian city/municipality name | Required |
| `date` | Date to query (YYYY-MM-DD) | Yesterday |
| `output` | Output format: `console`, `csv`, `json` | `console` |

## Data characteristics

- **"Today" = yesterday's data** — IDEAM has a 1-day reporting delay
- Original frequency: every 2 minutes
- Presented as: hourly averages
- Historical data: at least 30 days available
- Station codes: 10 digits with leading zeros (e.g., `0024035340`)

## City limitations

- City search is **case-insensitive** but requires matching the `municipio` field in the catalog
- Bogotá appears as "BOGOTÁ D.C." in the catalog
- Cities with the same name in different departments will show all matches
- Use partial matches (e.g., "Sogamoso" works, "Soga" may work)

## API

- **Base URL:** `https://www.datos.gov.co/resource/`
- **Protocol:** Socrata Open Data API (SOAC)
- **No API key required** — public access
- **Important:** The server `dhime.ideam.gov.co` does NOT respond (timeout). Always use `datos.gov.co`.

### Available datasets

See `references/datasets.md` for the complete list of 8 variable datasets with their IDs, fields, and units.

## Error handling

The script handles:
- City not found — shows error and exits
- Station with no data — skips silently, continues with next station
- Network timeout — retries once with 15s timeout
- Invalid date format — shows format message

## Using the script programmatically

```python
import subprocess
result = subprocess.run(
    ["python", "scripts/ideam.py", "Medellín"],
    capture_output=True, text=True
)
print(result.stdout)
```

Or in Jupyter/analysis:

```python
# The script saves CSV files per station in the current directory
# Pattern: datos_<codigo>_<YYYY-MM-DD>.csv
import glob
csvs = glob.glob("datos_*_2026-04-25.csv")
```

## Troubleshooting

| Issue | Fix |
|-------|-----|
| "No stations found" | Try different city name spelling, check if city is in Colombia |
| Station has no variable data | Not all stations report all variables — this is normal |
| Timeout errors | datos.gov.co can be slow; wait and retry |
| Puente Chameza no data | This station doesn't appear in any variable dataset (known limitation) |
