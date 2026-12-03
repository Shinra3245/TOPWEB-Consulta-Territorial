# Backend TOPWEB — Consulta Territorial (Etapa Base)

Base limpia y reproducible de la API FastAPI para el proyecto TOPWEB de consulta y comparación territorial de localidades de Celaya, Guanajuato.

## 1. Alcance de esta etapa (`base`)

Esta etapa provee la base mínima ejecutable sin acoplamientos al motor analítico, ML o asistente de ATLAS:
- Arranque del servidor FastAPI en puerto `8018`.
- Contrato HTTP base con prefijo `/api/v1`.
- `GET /api/v1/health` y `GET /health`: Estado del servicio (HTTP 200).
- `GET /api/v1/ready` y `GET /ready`: Sonda de preparación: 200 solo si PostgreSQL responde con el esquema migrado (`alembic_version` = cabeza) y `FIREBASE_PROJECT_ID` está definido (solo configuración; no contacta a Firebase); 503 `NOT_CONFIGURED` si falta configuración; 503 `DEPENDENCY_UNAVAILABLE` si la base cae o no está migrada. No expone URLs ni credenciales.
- **Fichas PDF (T10)**: `GET /api/v1/fichas/localidades/{cvegeo}/pdf?periodo=` y `GET /api/v1/fichas/comparacion/pdf?localidad_a=&localidad_b=&periodo=`, mismos permisos (`consulta`/`administrador`), lectura y errores JSON (401/403/404/400/422/503) que `GET /localidades/{cvegeo}` y `GET /comparaciones`. Se generan en el servidor con reportlab a partir de la misma lectura: localidad (CVEGEO, municipio, coordenadas o «sin dato»), periodo de los datos y fecha de emisión por separado, cada indicador con unidad, universo, valor/estado, fuente y nota (0 se muestra como 0; no disponible como «—» más su estado), indicadores sin observación como «Sin observación registrada», y fuentes con edición, enlace y fecha de consulta. Sin porcentajes, diferencias, totales ni ganador. Paginación automática con cabecera repetida y «Página x de y». Textos largos: cada celda más alta que una página se fragmenta en filas consecutivas (la clave se repite con «(cont.)» cuando termina la primera columna) y la cabecera de la tabla se repite en cada página, de modo que no se oculta ni se corta texto ni hay errores; límites validados en la API administrativa y en el contrato: `nota`, `descripcion` y `universo` ≤ 10 000 caracteres, `institucion` ≤ 200, `titulo` ≤ 255, `enlace` ≤ 2000, `edicion` ≤ 100 (más de eso → 422). Tipografía Bitstream Vera (incluida en reportlab, incrustada): cubre Latin-1 y puntuación habitual (acentos, ñ, ü, ¿¡, comillas, €…); los textos se normalizan a NFC y cualquier carácter que la fuente no dibuja (CJK, emoji, controles) se imprime como `[U+XXXX]`, nunca se sustituye ni se descarta. Otras limitaciones: el PDF se arma en memoria; una fila fragmentada de varias páginas es legible pero poco elegante (el máximo permitido produce unas 20 páginas); la fila de continuación no repite el nombre del indicador salvo «(cont.)» cuando su primera columna ya terminó; sin PDF/UA. `Content-Disposition` se expone por CORS.
- **Administración (T09)**, bajo `/api/v1/admin/*`, solo rol `administrador` (401/403 se evalúan antes que 404/409/422; el rol sale de la tabla `usuarios` por UID, no de claims): `POST/PATCH/DELETE` de localidades, indicadores, fuentes y observaciones, y `POST /admin/importaciones/observaciones` (multipart CSV `archivo`, UTF-8, ocho columnas). Cuerpos estrictos (campos desconocidos y `clave_oficial`/`clave`/`codigo` en PATCH → 422); duplicados, claves naturales repetidas y borrado de entidades referenciadas → 409; la importación valida el archivo completo (errores por línea, encabezado = línea 1, máx. 100 reportados) y escribe todo o nada en una transacción; una colisión concurrente detectada por la base → 409 sin filas parciales. Límites: 2 MiB (413), 20 000 filas, sin upsert. **El CSV no trae `nota` y la base la exige para estados distintos de `DISPONIBLE`, por lo que esas filas se rechazan (`NOTA_REQUERIDA`)**; se registran con `POST /admin/observaciones`. No hay auditoría de cambios, ni alta de usuarios/roles por API.
- `GET /api/v1/localidades[?q=]`, `GET /api/v1/localidades/{cvegeo}?periodo=`, `GET /api/v1/comparaciones?localidad_a=&localidad_b=&periodo=` y `GET /api/v1/fuentes`: solo lectura, **requieren** `Authorization: Bearer <ID token Firebase>` y un usuario con rol `consulta` o `administrador` en la tabla `usuarios` (401 sin/ con token inválido, 403 UID sin registro, 503 identidad o BD no disponible). Devuelven solo lo cargado en PostgreSQL: con la base vacía el catálogo es `200` con lista vacía. El detalle incluye solo las filas existentes (con unidad, universo, fuente, periodo y estado; cero ≠ faltante); la comparación pone A y B lado a lado sin porcentajes ni ganador. Errores: `404 NOT_FOUND`/`PERIODO_NOT_FOUND`, `400 INVALID_COMPARISON`, `422 VALIDATION_ERROR`.
- Esquemas Pydantic completos para `Localidad`, `Observacion` (con estados y reglas de valor entero no negativo vs null, conservación de ceros a la izquierda y paridad de coordenadas) y `Fuente`.
- CORS habilitado para el entorno de desarrollo Vite (`http://localhost:5188` y `http://127.0.0.1:5188`).

