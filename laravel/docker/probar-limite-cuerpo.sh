#!/bin/sh
# Comprueba el límite de cuerpo en la imagen REAL (Apache + mod_php), sin base de datos ni
# credenciales: APP_KEY aleatoria efímera, puerto solo en loopback, contenedor desechable.
# Uso (desde laravel/): sh docker/probar-limite-cuerpo.sh
set -eu
IMG=consulta-laravel-limite:prueba; C=consulta-limite-prueba; P=18089
T=$(mktemp -d); trap 'docker rm -f $C >/dev/null 2>&1; rm -rf "$T"' EXIT
docker build -q -t $IMG . >/dev/null
docker run -d --name $C -p 127.0.0.1:$P:8080 -e APP_ENV=local -e APP_KEY="base64:$(head -c32 /dev/urandom | base64)" \
  -e DB_CONNECTION=pgsql -e DB_HOST=127.0.0.1 $IMG >/dev/null
sleep 6
head -c 1048576 /dev/zero | tr '\0' a > "$T/1m"; head -c 1048577 /dev/zero | tr '\0' a > "$T/1m1"
head -c 50000000 /dev/zero | tr '\0' a > "$T/50m"; printf '{}' > "$T/ok"
U=http://127.0.0.1:$P/api/v1/admin/fuentes; fallos=0
caso() { # nombre esperado args...
  n=$1; e=$2; shift 2
  r=$(curl -s -o "$T/r" -w '%{http_code} %{size_upload}' --max-time 30 -H 'Content-Type: application/json' "$@" $U)
  echo "$n -> $r $(head -c 120 "$T/r")"
  [ "${r%% *}" = "$e" ] || { echo "  FALLO: se esperaba $e"; fallos=1; }
}
caso "pequeño (llega a Laravel)" 401 --data-binary @"$T/ok"
caso "1 MiB exacto (llega a Laravel)" 401 --data-binary @"$T/1m"
caso "1 MiB + 1" 413 --data-binary @"$T/1m1"
caso "50 MB" 413 --data-binary @"$T/50m"
caso "PATCH 50 MB" 413 -X PATCH --data-binary @"$T/50m"
caso "Content-Length declarado 999999999" 413 -H 'Content-Length: 999999999' --data-binary @"$T/ok"
caso "chunked pequeño" 411 -H 'Transfer-Encoding: chunked' --data-binary @"$T/ok"
caso "chunked 50 MB" 411 -H 'Transfer-Encoding: chunked' --data-binary @"$T/50m"
# Un solo cuerpo JSON (PHP no se ejecutó tras el rechazo) y sin trazas en los registros.
curl -s -H 'Content-Type: application/json' --data-binary @"$T/1m1" $U > "$T/r"
[ "$(grep -o '"error"' "$T/r" | wc -l)" = 1 ] || { echo "FALLO: respuesta 413 duplicada (PHP se ejecutó)"; fallos=1; }
if docker logs $C 2>&1 | grep -q 'PAYLOAD_TOO_LARGE\|Stack trace'; then echo "FALLO: PHP registró la solicitud rechazada"; fallos=1; fi
docker stats --no-stream --format 'memoria del contenedor: {{.MemUsage}}' $C
[ $fallos = 0 ] && echo "OK" || exit 1
