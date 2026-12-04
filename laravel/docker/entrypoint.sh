#!/bin/sh
# Prepara cachés con la configuración recibida por entorno y arranca Apache.
# Si la configuración es insegura en producción, Laravel aborta aquí (ConfiguracionSegura).
set -eu
cd /var/www/html
php artisan config:cache
php artisan route:cache
php artisan view:cache
exec "$@"
