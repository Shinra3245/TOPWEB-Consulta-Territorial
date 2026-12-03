#!/usr/bin/env bash
# Ensayo de carga T13: 20 usuarios concurrentes, dataset T02 real, PostgreSQL 17 DESECHABLE, Firebase SIMULADO.
# Uso: PY=/ruta/venv/bin/python tests/carga/ejecutar.sh [directorio_base] [segundos_por_fase]
# Crea <directorio_base>/ensayo-XXXXXX (nuevo, 0700) y escribe ahí; no modifica nada de lo que ya haya en <directorio_base>.
source "$(dirname "$0")/lib.sh"
# Nunca se escribe en una carpeta existente: los resultados van a una subcarpeta NUEVA (ver salida_segura en lib.sh).
SALIDA="$(salida_segura "${1:-}")" || exit 1; SEG="${2:-30}"
registrar_temporal "$SALIDA/tokens.json"   # se borra al salir por cualquier vía (éxito, error o interrupción)
PUERTO="$(puerto_libre)"
pg_nuevo carga; migrar "$PG_carga_URL"
(cd "$RAIZ/backend" && TOPWEB_CARGA_DB="$PG_carga_URL" TOPWEB_CARGA_OUT="$SALIDA" TOPWEB_CARGA_PORT="$PUERTO" "$PY" "$RAIZ/tests/carga/servidor.py" > "$SALIDA/api.log" 2>&1) & SRV=$!
espera_api "$PUERTO" || { echo "la API no arrancó"; exit 1; }
"$PY" - "$SALIDA/entorno.json" "$PG_carga_CONT" "$RAIZ" <<'PYEOF'
# Sin interpolación de rutas en código: todo llega por argv y los comandos se ejecutan como listas.
import hashlib, json, os, platform, subprocess, sys
salida, cont, raiz = sys.argv[1:4]
def run(*c): return subprocess.run(list(c), capture_output=True, text=True, cwd=raiz).stdout.strip()
def v(m): return run(sys.executable, "-c", "import importlib.metadata as m,sys; print(m.version(sys.argv[1]))", m)
cpu = next((l.split(":", 1)[1].strip() for l in run("lscpu").splitlines() if l.startswith("Model name")), "")
mem = next((int(l.split()[1]) for l in run("free", "-m").splitlines() if l.startswith("Mem:")), 0)
tests_carga = sorted(f for f in os.listdir(os.path.join(raiz, "tests/carga")) if f.endswith((".py", ".sh")))
huella = hashlib.sha256(b"".join(open(os.path.join(raiz, "tests/carga", f), "rb").read() for f in tests_carga)).hexdigest()[:12]
cambios = run("git", "status", "--porcelain", "--", "backend", "frontend", "tests/carga", "tests/backend")
json.dump({
    "fecha": run("date", "-u", "+%FT%TZ"), "so": platform.platform(), "cpu": cpu, "nucleos_logicos": os.cpu_count(), "memoria_mb": mem,
    "python": platform.python_version(), "fastapi": v("fastapi"), "uvicorn": v("uvicorn"), "sqlalchemy": v("sqlalchemy"), "psycopg": v("psycopg"),
    "postgresql": run("docker", "exec", cont, "psql", "-U", "postgres", "-tAc", "show server_version"),
    "commit_base": run("git", "rev-parse", "--short", "HEAD"),
    "arbol_de_trabajo": "sin cambios" if not cambios else "CON CAMBIOS sin confirmar en backend, frontend o tests/carga",
    "huella_scripts_tests_carga": huella,
    "api": "un proceso uvicorn, sin --workers, mismo equipo que el cliente de carga y que PostgreSQL (contenedor)",
    "pool_sqlalchemy": "pool_size=10, max_overflow=20", "red": "loopback 127.0.0.1",
}, open(salida, "w"), indent=1, ensure_ascii=False)
PYEOF
docker exec "$PG_carga_CONT" psql -U postgres -tA -F, -c "select 'localidades',count(*) from localidades union all select 'indicadores',count(*) from indicadores union all select 'observaciones',count(*) from observaciones union all select 'fuentes',count(*) from fuentes union all select 'usuarios',count(*) from usuarios" > "$SALIDA/filas.csv"
"$PY" "$RAIZ/tests/carga/carga.py" --base "http://127.0.0.1:$PUERTO" --tokens "$SALIDA/tokens.json" --segundos "$SEG" --usuarios 20 --salida "$SALIDA/resultados.json"
echo "Salida en $SALIDA"
