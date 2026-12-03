#!/usr/bin/env bash
# Ensayo de carga T13: 20 usuarios concurrentes, dataset T02 real, PostgreSQL 17 DESECHABLE, Firebase SIMULADO.
# Uso: PY=/ruta/venv/bin/python tests/carga/ejecutar.sh [directorio_salida] [segundos_por_fase]
source "$(dirname "$0")/lib.sh"
SALIDA="${1:-$(mktemp -d)}"; SEG="${2:-30}"; mkdir -p "$SALIDA"
PUERTO="$(puerto_libre)"
pg_nuevo carga; migrar "$PG_carga_URL"
(cd "$RAIZ/backend" && TOPWEB_CARGA_DB="$PG_carga_URL" TOPWEB_CARGA_OUT="$SALIDA" TOPWEB_CARGA_PORT="$PUERTO" "$PY" "$RAIZ/tests/carga/servidor.py" > "$SALIDA/api.log" 2>&1) & SRV=$!
espera_api "$PUERTO" || { echo "la API no arrancó"; exit 1; }
"$PY" - "$SALIDA/entorno.json" "$PG_carga_CONT" <<'PYEOF'
import json, os, platform, subprocess, sys
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()
cpu = sh("lscpu | grep -m1 'Model name' | cut -d: -f2")
mem = sh("free -m | awk '/Mem:/ {print $2}'")
v = lambda m: sh(f"{sys.executable} -c \"import importlib.metadata as m; print(m.version('{m}'))\"")
json.dump({
    "fecha": sh("date -u +%FT%TZ"), "so": platform.platform(), "cpu": cpu, "nucleos_logicos": os.cpu_count(), "memoria_mb": int(mem or 0),
    "python": platform.python_version(), "fastapi": v("fastapi"), "uvicorn": v("uvicorn"), "sqlalchemy": v("sqlalchemy"), "psycopg": v("psycopg"),
    "postgresql": sh(f"docker exec {sys.argv[2]} psql -U postgres -tAc 'show server_version'"),
    "commit": sh("git -C . rev-parse --short HEAD"), "api": "un proceso uvicorn, sin --workers, mismo equipo que el cliente de carga y que PostgreSQL (contenedor)",
    "pool_sqlalchemy": "pool_size=10, max_overflow=20", "red": "loopback 127.0.0.1",
}, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
PYEOF
docker exec "$PG_carga_CONT" psql -U postgres -tA -F, -c "select 'localidades',count(*) from localidades union all select 'indicadores',count(*) from indicadores union all select 'observaciones',count(*) from observaciones union all select 'fuentes',count(*) from fuentes union all select 'usuarios',count(*) from usuarios" > "$SALIDA/filas.csv"
"$PY" "$RAIZ/tests/carga/carga.py" --base "http://127.0.0.1:$PUERTO" --tokens "$SALIDA/tokens.json" --segundos "$SEG" --usuarios 20 --salida "$SALIDA/resultados.json"
rm -f "$SALIDA/tokens.json"   # tokens simulados: no se conservan
echo "Salida en $SALIDA"
