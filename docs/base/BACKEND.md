# Backend Base · Consulta Territorial (Celaya)

Base derivada **selectivamente** de la arquitectura y patrones de FastAPI de ATLAS (origen de solo lectura, commit `9047da8`, `backend/`). No se copió historial. El profesor autorizó la reutilización académica; no se reclama licencia ni autoría exclusiva sobre el código base del origen. El código adaptado y propio se documenta y se marca con su respectiva procedencia.

Esta etapa corresponde a la **fase base (B1)**: un backend mínimo ejecutable que arranca de forma limpia y reproducible en `http://127.0.0.1:8018`, respeta el contrato compartido con el frontend, provee esquemas Pydantic con reglas estrictas de dominio y opera en modo fail-closed sin dependencias del motor analítico de ATLAS ni credenciales en el repositorio.

---

## 1. Contrato HTTP implementado

Prefijo base de la API: `/api/v1`. Proxificación desde frontend Vite (`127.0.0.1:5188` → `127.0.0.1:8018/api`).

| Endpoint | Método | Estado HTTP | Cuerpo / Respuesta | Propósito y comportamiento |
|---|---|---|---|---|
| `/api/v1/health` y `/health` | `GET` | `200 OK` | `{"status": "ok", "service": "consulta-territorial", "stage": "base"}` | Salud del proceso. Público, sin autenticación. |
| `/api/v1/ready` y `/ready` | `GET` | `503 Service Unavailable` | `{"error": "NOT_CONFIGURED", "message": "Persistencia de base de datos y autenticación no configuradas en la etapa base."}` | Sonda de preparación. Informa honestamente que la BD y Auth no están configuradas; **no afirma falsamente que hayan sido verificadas**. |
| `/api/v1/localidades` | `GET` | `503 Service Unavailable` | `{"error": "NOT_CONFIGURED", "message": "El catálogo de localidades no está configurado en esta fase base. Requiere base de datos."}` | Catálogo territorial. Fail-closed: **NUNCA expone un catálogo ficticio público**. |
| `/api/v1/fuentes` | `GET` | `503 Service Unavailable` | `{"error": "NOT_CONFIGURED", "message": "El catálogo de fuentes no está configurado en esta fase base. Requiere base de datos."}` | Catálogo documental oficial. Fail-closed: no simula datos. |
| `/api/v1/{ruta_desconocida}` | `GET` | `404 Not Found` | `{"error": "NOT_FOUND", "message": "Ruta o recurso no encontrado."}` | **Evita capturar GETs desconocidos como 200**. Manejo estricto de rutas. |

---

## 2. Procedencia y Reutilización desde ATLAS (`commit 9047da8`)

| Archivo en TOPWEB | Archivo origen en ATLAS (`backend/…`) | Adaptaciones y cambios realizados |
|---|---|---|
| `backend/app/main.py` | `backend/app/main.py` | Se retiraron todos los routers del motor (`analysis`, `assistant`, `comparison`, `layers`, `locations`, `meta`, `metadata`), configurando en su lugar los routers de `api/v1` (`health`, `ready`, `localidades`, `fuentes`). Se ajustó CORS para Vite (`127.0.0.1:5188`). |
| `backend/app/core/config.py` | `backend/app/core/config.py` | Se eliminaron variables de cobertura estatal y estados ML (`DEFAULT_ML_STATUS`). Se definieron `DEFAULT_PORT = 8018`, `DEFAULT_HOST = "127.0.0.1"`, servicio `"consulta-territorial"`, etapa `"base"` y orígenes CORS para desarrollo. |
| `backend/app/core/errors.py` | `backend/app/core/errors.py` | Se eliminaron `EngineUnavailableError` y `EngineContractError`. Se mantuvo `APIError`, `error_body`, y el manejo de `RequestValidationError` y `StarletteHTTPException` estructurado en JSON. |
| `backend/app/core/logging.py` | `backend/app/core/logging.py` | Se adaptó el logger raíz a `topweb.api` con salida a `sys.stderr` y guardas para no escribir logs no versionados durante ejecuciones de prueba. |
| `backend/app/core/auth.py` | `backend/app/core/auth.py` | Adaptado en la base a modo fail-closed; desde T05 verifica ID tokens Firebase y resuelve el rol en PostgreSQL (ver nota T05 más abajo). Sigue rechazando todo si falta configuración (503) y no acepta tokens simulados fuera de las pruebas. |
| `backend/requirements.txt` | `backend/requirements.txt` | Versiones runtime fijadas desde ATLAS: `fastapi==0.142.1`, `uvicorn==0.54.0`, `pydantic==2.13.5`. Se retiraron paquetes no requeridos en la etapa base. |
| `backend/requirements-dev.txt` | `backend/requirements-dev.txt` | Versiones de prueba compatibles: `-r requirements.txt`, `httpx==0.28.1`, `pytest==9.1.1`. |
| `backend/.env.example` | `backend/.env.example` | Solo placeholders vacíos documentados para puerto 8018, host, CORS, PostgreSQL y Firebase; **sin credenciales reales, tokens ni claves**. |

