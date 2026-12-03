#!/bin/sh
# Compone DATABASE_URL a partir de variables separadas (la contraseña llega solo por el entorno en tiempo de ejecución).
set -eu
: "${POSTGRES_PASSWORD:?falta la clave de la base}"
export DATABASE_URL="postgresql://${DB_USUARIO:-topweb}:${POSTGRES_PASSWORD}@${DB_HOST:-db}:5432/${DB_NOMBRE:-topweb}"
exec "$@"
