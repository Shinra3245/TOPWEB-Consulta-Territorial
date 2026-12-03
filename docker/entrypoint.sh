#!/bin/sh
# Compone DATABASE_URL a partir de variables separadas. La clave llega solo por el entorno y se CODIFICA como componente de URL
# (@ : / # % ? espacio, etc.); nada se pasa por argumentos de línea de comandos ni se imprime.
set -eu
: "${POSTGRES_PASSWORD:?falta la clave de la base}"
: "${DB_USUARIO:=topweb}" "${DB_HOST:=db}" "${DB_NOMBRE:=topweb}"
export DB_USUARIO DB_HOST DB_NOMBRE
DATABASE_URL="$(python -c 'import os, urllib.parse as u
q = lambda k: u.quote(os.environ[k], safe="")
print("postgresql" + "://" + q("DB_USUARIO") + ":" + q("POSTGRES_PASSWORD") + "@" + q("DB_HOST") + ":5432/" + q("DB_NOMBRE"))')"
export DATABASE_URL
exec "$@"
