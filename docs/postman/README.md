# Colección Postman · Consulta Territorial API v1

Se generan desde el contrato real con `python -I scripts/generar_postman.py` (rutas, métodos y cobertura salen de [`openapi-v1.yaml`](../contratos/openapi-v1.yaml); entre las dos cubren las 22 operaciones). No edite los JSON a mano: modifique el generador y regenere (`--comprobar` lo verifica, y también `tests/backend/test_postman_t15.py`).

| Archivo | Contenido | Riesgo |
|---|---|---|
| [`consulta-territorial.postman_collection.json`](consulta-territorial.postman_collection.json) + [`…-local.postman_environment.json`](consulta-territorial-local.postman_environment.json) | **Solo lectura**: 16 peticiones `GET` (estado, consulta, fichas PDF y errores esperados). Una prueba garantiza que no contiene ningún método distinto de `GET` ni cuerpos | Ninguno: no modifica datos |
| [`consulta-territorial-ESCRITURAS-DESTRUCTIVAS.postman_collection.json`](consulta-territorial-ESCRITURAS-DESTRUCTIVAS.postman_collection.json) + [`…ESCRITURAS-DESTRUCTIVAS.postman_environment.json`](consulta-territorial-ESCRITURAS-DESTRUCTIVAS.postman_environment.json) | **Destructiva**: 22 peticiones `POST`/`PATCH`/`DELETE` con datos ficticios (flujo de administración, importación CSV y rechazos). **`base_url` viene vacía** y debe fijarla usted; además exige `permitir_escrituras=true` | Escribe y borra datos: úsela solo contra una base **desechable** |
| [`ejemplos/`](ejemplos/importacion-ficticia-valida.csv) | CSV ficticios para la importación | — |

Las escrituras están protegidas por **tres** capas independientes: (1) viven en otra colección, (2) `base_url` vacía, de modo que sin configuración no puede llegar a ningún servidor, y (3) un script previo que llama a `pm.execution.skipRequest()` salvo que `permitir_escrituras` sea `"true"`. La capa 3 **puede fallar abierta** en clientes antiguos que no implementan `skipRequest`; por eso no se confía solo en ella.

## Estado de la validación

| Comprobado | No comprobado |
|---|---|
| Estructura, cobertura del OpenAPI, ausencia de secretos, aislamiento de las escrituras y generador sincronizado (`tests/backend/test_postman_t15.py`) | **Interfaz gráfica de Postman** (no se abrió ni importó en ella) |
| **Newman 6.2.3 real** (instalado de forma aislada en un directorio temporal fuera del repositorio, sin scripts de instalación ni claves) contra la API local con tokens Firebase **simulados** y PostgreSQL 17 desechable. Solo lectura: 16 peticiones, 31 aserciones, 0 fallos. Destructiva sin permiso: **0 peticiones enviadas** (22 omitidas por `skipRequest`). Destructiva con `permitir_escrituras=true`: 22 peticiones, 38 aserciones, 0 fallos; la base termina con 20/3/2/60 (localidades/indicadores/fuentes/observaciones), como empezó | Versiones de Newman o de Postman distintas de 6.2.3; el comportamiento de `skipRequest` en clientes antiguos (se documenta que puede fallar abierto) |
| El mismo flujo con un ejecutor mínimo propio (`tests/postman/ejecutar_coleccion.py`) | **Firebase real**: todos los tokens son simulados; nada se probó con el proyecto `consulta-territorial-topweb` ni contra un entorno desplegado |

## Variables

| Variable | Colección | Valor inicial | Uso |
|---|---|---|---|
| `base_url` | lectura | `http://127.0.0.1:8018/api/v1` | API local |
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

## Reproducir la validación local

```bash
PY=.venv/bin/python tests/postman/ejecutar.sh [directorio_base]                   # ejecutor propio
NEWMAN=/ruta/aislada/node_modules/.bin/newman PY=.venv/bin/python tests/postman/ejecutar.sh   # además Newman real
# Newman aislado: mkdir /tmp/newman && cd /tmp/newman && npm install --ignore-scripts newman@6
TOPWEB_PRUEBAS_DOCKER=1 python -m pytest tests/backend/test_postman_t15.py          # incluye la ejecución real
```

