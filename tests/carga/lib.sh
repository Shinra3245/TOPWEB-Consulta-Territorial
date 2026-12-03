# Utilidades compartidas. PostgreSQL SIEMPRE desechable: contenedor nuevo, puerto libre y clave aleatoria generada al vuelo
# (no se imprime ni se guarda en el repositorio). Nunca se toca una base existente.
set -euo pipefail
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PY="${PY:-python3}"
# salida_segura [BASE] -> imprime la ruta de una subcarpeta NUEVA y única (0700) y NUNCA toca lo que ya exista en BASE.
# Sin BASE usa un directorio temporal nuevo. Se rechaza (sin tocar nada) un BASE que sea enlace simbólico o un archivo.
# Todo lo que los scripts escriben (tokens, registros, resultados, respaldo) queda dentro de esa subcarpeta recién creada,
# de modo que borrar los tokens al salir solo puede afectar a archivos creados por esta ejecución.
salida_segura() {
  local base="${1:-}" nueva
  if [ -z "$base" ]; then
    nueva="$(mktemp -d -t topweb-t13-XXXXXX)" || return 1
  else
    if [ -L "$base" ]; then echo "ERROR: el destino solicitado es un enlace simbólico; no se usa ni se toca." >&2; return 1; fi
    if [ -e "$base" ] && [ ! -d "$base" ]; then echo "ERROR: el destino solicitado existe y no es un directorio; no se toca." >&2; return 1; fi
    mkdir -p -- "$base" || return 1
    nueva="$(mktemp -d -- "$base/ensayo-XXXXXX")" || { echo "ERROR: no se pudo crear una subcarpeta nueva en el destino." >&2; return 1; }
  fi
  [ -d "$nueva" ] && [ ! -L "$nueva" ] || return 1
  (cd -- "$nueva" && pwd -P)
}
puerto_libre() { "$PY" - <<'PYEOF'
import socket
s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])
PYEOF
}
# pg_nuevo NOMBRE -> exporta PG_<NOMBRE>_URL (SQLAlchemy/psycopg) y deja el contenedor listo y migrado
pg_nuevo() {
  local nombre="$1" clave puerto
  clave="$(head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n')"; puerto="$(puerto_libre)"
  # la clave pasa por el entorno del cliente docker (-e NOMBRE sin valor): no aparece en argv ni en `ps`
  POSTGRES_PASSWORD="$clave" docker run -d --rm --name "topweb-t13-$nombre-$$" -e POSTGRES_PASSWORD -p "127.0.0.1:$puerto:5432" postgres:17-alpine >/dev/null
  CONTENEDORES+=("topweb-t13-$nombre-$$")
  for _ in $(seq 1 60); do docker exec "topweb-t13-$nombre-$$" pg_isready -U postgres >/dev/null 2>&1 && break; sleep 1; done
  sleep 3
  local cred="postgres:${clave}"   # la URL se compone al vuelo; nunca se imprime
  export "PG_${nombre}_URL=postgresql://${cred}@127.0.0.1:${puerto}/postgres"
  export "PG_${nombre}_CONT=topweb-t13-$nombre-$$"
}
# Archivos con material sensible (tokens simulados): se borran SIEMPRE al salir, también ante error, Ctrl-C o kill.
registrar_temporal() { TEMPORALES+=("$1"); }
limpiar() {
  [ -n "${SRV:-}" ] && kill "$SRV" 2>/dev/null || true
  for f in "${TEMPORALES[@]:-}"; do [ -n "$f" ] && rm -f -- "$f" || true; done
  for c in "${CONTENEDORES[@]:-}"; do [ -n "$c" ] && docker rm -f "$c" >/dev/null 2>&1 || true; done
}
CONTENEDORES=(); TEMPORALES=()
trap limpiar EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP
migrar() { (cd "$RAIZ/backend" && DATABASE_URL="$1" "$PY" -m alembic upgrade head >/dev/null 2>&1); }
espera_api() { for _ in $(seq 1 60); do curl -fs "http://127.0.0.1:$1/api/v1/health" >/dev/null 2>&1 && return 0; sleep 1; done; return 1; }
