""" IDEAM Weather Data - Colombian Meteorological Station Query Usage: python ideam.py <city> [date] Example: python ideam.py "Sogamoso" python ideam.py "Bogotá" "2026-04-20" Dependencies: requests (no pandas required) """

import sys
import requests
import csv
from datetime import datetime, timedelta
from collections import defaultdict

# ============================================================
# CONFIG
# ============================================================
SOCRATA_BASE = "https://www.datos.gov.co/resource/"

DATASETS = {
    "Temperatura": "sbwg-7ju4",
    "Precipitación": "s54a-sgyg",
    "Humedad": "uext-mhny",
    "Velocidad viento": "sgfv-3yp8",
    "Presión": "62tk-nxj5",
    "Temp máxima": "ccvq-rp9s",
    "Temp mínima": "afdg-3zpb",
    "Dir viento": "kiw7-v9ta",
}

UNIT_MAP = {
    "Temperatura": "°C",
    "Precipitación": "mm",
    "Humedad": "%",
    "Velocidad viento": "m/s",
    "Presión": "hPa",
    "Temp máxima": "°C",
    "Temp mínima": "°C",
    "Dir viento": "°",
}

# ============================================================
# ARGS
# ============================================================
if len(sys.argv) < 2:
    print("Uso: python ideam.py <ciudad> [fecha YYYY-MM-DD]")
    print('Ejemplo: python ideam.py "Bogotá"')
    sys.exit(1)

CIUDAD = sys.argv[1]

if len(sys.argv) > 2:
    target_date = sys.argv[2]
    try:
        datetime.strptime(target_date, "%Y-%m-%d")
    except ValueError:
        print(f"Fecha inválida: {target_date}. Usa formato YYYY-MM-DD")
        sys.exit(1)
else:
    target_date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

# ============================================================
# STEP 1: SEARCH CITY
# ============================================================
print("=" * 65)
print(f"🔍 Buscando estaciones en: {CIUDAD}")
print(f"📅 Fecha de consulta: {target_date}")
print("=" * 65)

try:
    r = requests.get(
        f"{SOCRATA_BASE}hp9r-jxuu.json",
        params={
            "$where": f"lower(municipio) like '%{CIUDAD.lower()}%'",
            "$limit": 100,
        },
        timeout=15,
    )
    r.raise_for_status()
    catalog = r.json()
except Exception as e:
    print(f"❌ Error al consultar catálogo: {e}")
    sys.exit(1)

if not catalog:
    print(f'❌ No se encontraron estaciones para "{CIUDAD}"')
    print("\n💡 Intenta con diferentes nombres o verifica la ortografía.")
    print("  Ej: Bogotá, Medellín, Cali, Barranquilla, Sogamoso")
    sys.exit(1)

# Normalize station codes — field is "codigo" in the catalog, "codigoestacion" in variable datasets
for s in catalog:
    raw = str(s.get("codigo", s.get("codigoestacion", "")))
    s["codigo_10"] = raw.zfill(10)

# Handle duplicate cities (same name, different departments)
deptos = list(set(s.get("departamento", "") for s in catalog if s.get("departamento")))
if len(deptos) > 1:
    print(f"\n⚠️ '{CIUDAD}' aparece en {len(deptos)} departamentos:")
    for i, d in enumerate(deptos):
        n = sum(1 for s in catalog if s.get("departamento") == d)
        print(f"  {i + 1}. {d} ({n} estaciones)")
    print(f"  {len(deptos) + 1}. Todos")
    try:
        opt = int(input("\nSelecciona departamento [1]: ") or "1")
        if opt <= len(deptos):
            catalog = [s for s in catalog if s.get("departamento") == deptos[opt - 1]]
    except (ValueError, IndexError):
        pass

print(f"\nEstaciones encontradas: {len(catalog)}")

# ============================================================
# STEP 2: ACTIVE AUTOMATIC STATIONS
# ============================================================
print("\n" + "=" * 65)
print("📡 Filtrando estaciones AUTOMÁTICAS y ACTIVAS")
print("=" * 65)

# Prefer: estado=Activa AND tecnologia contains "Automática"
active = [
    s for s in catalog
    if "Activa" in str(s.get("estado", ""))
    and "Autom" in str(s.get("tecnologia", ""))
]

# Fallback: estado=Activa AND categoria contains "AUT" or "Automática"
if not active:
    active = [
        s for s in catalog
        if "Activa" in str(s.get("estado", ""))
        and ("AUT" in str(s.get("categoria", "")) or "Autom" in str(s.get("categoria", "")))
    ]

# Last fallback: all active
if not active:
    print("⚠️ No hay estaciones automáticas activas → usando todas las activas")
    active = [s for s in catalog if "Activa" in str(s.get("estado", ""))]

