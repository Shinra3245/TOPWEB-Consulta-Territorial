#!/usr/bin/env bash
# Recorridos de navegador de T12 (Chrome headless, escritorio y móvil) contra la API real con Firebase SIMULADO.
# Requiere: PostgreSQL DESECHABLE ya migrado en $TOPWEB_AUDIT_DB, Chrome ($CHROME), Node y el venv del backend ($PY).
# Uso: TOPWEB_AUDIT_DB="<URL de PostgreSQL desechable, formato postgresql://USUARIO:CLAVE@HOST:PUERTO/BD>" PY=/ruta/venv/bin/python tests/navegador/ejecutar.sh [salida]
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/../.." && pwd)"
export TOPWEB_AUDIT_OUT="${1:-$(mktemp -d)}"; export TOPWEB_AUDIT_PORT="${TOPWEB_AUDIT_PORT:-8019}"
PY="${PY:-python3}"; CHROME="${CHROME:-google-chrome}"
: "${TOPWEB_AUDIT_DB:?define TOPWEB_AUDIT_DB (PostgreSQL desechable)}"
mkdir -p "$TOPWEB_AUDIT_OUT"
(cd "$RAIZ/backend" && "$PY" "$RAIZ/tests/navegador/servidor.py" > "$TOPWEB_AUDIT_OUT/api.log" 2>&1) & API=$!
# Vite resuelve sus paquetes desde frontend/: la configuración se copia ahí temporalmente y se borra al terminar.
cp "$RAIZ/tests/navegador/vite.harness.config.mjs" "$RAIZ/frontend/vite.harness.config.mjs"
(cd "$RAIZ/frontend" && npx vite --config vite.harness.config.mjs > "$TOPWEB_AUDIT_OUT/vite.log" 2>&1) & VITE=$!
trap 'kill $API $VITE 2>/dev/null || true; rm -f "$RAIZ/frontend/vite.harness.config.mjs"' EXIT
for _ in $(seq 1 60); do curl -fs "http://127.0.0.1:$TOPWEB_AUDIT_PORT/api/v1/health" >/dev/null 2>&1 && curl -fs http://127.0.0.1:5189/ >/dev/null 2>&1 && break; sleep 1; done
B=http://127.0.0.1:5189
corre() { # nombre ancho,alto url
  "$CHROME" --headless=new --no-sandbox --disable-gpu --virtual-time-budget=60000 --window-size="$2" --dump-dom "$3" 2>/dev/null \
    | { grep -o '<pre id="harness">[^<]*' || true; } | sed 's/<pre id="harness">//; s/&quot;/"/g; s/&amp;/\&/g' > "$TOPWEB_AUDIT_OUT/$1.json"
  echo "$1: $(head -c 300 "$TOPWEB_AUDIT_OUT/$1.json")"
}
for ancho in 1280,1400 390,900; do
  t="${ancho%%,*}"
  corre "recorrido-$t" "$ancho" "$B/?anon=1&escenario=recorrido#/catalogo"
  corre "dom-$t" "$ancho" "$B/?u=a&escenario=dom#/"
  corre "admin-consulta-403-$t" "$ancho" "$B/?u=c&escenario=cat_ind#/admin"
  corre "admin-422-$t" "$ancho" "$B/?u=a&escenario=cat_loc_mal#/admin"
  corre "admin-409-borrar-$t" "$ancho" "$B/?u=a&escenario=cat_borrar#/admin"
  corre "csv-errores-$t" "$ancho" "$B/?u=a&escenario=csv#/admin"
done
echo "Salida en $TOPWEB_AUDIT_OUT"