El script crea una base nueva, aplica la migración, carga el dataset T02, arranca la API real con Firebase simulado, escribe los tokens y los entornos de Newman (0600) en una subcarpeta nueva y los borra al terminar, también el informe JSON de Newman (contiene las cabeceras `Authorization`). Rechaza bases o URL no locales.

## Compatibilidad frente a Laravel vigente (`1aa5f1a`)

Los JSON de esta carpeta siguen generándose desde `docs/contratos/openapi-v1.yaml` (código previo FastAPI) y mantienen tokens vacíos, separación de lectura/escrituras destructivas y `base_url` vacía en escrituras. Al contrastarlos con `laravel/routes/api.php` y `laravel/routes/web.php`:

- **Rutas Laravel bajo `/api/v1`: 21** (8 de lectura protegidas + 13 administrativas).
- **Cubiertas por la colección (20):** lectura `/localidades`, `/localidades/{cvegeo}`, `/fuentes`, `/indicadores`, `/comparaciones`, `/fichas/localidades/{cvegeo}/pdf`, `/fichas/comparacion/pdf` (más casos negativos `/localidades/abc` y `/localidades/999999999`), y las 13 administrativas en la colección de escrituras destructivas (CRUD de localidades, indicadores, fuentes, observaciones e importación CSV).
- **No cubierta:** `GET /api/v1/perfil` (existe en Laravel, falta en la colección).
- **Difieren (sondas de salud):** la colección consulta `/api/v1/health` y `/api/v1/ready` (FastAPI); en Laravel no existen: las sondas son `GET /salud` y `GET /salud/bd` (`laravel/routes/web.php`, `/salud/bd` restringida en producción).
- **Naturaleza de esta compatibilidad:** contraste estático de rutas entre los JSON y `laravel/routes/*.php`. **No** demuestra que las aserciones de la colección pasen contra Laravel.
- **Estado de ejecución contra Laravel:** en esta máquina se validaron las rutas `/api/v1/*` mediante **PHPUnit de Laravel** (no mediante Postman) con tokens Firebase simulados (`vendor/bin/phpunit`: 137/137 en SQLite, 9 348 aserciones; suite `Postgres` con `postgres:17-alpine` desechable: 79/80, 953 aserciones, cubriendo `ApiConsultaTest`, `ApiAdminTest`, `ApiFichasTest`, `ImportacionCsvTest` y `AutorizacionTest`, con 1 fallo en `CargaDatasetT02Test::test_comando_rechaza_host_remoto_y_carga_con_autorizacion` cuando `DB_HOST` es local; la prueba quedó determinista en la rama de integración y pasa 80/80 con `DB_HOST` local o remoto). **No** se ejecutaron la interfaz gráfica de Postman ni Newman directamente contra el servidor HTTP de Laravel; las ejecuciones Newman registradas arriba corresponden al backend FastAPI previo.

## Contrato `Fuente`: entrada vs respuesta

Revisado contra el YAML y `app.openapi()`. La respuesta `Fuente` (`FuenteRead`) declara `fecha_consulta` como `string | null` y eso es correcto para una respuesta. El alta `POST /admin/fuentes` usa `FuenteEntrada` (`app.openapi()`), que la exige **obligatoria y no nula** (la columna es `NOT NULL`; con `null` o sin ella: 422) y deja `enlace` y `edicion` opcionales. El YAML reutilizaba `Fuente` como cuerpo de entrada, lo que era una discrepancia real (fecha nullable y `enlace`/`edicion` obligatorios): se añadió `FuenteEntrada` al YAML y se corrigió `ObservacionEntrada` (`valor` es opcional en el backend). `tests/backend/test_contrato_entradas_t16.py` compara propiedades y obligatorios de todos los cuerpos JSON del YAML con `app.openapi()`.
