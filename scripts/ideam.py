"""
IDEAM Weather Data - Colombian Meteorological Station Query
Usage: python ideam.py <city> [date]
Example: python ideam.py "Sogamoso"
         python ideam.py "Bogotá" "2026-04-20"
Dependencies: requests, pandas
"""

import sys
import requests
import pandas as pd
from datetime import datetime, timedelta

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
    print("Ejemplo: python ideam.py \"Bogotá\"")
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
        params={"$where": f"lower(municipio) like '%{CIUDAD.lower()}%'", "$limit": 100},
        timeout=15,
    )
    r.raise_for_status()
    df_cat = pd.DataFrame(r.json())
except Exception as e:
    print(f"❌ Error al consultar catálogo: {e}")
    sys.exit(1)

if len(df_cat) == 0:
    print(f"❌ No se encontraron estaciones para \"{CIUDAD}\"")
    print("\n💡 Intenta con diferentes nombres o verifica la ortografía.")
    print("   Ej: Bogotá, Medellín, Cali, Barranquilla, Sogamoso")
    sys.exit(1)

# Handle duplicate cities (same name, different departments)
df_cat["codigo_10"] = df_cat["codigoestacion"].astype(str).str.zfill(10)

deptos = df_cat["departamento"].dropna().unique()
if len(deptos) > 1:
    print(f"\n⚠️  '{CIUDAD}' aparece en {len(deptos)} departamentos:")
    for i, d in enumerate(deptos):
        n = len(df_cat[df_cat["departamento"] == d])
        print(f"  {i + 1}. {d} ({n} estaciones)")
    print(f"  {len(deptos) + 1}. Todos")
    try:
        opt = int(input("\nSelecciona departamento [1]: ") or "1")
        if opt <= len(deptos):
            df_cat = df_cat[df_cat["departamento"] == deptos[opt - 1]]
    except (ValueError, IndexError):
        pass

print(f"\nEstaciones encontradas: {len(df_cat)}")

# ============================================================
# STEP 2: ACTIVE AUTOMATIC STATIONS
# ============================================================
print("\n" + "=" * 65)
print("📡 Filtrando estaciones AUTOMÁTICAS y ACTIVAS")
print("=" * 65)

df_active = df_cat[
    (df_cat["estado"].str.contains("Activa", case=False, na=False)) &
    (df_cat["categoria"].str.contains("AUT|Automática", case=False, na=False))
]

if len(df_active) == 0:
    print("⚠️  No hay estaciones AUT activas → usando todas las encontradas")
    df_active = df_cat

codes = df_active["codigo_10"].tolist()
print(f"Estaciones a consultar: {len(codes)}")
for _, e in df_active.iterrows():
    print(f"  • {e['codigo_10']}  {e['nombre']}")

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
            timeout=10,
        )
        if r.status_code == 200 and r.json():
            data = r.json()
            stations_with_data = list(set(d.get("codigoestacion", "") for d in data if d.get("codigoestacion")))
            available[v_name] = {"dataset": ds_id, "stations": stations_with_data}
            print(f"  ✅ {v_name:20s} → {stations_with_data}")
        else:
            print(f"  ❌ {v_name:20s} → sin datos")
    except Exception:
        print(f"  ⚠️  {v_name:20s} → error")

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
                timeout=10,
            )
            data = r.json()
            if data:
                df = pd.DataFrame(data)
                df["valor"] = pd.to_numeric(df["valorobservado"], errors="coerce")
                df["hora"] = pd.to_datetime(df["fechaobservacion"]).dt.hour
                avgs = df.groupby("hora")["valor"].mean().to_dict()

                if st not in hourly:
                    hourly[st] = {}
                hourly[st][v_name] = avgs
        except Exception:
            pass

# ============================================================
# DISPLAY RESULTS
# ============================================================
print("\n" + "=" * 65)
print("🌡️  RESULTADOS POR ESTACIÓN")
print("=" * 65)

for st, vars_data in hourly.items():
    name_row = df_active[df_active["codigo_10"] == st]
    st_name = name_row.iloc[0]["nombre"] if len(name_row) > 0 else st

    print(f"\n📍 {st_name}")
    print(f"   Código: {st}")
    print(f"   ─" * 32)

    all_hours = set()
    for v_name, hours in vars_data.items():
        all_hours.update(hours.keys())

    if not all_hours:
        print("   (sin datos)")
        continue

    # Header
    units = [UNIT_MAP.get(v, "") for v in vars_data.keys()]
    print(f"   {'Hora':<8}", end="")
    for v_name in vars_data:
        print(f"  {v_name}", end="")
    print()

    for h in sorted(all_hours):
        print(f"   {h:02d}:00  ", end="")
        for v_name in vars_data:
            val = vars_data[v_name].get(h)
            if val is not None:
                print(f"  {val:>8.1f}", end="")
            else:
                print(f"  {'—':>8}", end="")
        print()

    # Save per-station CSV
    rows = []
    for v_name in vars_data:
        for h in sorted(all_hours):
            rows.append({"hora": f"{h:02d}:00", v_name: vars_data[v_name].get(h)})
    df_out = pd.DataFrame(rows)
    csv_path = f"datos_{st}_{target_date}.csv"
    df_out.to_csv(csv_path, index=False)
    print(f"   💾 {csv_path}")

print("\n" + "=" * 65)
print("✅ Consulta completada")
print("=" * 65)
