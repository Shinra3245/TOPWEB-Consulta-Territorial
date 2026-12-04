# Colección Postman · Consulta Territorial API v1

Se generan con `python -I scripts/generar_postman.py`. La cobertura se contrasta con las rutas **reales de Laravel** ([`api.php`](../../laravel/routes/api.php) y las sondas de [`web.php`](../../laravel/routes/web.php)): el generador falla si una ruta Laravel queda sin petición o si una petición no corresponde a una ruta Laravel con su método. Entre las dos colecciones cubren las **21 rutas `/api/v1`** (incluido `GET /perfil`) y `GET /salud`, `GET /salud/bd`. El [`openapi-v1.yaml`](../contratos/openapi-v1.yaml) heredado se sigue contrastando para las operaciones que Laravel conserva (todas salvo `/health` y `/ready`, que Laravel no expone). No edite los JSON a mano: modifique el generador y regenere (`--comprobar` lo verifica, y también `tests/backend/test_postman_t15.py`).

| Archivo | Contenido | Riesgo |
|---|---|---|
| [`consulta-territorial.postman_collection.json`](consulta-territorial.postman_collection.json) + [`…-local.postman_environment.json`](consulta-territorial-local.postman_environment.json) | **Solo lectura**: 19 peticiones `GET` (salud, perfil por rol, consulta, fichas PDF y errores esperados). Una prueba garantiza que no contiene ningún método distinto de `GET` ni cuerpos | Ninguno: no modifica datos |
| [`consulta-territorial-ESCRITURAS-DESTRUCTIVAS.postman_collection.json`](consulta-territorial-ESCRITURAS-DESTRUCTIVAS.postman_collection.json) + [`…ESCRITURAS-DESTRUCTIVAS.postman_environment.json`](consulta-territorial-ESCRITURAS-DESTRUCTIVAS.postman_environment.json) | **Destructiva**: 22 peticiones `POST`/`PATCH`/`DELETE` con datos ficticios (flujo de administración, importación CSV y rechazos). **`base_url` viene vacía** y debe fijarla usted; además exige `permitir_escrituras=true` | Escribe y borra datos: úsela solo contra una base **desechable** |
| [`ejemplos/`](ejemplos/importacion-ficticia-valida.csv) | CSV ficticios para la importación | — |

Las escrituras están protegidas por **tres** capas independientes: (1) viven en otra colección, (2) `base_url` vacía, de modo que sin configuración no puede llegar a ningún servidor, y (3) un script previo que llama a `pm.execution.skipRequest()` salvo que `permitir_escrituras` sea `"true"`. La capa 3 **puede fallar abierta** en clientes antiguos que no implementan `skipRequest`; por eso no se confía solo en ella.

## Estado de la validación

### Vigente: Laravel `main` `d0a6631` (Newman real)

| Comprobado | No comprobado |
|---|---|
| Estructura, cobertura de rutas Laravel y del OpenAPI heredado, perfil (rol de servidor, solo `uid/nombre/correo/rol`, `Cache-Control: no-store`, 401 `AUTH_REQUIRED`), ausencia de secretos, compuerta de escrituras y generador sincronizado (`tests/backend/test_postman_t15.py`: 12/12 con la ejecución real) | **Interfaz gráfica de Postman** (no se abrió ni importó) |
| **Newman 6.2.3** (instalado aislado fuera del repositorio con `--ignore-scripts`) contra el **servidor HTTP de Laravel** (`php -S` con `public/` y el router de prueba, PHP 8.4 de la etapa `pruebas` de `laravel/Dockerfile`), PostgreSQL 17 desechable (contenedor nuevo, clave aleatoria efímera), migraciones Laravel y `datos:cargar-t02`. Lectura: **19 peticiones, 47 aserciones, 0 fallos**. Destructiva sin permiso: **0 peticiones enviadas** (22 omitidas por `skipRequest`). Destructiva con `permitir_escrituras=true`: **22 peticiones, 38 aserciones, 0 fallos**; conteos 20/3/2/60 al inicio y al final | **Firebase real**: los tokens son simulados (par RSA efímero, proyecto `proyecto-simulado-postman`); el router de prueba sustituye **solo** el proveedor de certificados públicos de Google; el verificador (`RS256`, `aud`, `iss`, `exp`…), los middleware `firebase`/`rol` y la base son los reales |
| Sustitución acotada: `tests/postman/laravel/router.php` exige `TOPWEB_POSTMAN_SIMULADO=1` y un certificado efímero, y solo corre bajo `php -S`; no se modificó código de `laravel/app` | **Entorno hospedado** (Render/Cloudflare/Supabase): la colección no se ejecutó contra él; las sondas `/salud/bd` pueden estar restringidas en producción |
| Limpieza: `tokens.json`, `cert.pem`, entornos e informes JSON de Newman (contienen `Authorization`) se borran al salir; los contenedores se eliminan | Formas JSON completas de cada respuesta (las aserciones comprueban estado, JSON/PDF, perfil y códigos 401); versiones de Newman distintas de 6.2.3 |

