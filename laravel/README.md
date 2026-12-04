# Consulta Territorial — base Laravel/Blade

Base técnica del proyecto conforme a la propuesta académica entregada (Laravel/Blade y PostgreSQL; Firebase Authentication y publicación en Render/Cloudflare como fases posteriores). Vive en este directorio propio y **no sustituye ni modifica** el frontend React ni el backend FastAPI del resto del repositorio.

## Qué incluye hoy

| Elemento | Estado |
| --- | --- |
| Laravel 13 con vistas Blade (`resources/views`) | Implementado |
| `GET /salud` — vida del proceso, sin tocar la base | Implementado y probado |
| `GET /salud/bd` — ejecuta `select 1` real en PostgreSQL; 503 genérico si falla | Implementado y probado |
| Encabezados de seguridad (CSP, `nosniff`, `X-Frame-Options`, HSTS bajo HTTPS) | Implementado y probado |
| Negativa a arrancar en `production`/`staging` con `APP_DEBUG=true`, sin `APP_KEY`, sin `pgsql` o sin `https://` | Implementado y probado |
| Modelos y migraciones PostgreSQL (usuarios, localidades, indicadores, fuentes, observaciones) — ver [docs/MODELO.md](docs/MODELO.md) | Implementado y probado en PostgreSQL desechable |
| Middleware `firebase` y `rol:…` (verificación de ID token y rol desde PostgreSQL) — ver [docs/AUTENTICACION.md](docs/AUTENTICACION.md) | Probado solo con tokens simulados; aún no protege rutas productivas |
| Comando `php artisan datos:cargar-t02` (carga explícita, validada, idempotente y transaccional del dataset T02) — ver [docs/CARGA-T02.md](docs/CARGA-T02.md) | Probado en PostgreSQL desechable; no ejecutado en bases reales |
| API de lectura `/api/v1` (localidades, detalle, fuentes, indicadores, comparación) con Firebase/rol — ver [docs/API-LECTURA.md](docs/API-LECTURA.md) | Probada en PostgreSQL desechable con tokens simulados |
| Fichas PDF individual y comparativa (`/api/v1/fichas/...`) — ver [docs/FICHAS-PDF.md](docs/FICHAS-PDF.md) | Probadas con PDF reales en PostgreSQL desechable y tokens simulados |
| Imagen Docker PHP 8.4 + Apache + `pdo_pgsql`, usuario sin privilegios | Construida y verificada localmente |

## Qué NO incluye (fases futuras, no terminadas)

Catálogo de localidades, mapa, comparación, fichas PDF, validación con Firebase real, rutas protegidas productivas y administración, importación CSV y despliegue en Render/Cloudflare. No hay rutas de inicio de sesión ni datos sembrados; las rutas `storage/{path}` de Laravel están desactivadas.

## Ejecución local sin Docker

Requiere PHP ≥ 8.3 con `pdo_pgsql` (para `/salud/bd` contra PostgreSQL) y Composer.

```sh
cd laravel
composer install
cp .env.example .env
php artisan key:generate
# complete DB_PASSWORD y los datos de su PostgreSQL local en .env
php artisan serve --port=8080
```

## Ejecución local con Docker Compose

`compose.yaml` de este directorio es independiente del `compose.yaml` raíz (FastAPI/React). Lee `laravel/.env`, que debe definir al menos:

```sh
APP_KEY=        # salida de: php artisan key:generate --show
DB_PASSWORD=    # una clave propia, solo local
```

```sh
cd laravel
docker compose up -d --build
curl http://127.0.0.1:8080/salud      # {"estado":"ok",...}
curl http://127.0.0.1:8080/salud/bd   # {"estado":"ok","base_datos":"disponible"}
docker compose down        # conserva el volumen; `down -v` lo borra
```

Los puertos se publican solo en `127.0.0.1`. La imagen arranca en `APP_ENV=production` por omisión: sin `APP_KEY`, con `APP_DEBUG=true` o con `APP_URL` no HTTPS se detiene en el arranque.

## Pruebas

```sh
cd laravel
vendor/bin/phpunit      # SQLite en memoria; omite la suite Postgres
docker compose --profile pruebas run --rm --build pruebas   # incluye PostgreSQL real desechable
vendor/bin/pint --test  # estilo
```

Cubren: portada Blade, ambas rutas de salud (incluido el 503 sin filtrar detalles de conexión), encabezados de seguridad, superficie mínima de rutas, rechazo de arranque con configuración insegura y ausencia de secretos en `.env.example`, `.gitignore` y `.dockerignore`.