if not active:
    print("⚠️ No hay estaciones activas → usando todas las encontradas")
    active = catalog

codes = [s["codigo_10"] for s in active]
print(f"Estaciones a consultar: {len(codes)}")
for s in active:
    print(f"  • {s['codigo_10']} {s.get('nombre', '')} [{s.get('tecnologia', s.get('categoria', ''))}]")

# ============================================================
# STEP 3: CHECK AVAILABLE VARIABLES
# ============================================================
print("\n" + "=" * 65)
print("📊 Verificando variables disponibles")
print("=" * 65)

codes_str = "','".join(codes)
where_base = f"codigoestacion IN ('{codes_str}')"

available = {}  # {var_name: {"dataset": id, "stations": [...]}}

for v_name, ds_id in DATASETS.items():
    try:
        r = requests.get(
            f"{SOCRATA_BASE}{ds_id}.json",
            params={"$where": where_base, "$limit": 1},
            timeout=20,
        )
        if r.status_code == 200 and r.json():
            data = r.json()
            stations_with_data = list(set(
                d.get("codigoestacion", "") for d in data if d.get("codigoestacion")
            ))
            available[v_name] = {"dataset": ds_id, "stations": stations_with_data}
            print(f"  ✅ {v_name:20s} → {stations_with_data}")
        else:
            print(f"  ❌ {v_name:20s} → sin datos")
    except Exception:
        print(f"  ⚠️ {v_name:20s} → error")

if not available:
    print("\n❌ Ninguna variable tiene datos para estas estaciones.")
    sys.exit(0)

# ============================================================
# STEP 4: FETCH HOURLY DATA
# ============================================================
print(f"\n" + "=" * 65)
print(f"📈 Cargando datos de {target_date}")
print("=" * 65)

hourly = {}  # {station_code: {var_name: {hour: avg}}}

for v_name, info in available.items():
    ds_id = info["dataset"]
    for st in info["stations"]:
        try:
            r = requests.get(
                f"{SOCRATA_BASE}{ds_id}.json",
                params={
                    "$where": f"codigoestacion = '{st}' AND fechaobservacion >= '{target_date}T00:00:00' AND fechaobservacion <= '{target_date}T23:59:59'",
                    "$select": "fechaobservacion,valorobservado",
                    "$limit": 500,
                    "$order": "fechaobservacion",
                },
                timeout=20,
            )
            data = r.json()
            if data:
                hour_vals = defaultdict(list)
                for d in data:
                    try:
                        hora = int(d["fechaobservacion"][11:13])
                        val = float(d["valorobservado"])
                        hour_vals[hora].append(val)
                    except (KeyError, ValueError, IndexError):
                        pass
                avgs = {h: sum(v) / len(v) for h, v in hour_vals.items()}
                if avgs:
                    if st not in hourly:
                        hourly[st] = {}
                    hourly[st][v_name] = avgs
        except Exception:
            pass

# ============================================================
# DISPLAY RESULTS
# ============================================================
print("\n" + "=" * 65)
print("🌡️ RESULTADOS POR ESTACIÓN")
print("=" * 65)

for st, vars_data in hourly.items():
    name_rows = [s for s in active if s["codigo_10"] == st]
    st_name = name_rows[0].get("nombre", st) if name_rows else st
    alt = name_rows[0].get("altitud", "?") if name_rows else "?"

    print(f"\n📍 {st_name}")
    print(f"   Código: {st} | Altitud: {alt} m")
    print(f"   {'─' * 45}")

    all_hours = set()
    for v_name, hours in vars_data.items():
        all_hours.update(hours.keys())

    if not all_hours:
        print("   (sin datos)")
        continue

    # Header
    header = "   Hora   "
    for v_name in vars_data:
        u = UNIT_MAP.get(v_name, "")
        header += f" {v_name}({u})"
    print(header)
    print("   " + "-" * (len(header) - 3))

    for h in sorted(all_hours):
        line = f"   {h:02d}:00  "
        for v_name in vars_data:
            val = vars_data[v_name].get(h)
            if val is not None:
                line += f" {val:>8.1f}     "
            else:
                line += f"     —      "
        print(line)

    # Save per-station CSV
    csv_path = f"datos_{st}_{target_date}.csv"
    with open(csv_path, "w", newline="") as f:
        var_names = list(vars_data.keys())
        writer = csv.writer(f)
        writer.writerow(["hora"] + var_names)
        for h in sorted(all_hours):
            row = [f"{h:02d}:00"]
            for v_name in var_names:
                val = vars_data[v_name].get(h)
                row.append(f"{val:.1f}" if val is not None else "")
            writer.writerow(row)
    print(f"   💾 {csv_path}")

print("\n" + "=" * 65)
print("✅ Consulta completada")
print("=" * 65)
