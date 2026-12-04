FROM php:8.4-cli-alpine
RUN apk add --no-cache libpq-dev && docker-php-ext-install pgsql
WORKDIR /app
COPY check.php server.php /app/
USER nobody
CMD ["sh", "-c", "php /app/check.php > /tmp/resultado.json; exec php -S 0.0.0.0:${PORT:-10000} /app/server.php"]