## 2. Estructura modular

```text
backend/
├── .env.example              # Plantilla de variables sin credenciales reales
├── README.md                 # Este documento
├── requirements.txt          # Dependencias runtime fijadas (FastAPI, Uvicorn, Pydantic)
├── requirements-dev.txt      # Dependencias de desarrollo y pruebas (Pytest, HTTPX)
└── app/
    ├── __init__.py
    ├── main.py               # create_app(), configuración CORS y registro de rutas
    ├── api/
    │   ├── __init__.py
    │   └── v1/               # Rutas de la API v1 (health, ready, localidades, fuentes)
    ├── core/                 # Configuración, excepciones, logging y auth fail-closed
    ├── models/               # Modelos de dominio ORM (PostgreSQL / SQLAlchemy) - Fase B3
    ├── repositories/         # Capa de acceso a datos y persistencia - Fase B3/B4
    ├── schemas/              # Contratos Pydantic de entrada y salida
    └── services/             # Reglas de negocio (consulta, comparación, CSV, PDF) - Fases B4-B7
```

## 3. Hoja de ruta de módulos (Fases B3–B7)

Para evitar archivos vacíos o marcadores `.gitkeep` masivos, la responsabilidad de cada paquete se documenta aquí:

- **`app/models/` (implementado, T05)**:
  Entidades SQLAlchemy `Localidad`, `Indicador`, `Fuente`, `Observacion` y `Usuario` con CHECK/UNIQUE/FK en la base (CVEGEO de nueve dígitos, coordenadas en par, estado/valor, unicidad localidad+indicador+periodo, FK `RESTRICT`, rol `consulta`/`administrador`, sin contraseñas). La migración `migrations/versions/0001_esquema_inicial.py` es la definición del esquema PostgreSQL. No hay datos cargados ni semillas.
- **`app/repositories/` (Fase B3/B4)**:
  Encapsulará las consultas SQL y transacciones (`LocalidadRepository`, `ObservacionRepository`, `FuenteRepository`, `UsuarioRepository`) asegurando atomicidad y aislamiento.
