#!/usr/bin/env bash
# Valida las colecciones Postman con Newman REAL contra el servidor HTTP de LARAVEL (php -S), PostgreSQL 17 DESECHABLE
# (contenedor nuevo, clave aleatoria efímera) y Firebase SIMULADO (par RSA efímero; nunca el proyecto real ni un entorno hospedado).
# Uso: NEWMAN=/ruta/aislada/node_modules/.bin/newman tests/postman/ejecutar_laravel.sh [directorio_base]
# Requisitos: composer install hecho en laravel/, docker y newman instalado aislado fuera del repositorio. PHP: el local si tiene
# pdo_pgsql; si no, PHP_IMAGEN (p. ej. la etapa `pruebas` de laravel/Dockerfile) con red del anfitrión y las mismas rutas montadas.
source "$(dirname "$0")/../carga/lib.sh"
: "${NEWMAN:?defina NEWMAN=/ruta/al/newman (instalado aislado: npm install --ignore-scripts newman@6)}"
# Variables heredadas que podrían redirigir la conexión (DB_URL prevalece en Laravel; PG* en libpq; APP_CONFIG_CACHE apunta a otra caché).
unset DATABASE_URL APP_CONFIG_CACHE PGHOST PGHOSTADDR PGPORT PGDATABASE PGUSER PGPASSWORD PGPASSFILE PGSERVICE PGSERVICEFILE PGSSLMODE PGOPTIONS
for v in $(compgen -e | grep -E '^DB_' || true); do unset "$v"; done
export DB_URL=""   # definida y vacía: un laravel/.env no puede rellenarla (Dotenv no sobrescribe variables existentes)
if [ -e "$RAIZ/laravel/bootstrap/cache/config.php" ]; then
  echo "ERROR: existe laravel/bootstrap/cache/config.php (caché de configuración ajena); bórrela antes del ensayo. No se toca nada." >&2; exit 1
fi
SALIDA="$(salida_segura "${1:-}")" || exit 1
registrar_temporal "$SALIDA/tokens.json"; registrar_temporal "$SALIDA/cert.pem"
pg_nuevo postman
# Se descompone la URL efímera en variables DB_* (sin imprimirla).
eval "$("$PY" - "$PG_postman_URL" <<'PYEOF'
import shlex, sys
from urllib.parse import urlsplit
u = urlsplit(sys.argv[1])
for k, v in {"DB_HOST": u.hostname, "DB_PORT": u.port, "DB_USERNAME": u.username, "DB_PASSWORD": u.password, "DB_DATABASE": u.path.lstrip("/")}.items():
    print(f"export {k}={shlex.quote(str(v))}")
PYEOF
)"
export DB_CONNECTION=pgsql DB_SSLMODE=disable APP_ENV=local APP_DEBUG=false LOG_CHANNEL=stderr SESSION_DRIVER=array CACHE_STORE=array
export APP_KEY="base64:$(head -c 32 /dev/urandom | base64)" FIREBASE_PROJECT_ID="proyecto-simulado-postman" TOPWEB_POSTMAN_SIMULADO=1
export TOPWEB_POSTMAN_CERT="$SALIDA/cert.pem" FIREBASE_REGISTRO_PUBLICO=false   # como en producción por omisión; la 4.ª pasada lo activa
export TOPWEB_POSTMAN_ESPERADO_HOST="$DB_HOST" TOPWEB_POSTMAN_ESPERADO_PUERTO="$DB_PORT" TOPWEB_POSTMAN_ESPERADO_BASE="$DB_DATABASE"
export TOPWEB_POSTMAN_MARCA="topweb-postman-$(head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n')"
# Marca en la base del contenedor recién creado (vía docker exec, sin red): la verificación exige leerla por la conexión de Laravel.
docker exec "$PG_postman_CONT" psql -q -U postgres -c "COMMENT ON DATABASE postgres IS '$TOPWEB_POSTMAN_MARCA'" >/dev/null
redactar() { sed -e "s|${DB_PASSWORD}|[REDACTADO]|g" -e "s|${APP_KEY#base64:}|[REDACTADO]|g" "$1"; }
L="$RAIZ/laravel"
VARS=(DB_URL DB_CONNECTION DB_HOST DB_PORT DB_USERNAME DB_PASSWORD DB_DATABASE DB_SSLMODE APP_ENV APP_DEBUG LOG_CHANNEL SESSION_DRIVER CACHE_STORE
      APP_KEY FIREBASE_PROJECT_ID FIREBASE_REGISTRO_PUBLICO TOPWEB_POSTMAN_SIMULADO TOPWEB_POSTMAN_CERT
      TOPWEB_POSTMAN_ESPERADO_HOST TOPWEB_POSTMAN_ESPERADO_PUERTO TOPWEB_POSTMAN_ESPERADO_BASE TOPWEB_POSTMAN_MARCA)
if php -m 2>/dev/null | grep -qx pdo_pgsql; then
  php_() { php "$@"; }
  php_servidor() { php "$@" & SRV=$!; }
else
  : "${PHP_IMAGEN:?el PHP local no tiene pdo_pgsql: defina PHP_IMAGEN (docker build --target pruebas laravel/)}"
  ENVS=(); for v in "${VARS[@]}"; do ENVS+=(-e "$v"); done   # solo nombres: los valores no aparecen en argv
  DOCKER_PHP=(docker run --rm --network host --user "$(id -u):$(id -g)" "${ENVS[@]}" -v "$RAIZ:$RAIZ" -v "$SALIDA:$SALIDA" -w "$RAIZ")
  php_() { "${DOCKER_PHP[@]}" "$PHP_IMAGEN" php "$@"; }
  php_servidor() { CONTENEDORES+=("topweb-postman-laravel-$$"); "${DOCKER_PHP[@]}" --name "topweb-postman-laravel-$$" "$PHP_IMAGEN" php "$@" & SRV=$!; }
