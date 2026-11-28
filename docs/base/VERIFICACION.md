# Verificación de la base integrada

Revisión local del 18 de noviembre de2026. Rama `base/adaptacion-atlas`; cambios todavía sin commit/push. Esta evidencia cubre el scaffold, no la aceptación del producto final.

| Comprobación ejecutada | Resultado |
|---|---|
| `npm ci` en frontend | Instalación reproducible;0 vulnerabilidades reportadas |
| `npm test` |17 pruebas aprobadas |
| `npm run build` |Build correcto, Vite7.3.8 |
| `PYTHONDONTWRITEBYTECODE=1 /tmp/topweb-venv/bin/python -m pytest -p no:cacheprovider tests/backend` |38 pruebas aprobadas;1 aviso de deprecación Starlette/httpx |
| Backend en127.0.0.1:8018 y proxy Vite5188 |Health200; ready/localidades/fuentes503 NOT_CONFIGURED; ruta desconocida404, JSON en ambos puertos |
| Navegador real Orca, API apagada |Error recuperable visible, sin datos inventados |
| Navegador real, API encendida |API Disponible y recursos No configurado, sin error de conexión |
| Pantalla Estado a360×800 y1366×900 |Header legible y navegación corregida;360px sin overflow horizontal (scrollWidth=innerWidth=360) |
| Origen ATLAS |Árbol Git limpio; HEAD9047da8dc27a5753235cb2e717cd45a8fc2182a2 |

El entorno Python temporal fue aislado en `/tmp/topweb-venv`; README explica cómo crear uno propio en `.venv` ignorado por Git. No es dependencia de una ruta del autor para instalar el proyecto.

Cobertura: respuestas del scaffold, errores, coordenadas, CVEGEO, estado/valor, cliente HTTP y utilidades. Los fixtures se restringen a tests. La función provisional de autenticación rechaza todos los tokens; no acredita login real. El503 evita exponer datos mientras se implementa persistencia/identidad.

No verificado aún: datos oficiales integrados, mapa con20 puntos reales, PostgreSQL, permisos reales por rol, comparación, CSV, PDF, E2E completo, carga, despliegue, restauración y respaldo profesional. El alcance técnico está descrito en [DEFINICION.md](../DEFINICION.md); la planificación se distribuye por separado. El aviso de deprecación de TestClient queda registrado para revisar al actualizar herramientas, sin fallos de prueba.

Las capturas de revisión se conservan como evidencia de la base; no contienen datos personales ni credenciales. La base no se ha publicado en GitHub ni desplegado como parte de este trabajo.

Capturas: [móvil](evidencias/estado-movil-api-desconectada.png), [escritorio](evidencias/estado-escritorio-api-desconectada.png), [mapa conectado sin datos](evidencias/mapa-base-sin-datos.png). El mapa conserva la atribución y muestra el catálogo pendiente sin marcadores ficticios.

## T01 — Entorno reproducible desde clon limpio (27/28 de noviembre de 2026)

Alcance: `ae461a0` (`main`, sincronizado con `origin/main` al iniciar) clonado con `git clone --no-hardlinks` a un directorio temporal fuera del repositorio; el árbol del clon quedó limpio (`git status --short` vacío tras instalar, probar y compilar). Host: Fedora, Node `v24.16.0`, npm `11.13.0`, `uv 0.13.8`, Docker `29.9.3`; `psql` no instalado; Python del sistema `3.14.10` (sin 3.11/3.12 instalados). Los entornos Python se aprovisionaron con `uv` en un directorio temporal; no se guardó nada en Git.

| Comando (desde el clon) | Resultado |
|---|---|
| `uv venv --python 3.12 <tmp>/venv312` y `uv pip install --python <tmp>/venv312/bin/python -r backend/requirements-dev.txt` | CPython 3.12.16; instaló fastapi 0.142.1, pydantic 2.13.5, starlette 1.10.0, uvicorn 0.54.0, httpx 0.28.1, pytest 9.1.1 (las fijadas en `requirements*.txt`) |
| `PYTHONDONTWRITEBYTECODE=1 <venv>/bin/python -m pytest -p no:cacheprovider tests/backend` | **38 passed, 1 warning** en Python 3.12.16, 3.11.18 y 3.14.10 (venv del sistema); el aviso es la deprecación de `httpx` en `starlette.testclient` |
| `cd frontend && npm ci` | correcto, 0 vulnerabilidades |
| `npm test` | 17 pruebas, 17 aprobadas |
| `npm run build` | correcto, Vite compila (`index-*.js` 355.61 kB) |
| `python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8018`, luego `curl` | `/api/v1/health` y `/health` → 200 `{"status":"ok",...}`; `/api/v1/ready`, `/localidades`, `/fuentes` → 503 `NOT_CONFIGURED`; `/api/v1/nada` → 404 `NOT_FOUND` |
| `curl -H 'Authorization: Bearer x' /api/v1/localidades` | 503 (la ruta aún no evalúa el token) |
| `curl -X OPTIONS` con `Access-Control-Request-Method: PATCH` | **400**; `access-control-allow-methods: GET, POST, OPTIONS`. Relevante para T09 |
| `python -I scripts/verificar_contrato.py` | ver el seguimiento siguiente |

No verificado: arranque del frontend con `npm run dev` y navegador (ya cubierto el 18/11); integración con PostgreSQL (no hay conexión ni `psql`); Firebase real; permisos por rol; Docker. Estas últimas son T05/T13. `docs/contratos/` y este documento están sin commit ni PR; la entrega de la base y la revisión de Andres y Jesus siguen pendientes. Variables y proyecto Firebase: [ENTORNOS](ENTORNOS.md).

### Seguimiento T01 (revisión independiente)

Cambios: `GET /localidades`, `/fuentes` y `/ready` se reclasifican como *scaffold* (ruta existente que solo devuelve `503`); el contrato futuro queda aparte en `x-contrato-futuro`. Las listas usan `{"localidades"}`, `{"fuentes"}`, `{"indicadores"}` (compatibles con `extraerLocalidades`/`extraerFuentes`). `Observacion` conserva los seis campos de `ObservacionRead` y propone `universo` y `nota`; el CSV conserva sus ocho encabezados. `openapi-spec-validator==0.9.0` y `PyYAML==6.0.4` pasan a `backend/requirements-dev.txt`. El verificador ahora compara métodos, parámetros, códigos de respuesta y propiedades de esquema contra `app.openapi()` y los modelos Pydantic.

Comandos (copia del árbol de trabajo, incluidos archivos sin commit, sin `frontend/`, en un directorio temporal con un venv nuevo):

| Comando | Resultado |
|---|---|
| `uv venv --python 3.12 <venv>` + `uv pip install -r backend/requirements-dev.txt` | instalación correcta, incluidas las dos bibliotecas del verificador |
| `python -I scripts/verificar_contrato.py` | `Aviso: Observacion añade ['nota', 'universo'] respecto de Pydantic (propuesto, no implementado).` y `OpenAPI 3.1.0 válido; coincide con el backend (métodos, parámetros, códigos, propiedades). Operaciones: {'implementada': 1, 'propuesta': 18, 'scaffold': 3}.` |
| Prueba negativa: añadir un parámetro `q` al scaffold de `/localidades` en la copia | salida 1: `GET /localidades: parámetros distintos. contrato={('query', 'q')} backend=set()` |

No se repitieron pytest, npm ni el arranque del API (no se tocó código de aplicación). La aceptación humana de Andres y Jesus sigue abierta.