### Componentes de ATLAS no trasladados
- **Motor analítico y territorial**: `engine/`, `backend/app/geospatial/`, buffers, rásteres, análisis predial.
- **Asistente e IA**: Anthropic Claude SDK, prompts de asistente, límites por hora.
- **Machine Learning**: Modelos de regresión/clasificación, dependencias de inferencia.
- **Datos y bundles**: Bundle territorial de 755 localidades, archivos SQLite o CSV de Irapuato.
- **Credenciales y usuarios**: No se copiaron variables `.env`, cuentas ni reglas de Firestore.

---

## 3. Estructura modular y responsabilidades

```text
backend/
├── .env.example              # Plantilla de variables sin credenciales reales
├── README.md                 # Descripción de módulos y hoja de ruta
├── requirements.txt          # Dependencias runtime fijadas (FastAPI, Uvicorn, Pydantic)
├── requirements-dev.txt      # Dependencias de prueba (Pytest, HTTPX)
└── app/
    ├── __init__.py
    ├── main.py               # create_app(), CORS y montaje de routers
    ├── api/
    │   ├── __init__.py
    │   └── v1/
    │       ├── __init__.py
    │       ├── health.py     # GET /api/v1/health (200 OK)
    │       ├── ready.py      # GET /api/v1/ready (200 / 503 NOT_CONFIGURED / 503 DEPENDENCY_UNAVAILABLE)
    │       ├── localidades.py# GET /api/v1/localidades (503 NOT_CONFIGURED)
    │       └── fuentes.py    # GET /api/v1/fuentes (503 NOT_CONFIGURED)
    ├── core/
    │   ├── __init__.py
    │   ├── auth.py           # Verificación de ID token Firebase y rol por UID (fail-closed; sin conectar a rutas)
    │   ├── config.py         # Configuración y orígenes CORS
    │   ├── errors.py         # Manejo centralizado de excepciones en JSON
    │   └── logging.py        # Registro estructurado a stderr
    ├── models/
    │   └── __init__.py       # Documentación de modelos SQLAlchemy para Fase B3
    ├── repositories/
    │   └── __init__.py       # Documentación de acceso a datos para Fase B3/B4
    ├── schemas/
    │   ├── __init__.py
    │   ├── common.py         # HealthResponse, ErrorResponse, NotConfiguredResponse
    │   ├── localidad.py      # LocalidadBase, LocalidadRead con regla de paridad lat/lon
    │   ├── observacion.py    # ObservacionRead, EstadoObservacion, regla valor/estado
    │   └── fuente.py         # FuenteBase, FuenteRead
    └── services/
        └── __init__.py       # Documentación de lógica de negocio para Fases B4-B7
```

> [!NOTE]
> Se evitó deliberadamente crear archivos `.gitkeep` masivos o migraciones vacías por mera apariencia. La persistencia relacional (modelos y migración `0001`) llegó con T05.

---

## 4. Esquemas Pydantic y reglas de validación del dominio

Los esquemas en `backend/app/schemas/` implementan el contrato compartido con el frontend y las reglas del planteamiento técnico:

### 4.1 Entidad `Localidad` (`app.schemas.localidad`)
Contrato: `{id: number, clave_oficial: string, nombre: string, municipio: string, latitud: number|null, longitud: number|null}`.
- `id`: Entero positivo interno (`gt=0`), distinguiéndolo claramente de la clave oficial.
- `clave_oficial`: Cadena de exactamente nueve dígitos (ej. `"110070001"`), **preservando ceros a la izquierda** sin truncar ni convertir a número.
- `latitud` y `longitud`: **Regla de paridad de coordenadas** (`validate_coordinate_pair`):
  - Ambas deben estar presentes (`-90 <= latitud <= 90` y `-180 <= longitud <= 180`), o ambas deben ser `None`.
  - Definir solo una eleva `ValidationError`. Sin coordenadas la localidad sigue siendo válida en catálogo pero no se dibuja en mapa.

