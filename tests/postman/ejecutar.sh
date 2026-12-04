#!/usr/bin/env bash
# HEREDADO (backend FastAPI): la colección actual apunta a Laravel (/salud, /api/v1/perfil); para la validación vigente use tests/postman/ejecutar_laravel.sh.
# Valida la colección Postman contra la API real con Firebase SIMULADO y PostgreSQL 17 DESECHABLE (T15).
# Uso: PY=/ruta/venv/bin/python tests/postman/ejecutar.sh [directorio_base]   (escribe en <directorio_base>/ensayo-XXXXXX, nuevo)
# Además, si NEWMAN=/ruta/al/newman está definido, repite las mismas tres ejecuciones con Newman real (instalarlo aislado, fuera del repositorio).
source "$(dirname "$0")/../carga/lib.sh"
SALIDA="$(salida_segura "${1:-}")" || exit 1
registrar_temporal "$SALIDA/tokens.json"
PUERTO="$(puerto_libre)"
pg_nuevo postman; migrar "$PG_postman_URL"
(cd "$RAIZ/backend" && TOPWEB_POSTMAN_DB="$PG_postman_URL" TOPWEB_POSTMAN_OUT="$SALIDA" TOPWEB_POSTMAN_PORT="$PUERTO" "$PY" "$RAIZ/tests/postman/servidor.py" > "$SALIDA/api.log" 2>&1) & SRV=$!
espera_api "$PUERTO" || { echo "la API no arrancó"; exit 1; }
RC=0
RC=0
COL="$RAIZ/docs/postman/consulta-territorial.postman_collection.json"
ESC="$RAIZ/docs/postman/consulta-territorial-ESCRITURAS-DESTRUCTIVAS.postman_collection.json"
BASE="http://127.0.0.1:$PUERTO/api/v1"
corre() { "$PY" "$RAIZ/tests/postman/ejecutar_coleccion.py" --base-url "$BASE" --tokens "$SALIDA/tokens.json" --dir-trabajo "$RAIZ/docs/postman" "$@"; }
echo "== colección de solo lectura (sin métodos mutadores)"
corre --coleccion "$COL" > "$SALIDA/lectura.txt" || RC=1; tail -n 1 "$SALIDA/lectura.txt"
echo "== colección destructiva SIN permitir escrituras (todas deben omitirse)"
corre --coleccion "$ESC" > "$SALIDA/escrituras-sin-permiso.txt" || RC=1; tail -n 1 "$SALIDA/escrituras-sin-permiso.txt"
echo "== colección destructiva CON --escrituras sobre la base DESECHABLE"
corre --coleccion "$ESC" --escrituras > "$SALIDA/escrituras.txt" || RC=1; grep -v '^OK ' "$SALIDA/escrituras.txt" || true
if [ -n "${NEWMAN:-}" ]; then
  DOCS="$RAIZ/docs/postman"
  for t in lectura:consulta-territorial-local:consulta-territorial:false \
           escrituras-sin-permiso:consulta-territorial-ESCRITURAS-DESTRUCTIVAS:consulta-territorial-ESCRITURAS-DESTRUCTIVAS:false \
           escrituras:consulta-territorial-ESCRITURAS-DESTRUCTIVAS:consulta-territorial-ESCRITURAS-DESTRUCTIVAS:true; do
    IFS=: read -r nombre env col permitir <<< "$t"
    registrar_temporal "$SALIDA/env-$nombre.json"; registrar_temporal "$SALIDA/newman-$nombre.json"   # el informe JSON de Newman incluye las cabeceras Authorization: se borra
    "$PY" "$RAIZ/tests/postman/entorno_newman.py" "$DOCS/$env.postman_environment.json" "$SALIDA/tokens.json" "$SALIDA/env-$nombre.json" "$BASE" "$permitir"
    echo "== Newman: $nombre"
    "$NEWMAN" run "$DOCS/$col.postman_collection.json" -e "$SALIDA/env-$nombre.json" --working-dir "$DOCS" --reporters cli,json --reporter-json-export "$SALIDA/newman-$nombre.json" --color off > "$SALIDA/newman-$nombre.txt" 2>&1 || RC=1
    grep -E "^│ +(iterations|requests|test-scripts|prerequest-scripts|assertions)" "$SALIDA/newman-$nombre.txt" || tail -n 5 "$SALIDA/newman-$nombre.txt"
  done
fi
docker exec "$PG_postman_CONT" psql -U postgres -tA -F, -c "select (select count(*) from localidades),(select count(*) from indicadores),(select count(*) from fuentes),(select count(*) from observaciones)" | tee "$SALIDA/conteos-finales.txt"
echo "Salida en $SALIDA"
exit "${RC:-0}"