### Histórico: backend FastAPI previo

Newman 6.2.3 contra la API FastAPI con tokens simulados (16/31/0 lectura; destructiva 0 enviadas sin permiso y 22/38/0 con permiso). Ese ejecutor (`tests/postman/ejecutar.sh`, `ejecutar_coleccion.py`) queda como **heredado**: la colección actual pide `/salud` y `/api/v1/perfil`, que FastAPI no expone.

## Variables

| Variable | Colección | Valor inicial | Uso |
|---|---|---|---|
| `base_url` | lectura | `http://127.0.0.1:8018/api/v1` | API local |
| `url_app` | solo lectura | `http://127.0.0.1:8018` | Raíz de Laravel para las sondas `/salud` y `/salud/bd` (fuera de `/api/v1`) |
| `base_url` | **destructiva** | **vacía** | Fíjela solo a una API local con base desechable |
| `token_consulta`, `token_administrador` | ambas | **vacías** (secretas) | Péguelos usted: ID tokens de **su** proyecto Firebase de desarrollo o tokens simulados de un ensayo local. No los guarde en Git ni exporte entornos con valores |
| `permitir_escrituras` | solo destructiva | `false` | Compuerta (capa 3) |
| `cvegeo_a`, `cvegeo_b`, `periodo` | ambas | `110070001`, `110070143`, `2020` | Dataset T02 |

Cada petición usa `Authorization: Bearer {{token_…}}` (Bearer explícito; sin cookies) salvo las públicas o de error sin token. Orden de errores de autenticación: sin cabecera → 401 `AUTH_REQUIRED` aunque falte `FIREBASE_PROJECT_ID`; con un Bearer y sin `FIREBASE_PROJECT_ID` → 503 `AUTH_UNAVAILABLE`.

## Carpetas de la colección destructiva

- **03 Administración**: crea fuente, indicador, localidad y observación ficticios (`FUENTE_FICTICIA`, `IND_FICTICIO`, localidad `110079003`), prueba el 409 por duplicado y por borrado con observaciones, y cambia cada recurso.
- **04 Importación CSV**: CSV inválido (422, sin escritura), válido (201), reimportación (422 por `DUPLICADO_EN_BD`) y limpieza: **borra lo que creó**. Ejecute cada carpeta completa y en orden.
- **05b Rechazos con POST**: 403 (rol consulta), 422 (cuerpo inválido) y 415 (tipo de archivo): no escriben, pero son `POST` y por eso están aquí, no en la colección de lectura.

## Uso en Postman o Newman

1. Importe la colección de lectura y su entorno; pegue sus tokens.
2. Para las escrituras importe la colección y el entorno destructivos, fije `base_url` y ponga `permitir_escrituras=true` **solo** con una base desechable.
3. Los adjuntos CSV usan rutas relativas (`ejemplos/…`): en Postman fije la carpeta de trabajo en `docs/postman`; con Newman use `--working-dir docs/postman`. Newman: `newman run <colección> -e <entorno> --working-dir docs/postman` con un entorno propio que contenga sus tokens (no los pase en la línea de comandos en equipos compartidos).

## Reproducir la validación local (Laravel)