### 4.2 Entidad `Observacion` (`app.schemas.observacion`)
Contrato: `{indicador: string, unidad: string, periodo: number, valor: number|null, estado: string, fuente: string}`.
- Indicadores contemplados: `POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`.
- Estados: `DISPONIBLE`, `SIN_DATO`, `RESERVADO`, `NO_APLICA`.
- **Regla de valor y estado** (`validate_valor_and_estado`):
  - `DISPONIBLE`: Exige un valor entero no negativo (`valor >= 0`). **El valor 0 es un dato válido, no un faltante**.
  - `SIN_DATO`, `RESERVADO`, `NO_APLICA`: Exigen estrictamente `valor = None`. Si se recibe un número entero (incluso 0), eleva `ValidationError`.

---

## 5. Arranque y Comandos

### 5.1 Preparación de entorno virtual aislado
Para evitar contaminar el sistema o escribir en el repositorio, se recomienda crear el entorno en `/tmp`:

```bash
# Creación del entorno con Python 3.12 o 3.11
python3 -m venv /tmp/topweb-venv
source /tmp/topweb-venv/bin/activate

# Instalación de dependencias fijadas
pip install -r backend/requirements.txt
pip install -r backend/requirements-dev.txt
```

### 5.2 Ejecución del servidor FastAPI
El backend corre en el puerto `8018`:

```bash
uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8018 --reload
```

Verificación inmediata:
```bash
curl -i http://127.0.0.1:8018/api/v1/health
# HTTP/1.1 200 OK
# {"status":"ok","service":"consulta-territorial","stage":"base"}

curl -i http://127.0.0.1:8018/api/v1/ready
# HTTP/1.1 503 Service Unavailable
# {"error":"NOT_CONFIGURED","message":"Persistencia de base de datos y autenticación no configuradas en la etapa base."}
```

### 5.3 Ejecución de pruebas unitarias
Las pruebas no escriben archivos de caché o bytecode dentro del repositorio:

```bash
PYTHONDONTWRITEBYTECODE=1 pytest -p no:cacheprovider tests/backend
```

---

## 6. Evidencia de pruebas ejecutadas (2026-11-18)

Se ejecutó la suite completa de 32 pruebas automatizadas en `tests/backend`:

```text
============================= test session starts ==============================
platform linux -- Python 3.12.14, pytest-9.1.1, pluggy-1.7.0
rootdir: /home/omarbolanos/Documentos/SEMESTRE 9/TOPWEB/Parcial3/ProyectoFinal
collected 32 items

tests/backend/test_auth_failclosed.py .....                              [ 15%]
tests/backend/test_config_and_cors.py ...                                [ 25%]
tests/backend/test_errors_and_routing.py ...                             [ 34%]
tests/backend/test_health.py ..                                          [ 40%]
tests/backend/test_ready.py ..                                           [ 46%]
tests/backend/test_schemas.py ...............                            [ 93%]
tests/backend/test_unconfigured_endpoints.py ..                          [100%]

======================== 32 passed, 1 warning in 0.13s =========================
```

### Desglose de casos verificados:
1. `test_health.py` (2 pruebas):
   - `GET /api/v1/health` responde 200 con JSON exacto `{status: "ok", service: "consulta-territorial", stage: "base"}`.
   - `GET /health` responde 200 con el mismo contrato.
2. `test_ready.py` (2 pruebas):
   - `GET /api/v1/ready` y `/ready` responden 503 con código `NOT_CONFIGURED`.
   - La respuesta no afirma falsamente que la BD o Auth fueron verificadas.
3. `test_unconfigured_endpoints.py` (2 pruebas):
   - `GET /api/v1/localidades` responde 503 `NOT_CONFIGURED` y no expone catálogos simulados.
   - `GET /api/v1/fuentes` responde 503 `NOT_CONFIGURED`.
4. `test_errors_and_routing.py` (3 pruebas):
   - `GET /api/v1/ruta_inexistente` responde 404 `NOT_FOUND` (nunca 200).
   - Rutas no existentes en la raíz responden 404 (nunca 200).
   - Métodos no soportados (`DELETE /api/v1/health`) responden 405 `METHOD_NOT_ALLOWED`.
5. `test_config_and_cors.py` (3 pruebas):
   - Valores por defecto: puerto 8018, host 127.0.0.1, orígenes CORS en desarrollo (`http://localhost:5188`, `http://127.0.0.1:5188`).
   - Sobreescritura mediante `TOPWEB_CORS_ORIGINS`.
   - Preflight `OPTIONS` responde encabezados CORS permitidos.
