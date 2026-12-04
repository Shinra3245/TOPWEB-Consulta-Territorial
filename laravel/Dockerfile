# Imagen reproducible de la base Laravel/Blade: PHP 8.4 + Apache + pdo_pgsql.
# No contiene .env ni secretos: toda la configuración llega por variables de entorno.

FROM composer:2.8 AS dependencias
WORKDIR /app
COPY composer.json composer.lock ./
RUN composer install --no-dev --no-interaction --no-progress --prefer-dist --no-scripts --no-autoloader
COPY . .
RUN APP_ENV=build composer dump-autoload --no-dev --optimize --classmap-authoritative

# Etapa SOLO para pruebas: incluye dependencias de desarrollo. Uso: perfil `pruebas` de compose.yaml.
FROM php:8.4-cli-bookworm AS pruebas
RUN apt-get update && apt-get install -y --no-install-recommends libpq-dev unzip poppler-utils \
 && docker-php-ext-install pdo_pgsql && rm -rf /var/lib/apt/lists/*
COPY --from=composer:2.8 /usr/bin/composer /usr/bin/composer
WORKDIR /app
COPY composer.json composer.lock ./
RUN composer install --no-interaction --no-progress --prefer-dist --no-scripts --no-autoloader
COPY . .
RUN APP_ENV=testing composer dump-autoload
CMD ["vendor/bin/phpunit"]

# Etapa final (por omisión): imagen de ejecución sin dependencias de desarrollo.
FROM php:8.4-apache-bookworm AS app
RUN apt-get update \
 && apt-get install -y --no-install-recommends libpq-dev \
 && docker-php-ext-install pdo_pgsql opcache \
 && apt-get purge -y --auto-remove libpq-dev && apt-get install -y --no-install-recommends libpq5 \
 && rm -rf /var/lib/apt/lists/* \
 && a2enmod rewrite headers \
 && mv "$PHP_INI_DIR/php.ini-production" "$PHP_INI_DIR/php.ini" \
 && printf 'expose_php = Off\nupload_max_filesize = 2M\npost_max_size = 2113536\nmax_file_uploads = 1\n' > "$PHP_INI_DIR/conf.d/zz-seguridad.ini"

ENV APACHE_DOCUMENT_ROOT=/var/www/html/public \
    PORT=8080 \
    APP_ENV=production \
    APP_DEBUG=false \
    LOG_CHANNEL=stderr

COPY docker/apache.conf /etc/apache2/sites-available/000-default.conf
RUN sed -i 's/^Listen 80$/Listen ${PORT}/' /etc/apache2/ports.conf \
 && echo 'ServerTokens Prod\nServerSignature Off\nServerName localhost' > /etc/apache2/conf-enabled/zz-seguridad.conf \
 && chown -R www-data:www-data /var/run/apache2 /var/lock/apache2 /var/log/apache2

WORKDIR /var/www/html
COPY --from=dependencias --chown=www-data:www-data /app /var/www/html
COPY --chmod=0755 docker/entrypoint.sh /usr/local/bin/entrypoint

USER www-data
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
  CMD php -r 'exit(@file_get_contents("http://127.0.0.1:".getenv("PORT")."/salud") === false ? 1 : 0);'
ENTRYPOINT ["entrypoint"]
CMD ["apache2-foreground"]
