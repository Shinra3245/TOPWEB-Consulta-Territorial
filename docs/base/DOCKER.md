# Docker Compose: desarrollo y demostración local

Estado: 3 de diciembre de 2026 (T18). **Es un entorno local, no un despliegue**: sin HTTPS, sin proveedor, sin dominio, sin Firebase real y sin claves. El frontend se sirve con `vite preview` (servidor de demostración) y PostgreSQL escucha solo en `127.0.0.1`. No acredita producción, restauración operativa ni uso por personas.

## Archivos

| Archivo | Qué es |
|---|---|
| `compose.yaml` | `db` (PostgreSQL 17 real/persistente), `migrar` y `cargar` (pasos explícitos), `api`, `db-simulada` + `api-simulada` (solo demostración, base aparte y efímera), `frontend`, `db-pruebas` |
| `docker/backend.Dockerfile` | Imagen de la API (Python 3.12, usuario no root `10001`, sin migrar al arrancar). Etapas `base`, `simulado` y `api` (la final) |
| `docker/frontend.Dockerfile` | `npm ci`, `npm run build` y `vite preview` en el puerto 5188 |
| `docker/entrypoint.sh` | Compone `DATABASE_URL` a partir de `POSTGRES_PASSWORD` (heredada del entorno, nunca escrita en archivos) **codificándola como componente de URL**, de modo que `@ : / # % ?`, espacios, comillas, etc. se conservan; y ejecuta el comando |
| `docker/servidor_simulado.py` | API con Firebase **simulado** (clave RSA efímera); exige `TOPWEB_SIMULADO=1`; idempotente |
| `.env.example`, `.dockerignore` | Variables sin valores; el contexto excluye `.git`, `node_modules`, `.env`, `docs/justificacion` |

## Variables y puertos

Copie `.env.example` a `.env` (ignorado por Git) y defina **`POSTGRES_PASSWORD`**: sin ella `db` no arranca y `docker/entrypoint.sh` aborta (no hay contraseña por omisión). Puertos publicados solo en loopback; cámbielos si ya están ocupados:

| Variable | Por omisión | Servicio |
|---|---|---|
| `API_PUERTO` | `8018` | API (contrato del proyecto) |
| `FRONT_PUERTO` | `5188` | Frontend (contrato del proyecto) |
| `DB_PUERTO` | `55432` | PostgreSQL de la demostración |
| `DB_PRUEBAS_PUERTO` | `55433` | PostgreSQL de pruebas (perfil `pruebas`) |
| `COMPOSE_PROJECT_NAME` | `topweb-demo` | Prefijo de contenedores, red y volumen: use otro nombre para no mezclar entornos |
| `TOPWEB_CORS_ORIGINS` | vacío | Orígenes extra; en desarrollo ya se permiten `localhost:5188` y `127.0.0.1:5188`. Con el proxy de Vite el navegador llama a `/api` en el mismo origen, así que CORS no interviene |
| `FIREBASE_PROJECT_ID` | vacío | Sin él las rutas protegidas responden 503 `AUTH_UNAVAILABLE` (con Bearer) o 401 `AUTH_REQUIRED` (sin cabecera) |
| `VITE_FIREBASE_*` | vacías | Se incrustan al **compilar** el frontend; vacías, la interfaz avisa que el acceso no está configurado |

## Uso

```bash
cp .env.example .env && $EDITOR .env           # defina POSTGRES_PASSWORD
docker compose up -d --wait db                 # base persistente (volumen con nombre datos_pg)
docker compose --profile migrar run --rm migrar   # alembic upgrade head (explícito; no corre solo)
docker compose --profile cargar run --rm cargar  # dataset T02 (20 localidades, 60 observaciones); idempotente
docker compose up -d --wait api frontend       # API real + frontend: http://127.0.0.1:5188
```

La API real **no puede iniciar sesión por sí sola**: necesita `FIREBASE_PROJECT_ID` y tokens reales de un proyecto Firebase del equipo, que este repositorio no tiene.

### Recorrido de demostración con tokens simulados (aislado de la base real)

```bash
docker compose stop api
API_HOST=api-simulada docker compose --profile simulado up -d api-simulada frontend
docker compose exec -T api-simulada cat /tmp/tokens-simulados.json   # tokens de 1 h, solo dentro del contenedor
```

La simulación vive en su **propia base**: el servicio `db-simulada` (base `simulada`, en `tmpfs`, sin volumen ni puerto publicado). `api-simulada` **no depende de `db`**, no usa su volumen y se niega a arrancar contra cualquier base distinta de `simulada`/`db-simulada` (comprobado por una prueba). Migra esa base, crea dos usuarios ficticios (`consulta` y `administrador`) y carga el dataset T02 solo allí. Alternar entre `api` y `api-simulada` no mezcla identidades ni datos: la base real conserva exactamente sus filas. La imagen `api` real **no contiene** el código ni los ayudantes de la simulación (verificado dentro del contenedor). `api-simulada` ocupa el mismo puerto que `api`: detenga una antes de levantar la otra.

