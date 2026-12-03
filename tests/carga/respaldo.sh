#!/usr/bin/env bash
# Respaldo y restauración T13 en PostgreSQL 17 DESECHABLE: origen y destino son contenedores nuevos e independientes
# (claves aleatorias, puertos libres); ninguna base existente se toca. Verifica integridad tras restaurar.
# Uso: PY=/ruta/venv/bin/python tests/carga/respaldo.sh [directorio_base]
# Crea <directorio_base>/ensayo-XXXXXX (nuevo, 0700) y escribe ahí (incluido respaldo.dump); no toca lo que ya haya en <directorio_base>.
source "$(dirname "$0")/lib.sh"
# Nunca se escribe en una carpeta existente: los resultados van a una subcarpeta NUEVA (ver salida_segura en lib.sh).
SALIDA="$(salida_segura "${1:-}")" || exit 1
now() { date +%s.%N; }
pg_nuevo origen; migrar "$PG_origen_URL"
(cd "$RAIZ/backend" && DATABASE_URL="$PG_origen_URL" "$PY" -m app.services.carga_dataset > "$SALIDA/carga_dataset.log" 2>&1)
# datos de aplicación adicionales para que el respaldo no sea solo el dataset: usuarios y un administrador
docker exec "$PG_origen_CONT" psql -U postgres -q -c "insert into usuarios(firebase_uid,nombre,correo,rol) values ('resp-a','Admin','resp-a@example.com','administrador'),('resp-c','Consulta','resp-c@example.com','consulta')"
docker exec "$PG_origen_CONT" psql -U postgres -tA -F, -c "select 'localidades',count(*) from localidades union all select 'indicadores',count(*) from indicadores union all select 'observaciones',count(*) from observaciones union all select 'fuentes',count(*) from fuentes union all select 'usuarios',count(*) from usuarios" > "$SALIDA/filas_origen.csv"

# 1) respaldo lógico en formato custom (comprimido); queda en el equipo local, fuera del repositorio
T0=$(now); docker exec "$PG_origen_CONT" pg_dump -U postgres -Fc --no-owner postgres > "$SALIDA/respaldo.dump"; T1=$(now)
TAM=$(stat -c %s "$SALIDA/respaldo.dump"); SHA=$(sha256sum "$SALIDA/respaldo.dump" | cut -d' ' -f1)
docker exec -i "$PG_origen_CONT" pg_restore -U postgres --list < "$SALIDA/respaldo.dump" > /dev/null   # el archivo es legible

# 2) restauración en un servidor NUEVO e independiente (sin migrar: el esquema viene del respaldo)
pg_nuevo destino
T2=$(now); docker exec -i "$PG_destino_CONT" pg_restore -U postgres --exit-on-error --no-owner -d postgres < "$SALIDA/respaldo.dump"; T3=$(now)

# 3) verificación: contenido, esquema, secuencias y respuestas de la API idénticos; sin huérfanas ni restricciones sin validar
# las URL (con clave) pasan por el entorno, nunca por argv
TOPWEB_VERIF_ORIGEN="$PG_origen_URL" TOPWEB_VERIF_DESTINO="$PG_destino_URL" "$PY" "$RAIZ/tests/carga/verificar_restauracion.py" > "$SALIDA/verificacion.json" && VERIF=0 || VERIF=$?

# 4) las secuencias siguen siendo utilizables tras restaurar (un alta no colisiona); se revierte
SEC=$(docker exec "$PG_destino_CONT" psql -U postgres -tA -c "begin; insert into localidades(clave_oficial,nombre,municipio) values ('999999999','prueba','prueba') returning id; rollback;" | grep -E '^[0-9]+$' | head -1)
MAXID=$(docker exec "$PG_destino_CONT" psql -U postgres -tA -c "select max(id) from localidades")

# 5) control negativo: una restauración con UNA fila menos debe ser detectada como distinta
docker exec "$PG_destino_CONT" psql -U postgres -q -c "create database ctrl template postgres"
docker exec "$PG_destino_CONT" psql -U postgres -d ctrl -q -c "delete from observaciones where id=(select min(id) from observaciones)"
CTRL_URL="${PG_destino_URL%/postgres}/ctrl"
TOPWEB_VERIF_ORIGEN="$PG_origen_URL" TOPWEB_VERIF_DESTINO="$CTRL_URL" "$PY" "$RAIZ/tests/carga/verificar_restauracion.py" --esperar-diferencias > "$SALIDA/control_negativo.json" && CTRL=0 || CTRL=$?

# 6) el origen no cambió
docker exec "$PG_origen_CONT" psql -U postgres -tA -F, -c "select 'localidades',count(*) from localidades union all select 'indicadores',count(*) from indicadores union all select 'observaciones',count(*) from observaciones union all select 'fuentes',count(*) from fuentes union all select 'usuarios',count(*) from usuarios" > "$SALIDA/filas_origen_despues.csv"
cmp -s "$SALIDA/filas_origen.csv" "$SALIDA/filas_origen_despues.csv" && ORIG=igual || ORIG=CAMBIO

# resumen: valores por argv (clave=valor); la ruta de salida nunca se interpola dentro de código
"$PY" "$RAIZ/tests/carga/escribir_resumen.py" "$SALIDA/respaldo.json" "$SALIDA/filas_origen.csv" \
  "formato=pg_dump -Fc (comprimido) con PostgreSQL 17" "tamano_bytes=$TAM" "sha256=$SHA" \
  "segundos_respaldo=$("$PY" -c 'import sys; print(round(float(sys.argv[2]) - float(sys.argv[1]), 2))' "$T0" "$T1")" \
  "segundos_restauracion=$("$PY" -c 'import sys; print(round(float(sys.argv[2]) - float(sys.argv[1]), 2))' "$T2" "$T3")" \
  "verificacion_exit=$VERIF" "control_negativo_detectado=$([ "$CTRL" = 0 ] && echo true || echo false)" \
  "origen_sin_cambios=$([ "$ORIG" = igual ] && echo true || echo false)" \
  "alta_tras_restaurar_id=$SEC" "max_id_localidades=$MAXID" "commit_base=$(git -C "$RAIZ" rev-parse --short HEAD)" \
  "arbol_de_trabajo=$([ -z "$(git -C "$RAIZ" status --porcelain -- backend frontend tests/carga tests/backend)" ] && echo "sin cambios" || echo "CON CAMBIOS sin confirmar")"
cat "$SALIDA/respaldo.json"; echo "Salida en $SALIDA (el .dump contiene datos de prueba; no se versiona)"
[ "$VERIF" = 0 ] && [ "$CTRL" = 0 ] && [ "$ORIG" = igual ]
