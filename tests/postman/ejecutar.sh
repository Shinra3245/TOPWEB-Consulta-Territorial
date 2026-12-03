#!/usr/bin/env bash
# Valida la colección Postman contra la API real con Firebase SIMULADO y PostgreSQL 17 DESECHABLE (T15).
# Uso: PY=/ruta/venv/bin/python tests/postman/ejecutar.sh [directorio_base]   (escribe en <directorio_base>/ensayo-XXXXXX, nuevo)
# Con NEWMAN=/ruta/newman usa Newman (si está instalado); si no, el ejecutor mínimo de la biblioteca estándar.
source "$(dirname "$0")/../carga/lib.sh"
SALIDA="$(salida_segura "${1:-}")" || exit 1
registrar_temporal "$SALIDA/tokens.json"
PUERTO="$(puerto_libre)"
pg_nuevo postman; migrar "$PG_postman_URL"
(cd "$RAIZ/backend" && TOPWEB_POSTMAN_DB="$PG_postman_URL" TOPWEB_POSTMAN_OUT="$SALIDA" TOPWEB_POSTMAN_PORT="$PUERTO" "$PY" "$RAIZ/tests/postman/servidor.py" > "$SALIDA/api.log" 2>&1) & SRV=$!
espera_api "$PUERTO" || { echo "la API no arrancó"; exit 1; }
RC=0
COL="$RAIZ/docs/postman/consulta-territorial.postman_collection.json"
BASE="http://127.0.0.1:$PUERTO/api/v1"
echo "== solo lecturas y errores (escrituras OMITIDAS por defecto)"
"$PY" "$RAIZ/tests/postman/ejecutar_coleccion.py" --coleccion "$COL" --base-url "$BASE" --tokens "$SALIDA/tokens.json" --dir-trabajo "$RAIZ/docs/postman" > "$SALIDA/sin-escrituras.txt" || RC=1; tail -n 1 "$SALIDA/sin-escrituras.txt"
echo "== con escrituras sobre la base DESECHABLE (--escrituras)"
"$PY" "$RAIZ/tests/postman/ejecutar_coleccion.py" --coleccion "$COL" --base-url "$BASE" --tokens "$SALIDA/tokens.json" --dir-trabajo "$RAIZ/docs/postman" --escrituras > "$SALIDA/con-escrituras.txt" || RC=1; grep -v '^OK ' "$SALIDA/con-escrituras.txt" || true
docker exec "$PG_postman_CONT" psql -U postgres -tA -F, -c "select (select count(*) from localidades),(select count(*) from indicadores),(select count(*) from fuentes),(select count(*) from observaciones)" | tee "$SALIDA/conteos-finales.txt"
echo "Salida en $SALIDA"
exit "${RC:-0}"