fi
# Fail-closed: configuración efectiva (sin conexión) y luego marca del contenedor, ANTES de migrar o cargar.
php_ "$RAIZ/tests/postman/laravel/verificar_destino.php" > "$SALIDA/destino.log" 2>&1 || { echo "destino no verificado"; redactar "$SALIDA/destino.log"; exit 1; }
php_ "$RAIZ/tests/postman/laravel/verificar_destino.php" --marca >> "$SALIDA/destino.log" 2>&1 || { echo "destino no verificado"; redactar "$SALIDA/destino.log"; exit 1; }
[ "$(grep -c '^destino verificado' "$SALIDA/destino.log")" = 2 ] || { echo "destino no verificado"; redactar "$SALIDA/destino.log"; exit 1; }
cat "$SALIDA/destino.log"
php_ "$L/artisan" migrate --force --no-interaction > "$SALIDA/migrar.log" 2>&1 || { echo "falló la migración"; redactar "$SALIDA/migrar.log"; exit 1; }
php_ "$L/artisan" datos:cargar-t02 --no-interaction > "$SALIDA/carga-t02.log" 2>&1 || { echo "falló la carga T02"; redactar "$SALIDA/carga-t02.log"; exit 1; }
php_ "$RAIZ/tests/postman/laravel/preparar.php" "$SALIDA"
PUERTO="$(puerto_libre)"
arrancar() {
  php_servidor -S "127.0.0.1:$PUERTO" -t "$L/public" "$RAIZ/tests/postman/laravel/router.php" >> "$SALIDA/laravel.log" 2>&1
  for _ in $(seq 1 30); do curl -fs "http://127.0.0.1:$PUERTO/salud" >/dev/null 2>&1 && break; sleep 1; done
  curl -fs "http://127.0.0.1:$PUERTO/salud" >/dev/null || { echo "Laravel no arrancó"; redactar "$SALIDA/laravel.log" | tail -n 20; exit 1; }
}
detener() {
  kill "$SRV" 2>/dev/null || true; docker rm -f "topweb-postman-laravel-$$" >/dev/null 2>&1 || true; wait "$SRV" 2>/dev/null || true
  for _ in $(seq 1 30); do curl -fs "http://127.0.0.1:$PUERTO/salud" >/dev/null 2>&1 || break; sleep 1; done
}
arrancar
conteos() { docker exec "$PG_postman_CONT" psql -U postgres -tA -F, -c "select (select count(*) from localidades),(select count(*) from indicadores),(select count(*) from fuentes),(select count(*) from observaciones)"; }
echo "conteos iniciales: $(conteos | tee "$SALIDA/conteos-iniciales.txt")"
RC=0; DOCS="$RAIZ/docs/postman"; BASE="http://127.0.0.1:$PUERTO/api/v1"
ESC=consulta-territorial-ESCRITURAS-DESTRUCTIVAS
for t in lectura:consulta-territorial-local:consulta-territorial:false:false \
         escrituras-sin-permiso:$ESC:$ESC:false:false \
         escrituras:$ESC:$ESC:true:false \
         registro-activo:$ESC:$ESC:true:true; do
  IFS=: read -r nombre env col permitir registro <<< "$t"
  CARPETA=()
  if [ "$registro" = true ]; then
    # 4.ª pasada: se reinicia Laravel con el registro público ACTIVO y solo se ejecuta la carpeta 06 (usuarios ya existentes: no escribe).
    detener; export FIREBASE_REGISTRO_PUBLICO=true; arrancar
    CARPETA=(--folder "06 Registro (alta idempotente; resultado según registro_publico)")
  fi
  registrar_temporal "$SALIDA/env-$nombre.json"; registrar_temporal "$SALIDA/newman-$nombre.json"   # contienen tokens simulados / cabeceras Authorization
  "$PY" "$RAIZ/tests/postman/entorno_newman.py" "$DOCS/$env.postman_environment.json" "$SALIDA/tokens.json" "$SALIDA/env-$nombre.json" "$BASE" "$permitir" "$registro"
  echo "== Newman (Laravel): $nombre"
  "$NEWMAN" run "$DOCS/$col.postman_collection.json" -e "$SALIDA/env-$nombre.json" "${CARPETA[@]}" --working-dir "$DOCS" --reporters cli,json \
    --reporter-json-export "$SALIDA/newman-$nombre.json" --color off --disable-unicode > "$SALIDA/newman-$nombre.txt" 2>&1 || RC=1
  "$PY" - "$SALIDA/newman-$nombre.json" <<'PYEOF' | tee "$SALIDA/resumen-$nombre.txt"
import json, sys
r = json.load(open(sys.argv[1]))["run"]
s = r["stats"]; ej = sum(1 for e in r["executions"] if e.get("response"))
print(json.dumps({"peticiones_enviadas": ej, "items": s["items"]["total"], "aserciones": s["assertions"]["total"],
                  "aserciones_fallidas": s["assertions"]["failed"], "fallos": [f["source"]["name"] + ": " + f["error"]["message"] for f in r["failures"]]}, ensure_ascii=False))
PYEOF
done
echo "conteos finales: $(conteos | tee "$SALIDA/conteos-finales.txt")"
cmp -s "$SALIDA/conteos-iniciales.txt" "$SALIDA/conteos-finales.txt" && echo "base igual que al inicio" || { echo "LA BASE CAMBIÓ"; RC=1; }
echo "Salida en $SALIDA"
exit "$RC"
