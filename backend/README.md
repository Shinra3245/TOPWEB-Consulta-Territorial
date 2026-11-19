# Backend TOPWEB — Consulta Territorial (Etapa Base)

Base limpia y reproducible de la API FastAPI para el proyecto TOPWEB de consulta y comparación territorial de localidades de Celaya, Guanajuato.

## 1. Alcance de esta etapa (`base`)

Esta etapa provee la base mínima ejecutable sin acoplamientos al motor analítico, ML o asistente de ATLAS:
- Arranque del servidor FastAPI en puerto `8018`.
- Contrato HTTP base con prefijo `/api/v1`.
- `GET /api/v1/health` y `GET /health`: Estado del servicio (HTTP 200).
- `GET /api/v1/ready` y `GET /ready`: Sonda de preparación (HTTP 503 controlado mientras persistencia y autenticación no estén configuradas).
- `GET /api/v1/localidades` y `GET /api/v1/fuentes`: Endpoints controlados (HTTP 503 `NOT_CONFIGURED`), fail-closed, sin exponer catálogos ficticios en producción.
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

- **`app/models/` (Fase B3)**:
  Contendrá las entidades SQLAlchemy: `Localidad`, `Indicador`, `Fuente`, `Observacion` y `Usuario`. Manejará relaciones relacionales, restricciones de unicidad (`localidad_id` + `indicador_id` + `periodo`) y tipos estrictos. No se incluyen migraciones vacías por apariencia.
- **`app/repositories/` (Fase B3/B4)**:
  Encapsulará las consultas SQL y transacciones (`LocalidadRepository`, `ObservacionRepository`, `FuenteRepository`, `UsuarioRepository`) asegurando atomicidad y aislamiento.
- **`app/services/` (Fases B4, B6, B7)**:
  - `localidad_service`: Búsqueda, detalle y validación de coordenadas.
  - `comparacion_service`: Comparación de localidades A y B para un periodo específico, controlando faltantes sin calificaciones ficticias.
  - `csv_import_service`: Importación atómica con validación exhaustiva fila por fila.
  - `pdf_service`: Generación de fichas individuales y comparativas en PDF desde el servidor.
- **`app/core/auth.py` (Fase B3)**:
  Validará tokens de Firebase Authentication contra certificados públicos y resolverá roles en la tabla de usuarios de PostgreSQL (`consulta` vs `administrador`). En la etapa actual opera en modo **fail-closed** rechazando cualquier token simulado.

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