- **`API_HOST=api-simulada` es necesario para el frontend**: `vite preview` lee `VITE_API_TARGET` (por omisión `http://api:8018`) al arrancar y su proxy `/api` reenvía a ese destino. Sin la variable, el frontend apunta a `api` y, con `api` detenida, responde 500.
- Las rutas se llaman con `Authorization: Bearer <token>` (p. ej. la [colección Postman](../postman/README.md), `base_url` `http://127.0.0.1:8018/api/v1`). La interfaz web **no** puede iniciar sesión con estos tokens: el SDK de Firebase del navegador no está simulado en esta imagen. La clave RSA se regenera en cada arranque.
- Las variables `VITE_FIREBASE_*` se incrustan al **compilar** el frontend (verificado con valores ficticios, descartados); sin ellas, la interfaz avisa que el acceso no está configurado. No hay claves privadas en las imágenes: las claves de la simulación se generan al arrancar.

**Limpieza de la simulación** (solo recursos de la simulación; no toca `db` ni su volumen):

```bash
docker compose --profile simulado rm -sfv api-simulada frontend db-simulada
```

La base simulada es efímera: al parar `db-simulada` se pierde sola. `docker compose down` también la elimina; solo `down -v` borra además el volumen de la base real.

## Persistencia y reinicio

- Los datos de la **base real** viven en el volumen con nombre `<proyecto>_datos_pg`. `docker compose down` **conserva** los datos; **`docker compose down -v` los borra**.
- Al detener y volver a levantar, la migración no se repite sola (ya está aplicada) y los datos siguen ahí.
- Respaldo/restauración: no hay procedimiento operativo; el ensayo está en [ENSAYO-T13](ENSAYO-T13.md).

## Pruebas separadas

`docker compose --profile pruebas up -d --wait db-pruebas` crea otra base (`pruebas`, en `tmpfs`, sin persistencia) en `127.0.0.1:55433`. Úsela para pytest: `TEST_DATABASE_URL` con usuario `topweb`, su clave, host `127.0.0.1`, puerto `55433` y base `pruebas` (formato `postgresql://USUARIO:CLAVE@HOST:PUERTO/BASE`) y `python -m pytest tests/backend`. **Esas pruebas ejecutan `DROP SCHEMA public CASCADE`**: nunca las apunte a la base de la demostración (`DB_PUERTO`).

## Clave con caracteres especiales

`docker/entrypoint.sh` codifica la clave (`urllib.parse.quote`, sin caracteres seguros) al componer `DATABASE_URL`, y lo hace dentro del contenedor, sin pasarla por argumentos ni imprimirla. Pruebas: `tests/backend/test_docker_aislamiento_t19.py` verifica, con claves como `@`, `:`, `/`, `#`, `%`, `%41`, espacios, `?x=1&y=2`, `ñandú` y una mezcla con comillas, `$` y `\`, que la URL resultante devuelve la clave original sin imprimirla; y con Docker, que `migrar` y `cargar` se conectan a PostgreSQL con esa clave. Si define la clave en `.env`, escriba los caracteres `$` duplicados (`$$`) y evite saltos de línea: es una regla de compose, no del entrypoint.

## Evidencia (T18) y límites

Ejecutado con el proyecto `topweb-t18-prueba`, puertos 18018/15188/15432/15433 y contraseña aleatoria efímera: las tres imágenes compilaron (API 330 MB, frontend 556 MB). `migrar`: `0001 → 0002`. API real sin `FIREBASE_PROJECT_ID`: `/health` 200, `/ready` 503, sin cabecera 401 `AUTH_REQUIRED`, con Bearer 503 `AUTH_UNAVAILABLE`; con un `FIREBASE_PROJECT_ID` cualquiera `/ready` 200 (solo configuración) y un Bearer malformado 401 `AUTH_INVALID`. `cargar` dos veces: 20/3/2/60, la segunda sin cambios. Recorrido con `api-simulada` (tokens simulados): sin token 401; consulta: catálogo 200 (20), detalle 200, comparación 200, ficha PDF (`%PDF-`); consulta en `/admin` 403; administrador crea una fuente ficticia 201; el frontend responde 200 y su proxy `/api/v1/health` 200. Tras `down` sin `-v` y nuevo `up`: 20/3/3/60 y la fuente ficticia persiste. `db-pruebas`: `test_persistencia_integridad.py` y `test_migracion.py` 37 pasadas, y la demostración quedó intacta (60 observaciones).

**Revisión T19.** `test_alternar_api_real_y_simulada_no_mezcla_identidades_ni_datos` (con `TOPWEB_PRUEBAS_DOCKER=1`, proyecto y puertos propios, clave especial): la base real queda en 0 usuarios / 20 localidades / 2 fuentes / 60 observaciones antes, durante y después de usar la simulada; la simulada tiene 2 usuarios y la fuente creada solo allí; tras eliminarla, su base desaparece; el proxy del frontend con `API_HOST=api-simulada` alcanza la API simulada (200 con 20 localidades). Los recursos del proyecto se eliminaron (0 restos).

**No probado:** HTTPS, proveedor o despliegue, Firebase real (ningún token real; la API con un token con formato real contactaría a Google y no se ejercitó), la interfaz web con sesión (necesita Firebase real o el SDK simulado del arnés de `tests/navegador`), respaldo/restauración sobre estos volúmenes, `docker compose` fuera de Linux/Docker 29 y arquitecturas distintas de x86-64, límites de recursos, y vulnerabilidades de las imágenes base (no se escanearon).
