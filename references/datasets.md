# IDEAM Datasets Reference

## API Information
- **Base URL:** `https://www.datos.gov.co/resource/`
- **Protocol:** Socrata Open Data API (SOAC)
- **Authentication:** None (public access)
- **Timeout:** 10-15 seconds per request
- **Max records per request:** 500 (adjust if needed)

## Catalog Dataset: Stations

**Dataset ID:** `hp9r-jxuu`

### Fields
| Field | Type | Description |
|-------|------|-------------|
| `codigo` | string | Station code (6-10 digits) |
| `codigoestacion` | string | Normalized 10-digit code (with leading zeros) |
| `nombre` | string | Station name |
| `municipio` | string | City/municipality name |
| `departamento` | string | State/department name |
| `categoria` | string | Category (AUT = Automatic, CONV = Manual, etc.) |
| `estado` | string | Status (Activa, Suspendida, etc.) |
| `latitud` | float | Latitude |
| `longitud` | float | Longitude |
| `altitud` | float | Altitude (meters) |

### Common Station Codes (Sogamoso example)
```
0024035340  → Aeropuerto Alberto Lleras (AUT)
0024035410  → SOGAMOSO (AUT)  
0024037290  → Puente Chameza (AUT)
```

## Variable Datasets

### Temperature
**Dataset ID:** `sbwg-7ju4`

| Field | Type | Unit |
|-------|------|------|
| `codigoestacion` | string | Station code |
| `nombreestacion` | string | Station name |
| `fechaobservacion` | datetime | Observation time |
| `valorobservado` | float | Temperature in °C |
| `tipodato` | string | Data type |
| `codigosensor` | string | Sensor code |

### Precipitation
**Dataset ID:** `s54a-sgyg`

| Field | Type | Unit |
|-------|------|------|
| `codigoestacion` | string | Station code |
| `nombreestacion` | string | Station name |
| `fechaobservacion` | datetime | Observation time |
| `valorobservado` | float | Precipitation in mm |
| `tipodato` | string | Data type |
| `codigosensor` | string | Sensor code |

### Humidity
**Dataset ID:** `uext-mhny`

| Field | Type | Unit |
|-------|------|------|
| `codigoestacion` string | Station code |
| `nombreestacion` string | Station name |
| `fechaobservacion` datetime | Observation time |
| `valorobservado` float | Relative humidity in % |
| `tipodato` string | Data type |
| `codigosensor` string | Sensor code |

### Wind Speed
**Dataset ID:** `sgfv-3yp8`

| Field | Type | Unit |
|-------|------|------|
| `codigoestacion` string | Station code |
| `nombreestacion` string | Station name |
| `fechaobservacion` datetime | Observation time |
| `valorobservado` float | Wind speed in m/s |
| `tipodato` string | Data type |
| `codigosensor` string | Sensor code |

### Atmospheric Pressure
**Dataset ID:** `62tk-nxj5`

| Field | Type | Unit |
|-------|------|------|
| `codigoestacion` string | Station code |
| `nombreestacion` string | Station name |
| `fechaobservacion` datetime | Observation time |
| `valorobservado` float | Atmospheric pressure in hPa |
| `tipodato` string | Data type |
| `codigosensor` string | Sensor code |

### Maximum Temperature
**Dataset ID:** `ccvq-rp9s`

| Field | Type | Unit |
|-------|------|------|
| `codigoestacion` string | Station code |
| `nombreestacion` string | Station name |
| `fechaobservacion` datetime | Observation time |
| `valorobservado` float | Max temperature in °C |
| `tipodato` string | Data type |
| `codigosensor` string | Sensor code |

### Minimum Temperature
**Dataset ID:** `afdg-3zpb`

| Field | Type | Unit |
|-------|------|------|
| `codigoestacion` string | Station code |
| `nombreestacion` string | Station name |
| `fechaobservacion` datetime | Observation time |
| `valorobservado` float | Min temperature in °C |
| `tipodato` string | Data type |
| `codigosensor` string | Sensor code |

### Wind Direction
**Dataset ID:** `kiw7-v9ta`

| Field | Type | Unit |
|-------|------|------|
| `codigoestacion` string | Station code |
| `nombreestacion` string | Station name |
| `fechaobservacion` datetime | Observation time |
| `valorobservado` float | Wind direction in degrees (0-360) |
| `tipodato` string | Data type |
| `codigosensor` string | Sensor code |

## Query Parameters

### Common Socrata Parameters
| Parameter | Description | Example |
|-----------|-------------|---------|
| `$where` | Filter condition | `codigoestacion='0024035340'` |
| `$select` | Fields to return | `fechaobservacion,valorobservado` |
| `$limit` | Max records | `500` |
| `$order` | Sort order | `fechaobservacion DESC` |
| `$group` | Group by field | `fechaobservacion` |
| `$having` | Filter groups | `COUNT(*) > 10` |

### Date Format
- Socrata uses ISO format: `'YYYY-MM-DDTHH:MM:SS'`
- Between query: `fechaobservacion >= '2026-04-20T00:00:00' AND fechaobservacion <= '2026-04-20T23:59:59'`

## Error Responses

| Status Code | Description | Action |
|-------------|-------------|--------|
| 200 | Success | Process data |
| 400 | Bad request | Fix query syntax |
| 404 | Not found | Check dataset ID or station code |
| 403 | Forbidden | API key issues (public datasets shouldn't need this) |
| 429 | Rate limited | Add delay between requests |
| 500+ | Server error | Retry later |

## Known Issues

1. **Puente Chameza (0024037290)**: No data available in any variable dataset
2. **Data delay**: Current data is always 1 day old (yesterday)
3. **Station availability**: Not all stations report all variables
4. **Bogotá catalog name**: Appears as "BOGOTÁ D.C." instead of "Bogotá"
5. **Timeout**: dhime.ideam.gov.co server is unresponsive, use datos.gov.co

## Rate Limiting
- 1 request per 2 seconds recommended
- 100 requests per minute maximum
- Add `time.sleep(2)` between different dataset queries for the same station