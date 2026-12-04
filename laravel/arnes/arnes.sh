#!/bin/sh
# Arnés local Firebase real + Laravel real + PostgreSQL desechable.
#   sh arnes/arnes.sh subir   → construye y levanta en http://127.0.0.1:${ARNES_PUERTO:-8099}/arnes/
#   sh arnes/arnes.sh bajar   → detiene y elimina contenedores, red y base (tmpfs)
# Lee arnes/privado.env (fuera de Git) y exporta sus valores SOLO a este proceso; no los imprime.
set -eu
cd "$(dirname "$0")"
accion=${1:-subir}

if [ "$accion" = bajar ]; then
  ARNES_APP_KEY=x FIREBASE_PROJECT_ID=x ARNES_UID_CONSULTA=x FIREBASE_WEB_API_KEY=x FIREBASE_WEB_AUTH_DOMAIN=x \
    docker compose down -v --remove-orphans
  exit 0
fi
[ "$accion" = subir ] || { echo "Uso: sh arnes/arnes.sh subir|bajar" >&2; exit 2; }

ARCHIVO=${ARNES_PRIVADO:-privado.env}
[ -f "$ARCHIVO" ] || { echo "Falta arnes/$ARCHIVO (copie privado.env.ejemplo y complete los valores)." >&2; exit 1; }
if git ls-files --error-unmatch "$ARCHIVO" >/dev/null 2>&1; then
  echo "arnes/$ARCHIVO está versionado en Git: se aborta." >&2; exit 1
fi
git check-ignore -q "$ARCHIVO" || { echo "arnes/$ARCHIVO no está ignorado por Git: se aborta." >&2; exit 1; }
chmod 600 "$ARCHIVO"

# Lectura estricta: solo cuatro claves conocidas, valores con formato acotado (sin comillas ni
# metacaracteres, así no pueden inyectar nada en la configuración de nginx ni en el JS).
valor() { sed -n "s/^$1=//p" "$ARCHIVO" | tail -n 1; }
FIREBASE_PROJECT_ID=$(valor FIREBASE_PROJECT_ID)
FIREBASE_WEB_API_KEY=$(valor FIREBASE_WEB_API_KEY)
FIREBASE_WEB_AUTH_DOMAIN=$(valor FIREBASE_WEB_AUTH_DOMAIN)
ARNES_UID_CONSULTA=$(valor ARNES_UID_CONSULTA)
comprobar() { printf '%s' "$2" | grep -Eq "$3" || { echo "Valor inválido para $1." >&2; exit 1; }; }
comprobar FIREBASE_PROJECT_ID "$FIREBASE_PROJECT_ID" '^[a-z0-9-]{4,40}$'
comprobar FIREBASE_WEB_API_KEY "$FIREBASE_WEB_API_KEY" '^[A-Za-z0-9_-]{20,64}$'
comprobar FIREBASE_WEB_AUTH_DOMAIN "$FIREBASE_WEB_AUTH_DOMAIN" '^[a-z0-9.-]{4,253}$'
comprobar ARNES_UID_CONSULTA "$ARNES_UID_CONSULTA" '^[A-Za-z0-9]{1,128}$'
[ "$FIREBASE_PROJECT_ID" = consulta-territorial-topweb ] || [ "$FIREBASE_PROJECT_ID" = consulta-ejemplo ] || { echo "Proyecto Firebase no permitido." >&2; exit 1; }

# APP_KEY efímera: nueva en cada arranque, solo en el entorno de este proceso.
ARNES_APP_KEY="base64:$(head -c 32 /dev/urandom | base64)"
export FIREBASE_PROJECT_ID FIREBASE_WEB_API_KEY FIREBASE_WEB_AUTH_DOMAIN ARNES_UID_CONSULTA ARNES_APP_KEY

docker compose up -d --build --wait db app proxy
docker compose logs preparar 2>/dev/null | grep -E 'Usuario consulta registrado|cargad|Migrat' | sed 's/^[^|]*| //' || true
echo "Arnés listo: http://127.0.0.1:${ARNES_PUERTO:-8099}/arnes/  (detener: sh arnes/arnes.sh bajar)"
