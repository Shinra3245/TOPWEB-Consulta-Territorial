#!/bin/sh
# Comprueba el límite de cuerpo (JSON 1 MiB; importación CSV 2 MiB + 16 KiB) en la imagen REAL (Apache + mod_php), sin base de datos ni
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
# Importación CSV (multipart): 2 MiB de archivo + 16 KiB de envoltura = 2 113 536 bytes por solicitud.
I=http://127.0.0.1:$P/api/v1/admin/importaciones/observaciones
head -c 2097152 /dev/zero | tr '\0' a > "$T/2m"; head -c 2113537 /dev/zero | tr '\0' a > "$T/2m16k1"
icaso() { n=$1; e=$2; shift 2
  r=$(curl -s -o "$T/r" -w '%{http_code} %{size_upload}' --max-time 30 "$@" $I)
  echo "importación: $n -> $r $(head -c 120 "$T/r")"
  [ "${r%% *}" = "$e" ] || { echo "  FALLO: se esperaba $e"; fallos=1; }
}
icaso "multipart con archivo de 2 MiB exactos (llega a Laravel)" 401 -F "archivo=@$T/2m;type=text/csv"
icaso "multipart con archivo de 2 MiB + 16 KiB" 413 -F "archivo=@$T/2m16k1;type=text/csv"
icaso "multipart de 50 MB" 413 -F "archivo=@$T/50m;type=text/csv"
icaso "multipart chunked" 411 -H 'Transfer-Encoding: chunked' -F "archivo=@$T/ok;type=text/csv"
icaso "Content-Length declarado 2113537" 413 -H 'Content-Length: 2113537' --data-binary @"$T/ok"
caso "JSON de 2 MiB en otra ruta (sigue 1 MiB)" 413 --data-binary @"$T/2m"
for v in upload_max_filesize post_max_size max_file_uploads; do echo "php.ini $v=$(docker exec $C php -r "echo ini_get('$v');")"; done
[ -z "$(docker exec $C sh -c 'ls /tmp | grep -i php' 2>/dev/null)" ] && echo "sin temporales de subida residuales en /tmp" || { echo "FALLO: temporales residuales"; fallos=1; }
# Un solo cuerpo JSON (PHP no se ejecutó tras el rechazo) y sin trazas en los registros.
curl -s -H 'Content-Type: application/json' --data-binary @"$T/1m1" $U > "$T/r"
[ "$(grep -o '"error"' "$T/r" | wc -l)" = 1 ] || { echo "FALLO: respuesta 413 duplicada (PHP se ejecutó)"; fallos=1; }
if docker logs $C 2>&1 | grep -q 'PAYLOAD_TOO_LARGE\|Stack trace'; then echo "FALLO: PHP registró la solicitud rechazada"; fallos=1; fi
docker stats --no-stream --format 'memoria del contenedor: {{.MemUsage}}' $C
[ $fallos = 0 ] && echo "OK" || exit 1