- **`app/services/` (Fases B4, B6, B7)**:
  - `localidad_service`: Búsqueda, detalle y validación de coordenadas.
  - `comparacion_service`: Comparación de localidades A y B para un periodo específico, controlando faltantes sin calificaciones ficticias.
  - `csv_import_service`: Importación atómica con validación exhaustiva fila por fila.
  - `pdf_service`: Generación de fichas individuales y comparativas en PDF desde el servidor.
- **`app/core/auth.py` (implementado, T05)**:
  Verifica ID tokens de Firebase (firma RS256 con los certificados públicos de Google, `aud`, `iss`, `exp`, `iat`, `sub`) y resuelve el rol por UID en `usuarios`; ignora claims de rol del token. 401 `AUTH_REQUIRED`/`AUTH_INVALID`, 403 `FORBIDDEN`, 503 `AUTH_UNAVAILABLE` (sin `FIREBASE_PROJECT_ID` o certificados inalcanzables) y 503 `DEPENDENCY_UNAVAILABLE` (BD). Expone `get_current_user` y `require_role(...)`, **aún sin conectar a ninguna ruta**: `/localidades`, `/fuentes` y `/ready` siguen siendo scaffolds 503 `NOT_CONFIGURED` y no evalúan `Authorization`. Contra el Firebase real **no** se ha probado nada.

### Carga del dataset T02 (PostgreSQL local)
```bash
cd backend
python -m app.services.carga_dataset --solo-validar   # valida los CSV de docs/semana-1 sin base de datos
export DATABASE_URL=postgresql://usuario:clave@localhost:5432/base  # BD LOCAL ya migrada
python -m app.services.carga_dataset                  # 20 localidades, 3 indicadores, 2 fuentes, 60 observaciones
```
Valida todo antes de escribir, en una transacción; es idempotente (repetirla no cambia nada); si una fila existente difiere aborta salvo `--sobrescribir`; rechaza hosts no locales salvo `--permitir-host-remoto`; exige esquema migrado; no imprime la URL. Solo admite `DISPONIBLE` (el CSV de ocho columnas no trae el fundamento `nota` de los demás estados). Descripción y universo de cada indicador son el texto literal del diccionario oficial del ZIP ITER (filas 1, 227 y 242; localizador y verificación en `docs/semana-1/04-fuentes-calidad.md` §8, comprobables con `scripts/datos/verificar_diccionario_iter.py`); VIVPAR_HAB y VPH_C_ELEC tienen universos distintos. Si la base ya tenía el texto provisional anterior, repetir la carga con `--sobrescribir`. Las coordenadas de ITER (7 decimales) se guardan sin redondear (migración `0002`) pero no hay columna que cite su fuente por localidad (`INEGI_ITER_2020_GUANAJUATO` figura en `/fuentes`). `fecha_consulta` (2026-11-23) es la de la descarga y contraste del ZIP registrada en §7; no se le atribuye otra.

### Migraciones (PostgreSQL)
```bash
cd backend
export DATABASE_URL=postgresql://usuario:clave@host:5432/base   # PostgreSQL propio del equipo; el proveedor no está decidido
alembic upgrade head      # alembic downgrade base revierte
```
`DATABASE_URL` admite `postgresql://` (se usa psycopg 3). No se versionan URLs ni credenciales.

## 4. Comandos de ejecución

### Creación del entorno e instalación
```bash
python3 -m venv /tmp/topweb-venv
source /tmp/topweb-venv/bin/activate
pip install -r backend/requirements.txt
pip install -r backend/requirements-dev.txt
```

### Ejecución del servidor de desarrollo
```bash
uvicorn app.main:app --host 127.0.0.1 --port 8018 --reload --app-dir backend
```

### Pruebas unitarias
```bash
PYTHONDONTWRITEBYTECODE=1 pytest -p no:cacheprovider tests/backend
```