```bash
mkdir -p /tmp/newman && (cd /tmp/newman && npm install --ignore-scripts newman@6.2.3)          # Newman aislado, fuera del repositorio
(cd laravel && composer install --no-scripts)                                                  # dependencias Laravel
docker build --target pruebas -t topweb-postman-laravel laravel/                               # solo si el PHP local no tiene pdo_pgsql
NEWMAN=/tmp/newman/node_modules/.bin/newman PHP_IMAGEN=topweb-postman-laravel tests/postman/ejecutar_laravel.sh [directorio_base]
TOPWEB_PRUEBAS_DOCKER=1 NEWMAN=... PHP_IMAGEN=... python -m pytest --noconftest tests/backend/test_postman_t15.py   # incluye la ejecución real
```

El script crea un PostgreSQL 17 nuevo (clave aleatoria efímera, solo `127.0.0.1`), aplica las migraciones Laravel, carga T02, registra dos usuarios ficticios (`consulta`, `administrador`), genera un par RSA y tokens simulados de 1 h, arranca Laravel con `php -S` y ejecuta las tres pasadas de Newman (lectura, destructiva sin permiso, destructiva con permiso). Compara los conteos inicial y final y falla si difieren. `preparar.php` rechaza un `DB_HOST` no local, un proyecto que no empiece por `proyecto-simulado-` o una tabla `usuarios` no vacía; `entorno_newman.py` rechaza URL no locales.

**Destino blindado antes de migrar:** el script elimina `DATABASE_URL`, `APP_CONFIG_CACHE`, `PG*` y todo `DB_*` heredado, fija `DB_URL` vacía (un `laravel/.env` no puede rellenarla) y se niega a correr si existe `laravel/bootstrap/cache/config.php`. Después `tests/postman/laravel/verificar_destino.php` comprueba la configuración **efectiva** de Laravel sin conectar (sin caché, `pgsql`, `DB_URL` vacía, host/puerto/base idénticos al contenedor creado) y, solo entonces, conecta y exige una marca aleatoria puesta con `docker exec` en la base del contenedor. Cualquier discrepancia aborta con código 3 antes de `migrate`/`datos:cargar-t02`, mostrando solo el motivo; los registros de fallo se redactan (clave de BD y `APP_KEY`). Pruebas negativas sin conexión en `test_postman_t15.py` (DB_URL remota, host/puerto/base distintos, conexión no pgsql, caché de configuración ajena).

## Compatibilidad frente a Laravel vigente (`d0a6631`)

- **Rutas Laravel bajo `/api/v1`: 21** (8 de lectura protegidas, incluido `/perfil`, + 13 administrativas) y sondas `GET /salud`, `GET /salud/bd`: **todas cubiertas** (lo comprueban el generador y `test_cubre_todas_las_rutas_laravel_con_metodos_reales`).
- `/api/v1/health` y `/api/v1/ready` (FastAPI) ya no se piden.
- PHPUnit de Laravel sigue siendo la validación principal de la API; Newman la complementa por HTTP real.

## Contrato `Fuente`: entrada vs respuesta

Revisado contra el YAML y `app.openapi()`. La respuesta `Fuente` (`FuenteRead`) declara `fecha_consulta` como `string | null` y eso es correcto para una respuesta. El alta `POST /admin/fuentes` usa `FuenteEntrada` (`app.openapi()`), que la exige **obligatoria y no nula** (la columna es `NOT NULL`; con `null` o sin ella: 422) y deja `enlace` y `edicion` opcionales. El YAML reutilizaba `Fuente` como cuerpo de entrada, lo que era una discrepancia real (fecha nullable y `enlace`/`edicion` obligatorios): se añadió `FuenteEntrada` al YAML y se corrigió `ObservacionEntrada` (`valor` es opcional en el backend). `tests/backend/test_contrato_entradas_t16.py` compara propiedades y obligatorios de todos los cuerpos JSON del YAML con `app.openapi()`.

## Registro y correo verificado (rama `feat/registro-correo-verificado`)

- Laravel exige ahora `email_verified: true` en todo token: los tokens simulados que se peguen en `token_consulta`/`token_administrador` deben incluir ese claim (los ID tokens reales solo lo traen si la cuenta verificó su correo); sin él toda petición protegida responde `403 EMAIL_NOT_VERIFIED`.
- `POST /api/v1/registro` (alta idempotente con rol fijo `consulta`, apagada por omisión) **todavía no está en la colección**: el generador de esta rama se basa en el OpenAPI heredado de FastAPI. Se añadirá a la colección destructiva cuando se integre la validación Newman contra Laravel (PR #65), cuyo generador lee `laravel/routes`.