6. `test_schemas.py` (15 pruebas):
   - Localidad con coordenadas válidas vs coordenadas nulas.
   - Preservación de ceros a la izquierda en `clave_oficial`.
   - Rechazo de coordenadas solitarias (paridad obligatoria).
   - Rechazo de coordenadas fuera de rango e IDs inválidos (<= 0).
   - Observación `DISPONIBLE` con valor positivo y con valor 0 (0 no es faltante).
   - Rechazo de valor nulo o negativo en `DISPONIBLE`.
   - Observación `SIN_DATO`, `RESERVADO` y `NO_APLICA` exigiendo estrictamente valor nulo y rechazando valores enteros.
   - Rechazo de estados no documentados.
   - Validación del esquema de fuentes.
7. `test_auth_failclosed.py` (5 pruebas):
   - Rechazo por falta de encabezado `Authorization` (401 `AUTH_REQUIRED`).
   - Rechazo por esquema no Bearer o token vacío (401 `AUTH_INVALID`).
   - Rechazo fail-closed ante tokens ficticios o intentos de bypass (503 `AUTH_UNAVAILABLE`).

---

## 7. Limitaciones actuales y Gaps pendientes para el Host

En esta etapa base (`base` / B1), el sistema se mantiene deliberadamente desacoplado de infraestructura externa. Los siguientes componentes deben ser resueltos en los bloques posteriores:

> **T07 (vigente, sustituye lo que contradiga abajo):** `/localidades`, `/localidades/{cvegeo}`, `/comparaciones` y `/fuentes` son rutas reales protegidas (token Firebase + rol en BD) que leen PostgreSQL; ya no son scaffolds 503. La carga del dataset T02 es `python -m app.services.carga_dataset` (ver `backend/README.md`). Las filas de la tabla de rutas y las pruebas descritas más abajo corresponden a la etapa base.
>
> **T05 (actualización posterior):** `/ready` ya comprueba PostgreSQL (conexión y revisión Alembic) y la configuración de identidad; la fila de la tabla de rutas y `test_ready.py` de más abajo describen la etapa base. Las rutas `/localidades` y `/fuentes` siguen scaffold 503 sin evaluar `Authorization`, porque no hay datos cargados ni lectura implementada (dependencia: carga del dataset/T07; el contrato ya fue aceptado por el equipo); por eso la autenticación sigue sin conectarse a rutas.
>
> **T05 (implementado):** modelos SQLAlchemy, migración Alembic `0001`, verificación de ID tokens Firebase y rol por UID (`app/core/auth.py`, sin conectar a rutas). `/ready` y los scaffolds se mantienen en 503 `NOT_CONFIGURED`. T05 es parcial (sin rutas protegidas, sin /ready real, sin token Firebase real). Pruebas: tokens y certificados simulados localmente; integridad en SQLite (simulación) y, con `TEST_DATABASE_URL`, en PostgreSQL real con la migración. Pendiente: proyecto Firebase real, PostgreSQL de despliegue, sonda `/ready` real, repositorios y rutas protegidas. Los apartados siguientes son el plan original.

1. **Persistencia PostgreSQL (Fase B3)**:
   - Configuración de la base de datos relacional y cadena de conexión `DATABASE_URL`.
   - Modelado de tablas e inicialización de migraciones Alembic para `usuarios`, `localidades`, `indicadores`, `fuentes` y `observaciones`.
2. **Identidad Firebase Authentication (Fase B3)**:
   - Creación y configuración del proyecto independiente en Firebase Console para TOPWEB.
   - Configuración de `FIREBASE_PROJECT_ID` y verificación de tokens JWT contra certificados públicos de Google (`https://securetoken.google.com/<project>`).
   - Resolución de roles (`consulta` vs `administrador`) consultando la tabla interna de PostgreSQL.
3. **Carga y validación del Dataset (Fases B2 y B3)**:
   - Integración de las 20 localidades del municipio de Celaya (clave `11007`) con coordenadas revisadas.
   - Integración de las 60 observaciones oficiales del ITER 2020 (`POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`) con procedencia trazable.

## Revisión de integración del coordinador

Se reforzó CVEGEO con patrón de nueve dígitos y `valor` con entero estricto para rechazar booleanos, texto y floats. Suite final:38 pruebas aprobadas; ver VERIFICACION.md. Las32 pruebas anteriores describen la entrega inicial de Antigravity. La dependencia de autenticación rechaza acceso, pero todavía no verifica identidad real ni está conectada a rutas de datos: estas responden503 sin exponer datos.
