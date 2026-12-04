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

No verificado aún: datos oficiales integrados, mapa con20 puntos reales, PostgreSQL, permisos reales por rol, comparación, CSV, PDF, E2E completo, carga, despliegue y restauración. El respaldo sectorial documental está en `docs/justificacion/`; no se obtuvo contacto profesional y la entrega no incluye entrevista ni encuesta. El alcance técnico está descrito en [DEFINICION.md](../DEFINICION.md); la planificación se distribuye por separado. El aviso de deprecación de TestClient queda registrado para revisar al actualizar herramientas, sin fallos de prueba.

Las capturas de revisión se conservan como evidencia de la base; no contienen datos personales ni credenciales. La base no se ha publicado en GitHub ni desplegado como parte de este trabajo.

Capturas: [móvil](evidencias/estado-movil-api-desconectada.png), [escritorio](evidencias/estado-escritorio-api-desconectada.png), [mapa conectado sin datos](evidencias/mapa-base-sin-datos.png). El mapa conserva la atribución y muestra el catálogo pendiente sin marcadores ficticios.

## Entorno reproducible y contrato de API (27/28 de noviembre de 2026)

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
| `curl -X OPTIONS` con `Access-Control-Request-Method: PATCH` | **400**; `access-control-allow-methods: GET, POST, OPTIONS`. Relevante para operaciones de administración |
| `python -I scripts/verificar_contrato.py` | ver el seguimiento siguiente |

No verificado en ese corte: arranque del frontend con `npm run dev` y navegador (ya cubierto el 18/11); integración con PostgreSQL (no hay conexión ni `psql`); Firebase real; permisos por rol; Docker. Estas últimas requieren persistencia, identidad y configuración de despliegue. En la rama previa al merge, `docs/contratos/` provenía del commit `684991b` y esperaba aceptación formal; el estado posterior al merge figura abajo. Variables y proyecto Firebase: [ENTORNOS](ENTORNOS.md).

### Revisión independiente del contrato

Cambios: `GET /localidades`, `/fuentes` y `/ready` se reclasifican como *scaffold* (ruta existente que solo devuelve `503`); el contrato futuro queda aparte en `x-contrato-futuro`. Las listas usan `{"localidades"}`, `{"fuentes"}`, `{"indicadores"}` (compatibles con `extraerLocalidades`/`extraerFuentes`). `Observacion` conserva los seis campos de `ObservacionRead` y propone `universo` y `nota`; el CSV conserva sus ocho encabezados. `openapi-spec-validator==0.9.0` y `PyYAML==6.0.4` pasan a `backend/requirements-dev.txt`. El verificador ahora compara métodos, parámetros, códigos de respuesta y propiedades de esquema contra `app.openapi()` y los modelos Pydantic.

Comandos (copia del árbol de trabajo, incluidos archivos sin commit, sin `frontend/`, en un directorio temporal con un venv nuevo):

| Comando | Resultado |
|---|---|
| `uv venv --python 3.12 <venv>` + `uv pip install -r backend/requirements-dev.txt` | instalación correcta, incluidas las dos bibliotecas del verificador |
| `python -I scripts/verificar_contrato.py` | `Aviso: Observacion añade ['nota', 'universo'] respecto de Pydantic (propuesto, no implementado).` y `OpenAPI 3.1.0 válido; coincide con el backend (métodos, parámetros, códigos, propiedades). Operaciones: {'implementada': 1, 'propuesta': 18, 'scaffold': 3}.` |
| Prueba negativa: añadir un parámetro `q` al scaffold de `/localidades` en la copia | salida 1: `GET /localidades: parámetros distintos. contrato={('query', 'q')} backend=set()` |

No se repitieron pytest, npm ni el arranque del API (no se tocó código de aplicación). La aceptación humana del equipo sigue abierta.


### Integración y verificación actual (28 de noviembre de 2026)

La rama `feature-resto` integró el contrato de API publicado en `684991b` antes de su merge. La revisión directa con Claude Code Haiku High cubrió diseño/prototipos, cliente autenticado y maquetas admin/fichas; los revisores corrigieron defectos en selección, estados, cliente Bearer, validación de archivos y maquetas. Una segunda ronda independiente comprobó frontend, backend/contrato e integración smoke. En ese corte previo al merge, el contrato esperaba aceptación humana; el estado actualizado tras el merge se registra abajo. No se implementaron endpoints futuros como si estuvieran activos.

| Comprobación | Resultado |
|---|---|
| `cd frontend && npm test` | 60/60 aprobadas |
| `cd frontend && npm run build` | correcto; JS 372.41 kB (gzip 114.74 kB), CSS 42.88 kB (gzip 13.04 kB) |
| `PYTHONDONTWRITEBYTECODE=1 /tmp/topweb-integracion-venv/bin/python -m pytest -p no:cacheprovider tests/backend` | 38/38 aprobadas; 1 aviso de deprecación Starlette/httpx |
| `PYTHONDONTWRITEBYTECODE=1 /tmp/topweb-integracion-venv/bin/python -I scripts/verificar_contrato.py` | OpenAPI 3.1 válido; 1 operación implementada, 3 scaffolds y 18 propuestas; `universo` y `nota` siguen propuestos |
| Smoke uvicorn en `127.0.0.1:8018` | `/api/v1/health` 200; `ready`, `localidades`, `fuentes` 503 `NOT_CONFIGURED` |
| Chromium headless, 360 px | 11 rutas sin overflow horizontal ni errores de consola; catálogo 503 sin localidades; fixture visual usada solo desde `/tmp` |
| Chromium headless, escritorio | evidencia actualizada de prototipos en `evidencias/admin-y-fichas-escritorio-prototipo.png` |

**Pendiente por dependencias externas del proyecto:** el acceso real requiere Firebase y verificación de identidad en backend; detalle/comparación requieren API de observaciones y datos aceptados; administración, CSV y PDF requieren sus servicios backend. PostgreSQL, autorización real por rol y aceptación de los datos siguen pendientes. No se simularon.

### T05: persistencia PostgreSQL e identidad Firebase (2 de diciembre de 2026)

| Comprobación | Resultado |
|---|---|
| `python -m pytest tests/backend` (SQLite en memoria, **simulación**; sin `TEST_DATABASE_URL`) | 111 aprobadas, 1 omitida (la de deriva de migración) tras endurecer los claims temporales (`auth_time` obligatorio; NaN/Infinity, booleanos, ausencia y futuro rechazados) |
| Mismo comando con `TEST_DATABASE_URL` apuntando a un PostgreSQL 17 desechable local (contenedor `postgres:17-alpine` en 127.0.0.1, eliminado al terminar) | 112 aprobadas (conteo de la ronda anterior: 99): migración `0001` aplicada, sin deriva entre modelos y esquema, `downgrade`/`upgrade` correctos |
| `alembic upgrade head` / `current` / `downgrade base` desde `backend/` contra ese PostgreSQL | correcto |
| `python -I scripts/verificar_contrato.py` | válido; 1 implementada, 3 scaffolds, 18 propuestas (sin cambios) |

Qué es real y qué simulado: la **integridad** (CHECK/UNIQUE/FK) se comprobó en PostgreSQL real local. La **verificación de tokens** usa JWT firmados con una clave RSA generada en la prueba y un proveedor de certificados simulado: no se contactó a Google ni a ningún proyecto Firebase, y por tanto la compatibilidad con tokens reales de `consulta-territorial-topweb` está **sin comprobar**. No hay PostgreSQL de despliegue ni se eligió proveedor. Ninguna ruta productiva evalúa `Authorization` aún; `/ready` sigue en 503 `NOT_CONFIGURED`.

**T05 es parcial.** Falta: (1) rutas — ninguna ruta productiva usa `get_current_user`/`require_role`; (2) readiness — `/ready` sigue en 503 `NOT_CONFIGURED` y no sondea BD ni identidad; (3) token real — nunca se verificó un ID token emitido por el proyecto Firebase real. El proyecto `consulta-territorial-topweb` existe (confirmado por el equipo), sin comprobación desde este repositorio.

### T05 (continuación): readiness y permisos (2 de diciembre de 2026)

| Comprobación | Resultado |
|---|---|
| `python -m pytest tests/backend` (sin `TEST_DATABASE_URL`) | 119 aprobadas, 6 omitidas (las que exigen PostgreSQL real) |
| Mismo comando con PostgreSQL 17 desechable local (`postgres:17-alpine` en 127.0.0.1, eliminado al terminar) | 125 aprobadas: `/ready` 200 con esquema migrado, 503 sin migrar o con revisión distinta, y permisos 401/403/200 contra la BD real |
| `python -I scripts/verificar_contrato.py` | válido; 2 implementadas (`health`, `ready`), 2 scaffolds, 18 propuestas |

**No verificado:** ningún ID token real de Firebase ni conexión a Google/Firebase (no hay cuenta ni configuración disponible sin secretos en este entorno; `identity: ok` en `/ready` es solo presencia y forma de `FIREBASE_PROJECT_ID`); ninguna base PostgreSQL de despliegue (proveedor sin elegir); la página Estado del frontend con el nuevo 200/`DEPENDENCY_UNAVAILABLE` de `/ready` no se ejecutó. **Sin conectar a rutas:** `/localidades` y `/fuentes` son scaffolds sin lectura real (faltan datos cargados, T07; el contrato ya fue aceptado por el equipo), así que `get_current_user`/`require_role` siguen sin usarse en rutas productivas y no se creó ninguna ruta solo para pruebas.

**Ajuste de `/ready` (revisión del PR #12):** el 200 expresa `checks.identity_configured: ok` e `identity_verified: false` (solo configuración; Firebase no se contacta); `identity` queda como alias obsoleto con la misma semántica. La página Estado lo muestra así y un 503 `DEPENDENCY_UNAVAILABLE` aparece como «Dependencia no disponible» (antes habría sido «No configurado»). Fallos de configuración, migraciones ilegibles o errores del controlador devuelven 503 controlado sin URL ni texto de excepción. Frontend: `npm test` 61/61 y `npm run build` correctos; la pantalla no se inspeccionó en navegador.

### T07: carga del dataset y API de consulta (2 de diciembre de 2026)

| Comprobación | Resultado |
|---|---|
| `python -m pytest tests/backend` (SQLite en memoria, **simulación**) | 180 aprobadas, 8 omitidas (las que exigen PostgreSQL real) |
| Mismo comando con PostgreSQL 17 desechable local (`postgres:17-alpine` en 127.0.0.1, eliminado al terminar; `TEST_DATABASE_URL`) | 188 aprobadas: migraciones 0001→0002 sin deriva y reversibles, CLI de carga (dos ejecuciones idempotentes, rechazo sin migrar), lectura con coordenadas de 7 decimales sin redondear |
| `python -I scripts/verificar_contrato.py` | válido; 6 implementadas, 0 scaffolds, 16 propuestas; también ejecutado desde pytest |

Cobertura: 401 (sin token, formato, firma, aud, claims) y 403 (UID sin registro; claims de rol ignorados) en las cuatro rutas, 401 antes que 422 y 403 antes que 404; catálogo, `q` sin acentos, fuentes, detalle (cero, reservado, indicador sin fila ausente, universo, fuente, periodo), comparación (A=B 400, localidad/periodo inexistentes 404, a/b null, sin derivados), lectura del dataset real (Celaya 378143/102775/107992) y 503 sin filtrar detalles de BD.

**Tokens y Firebase:** todos los tokens son **simulados** (RSA local); no se contactó a Google ni a Firebase y no se afirma que funcione con tokens reales. **No verificado:** PostgreSQL de despliegue; recorrido del frontend contra esta API (el frontend no envía token todavía); contenido documental de los universos y de `fecha_consulta`; rendimiento. **Límites funcionales:** solo estado `DISPONIBLE` en la carga; sin administración, CSV de importación, PDF ni `GET /indicadores`.

### T07 (revisión previa a integrar): diccionario oficial e integración con frontend (2 de diciembre de 2026)

- **Diccionario/metadatos:** contraste literal con el ZIP oficial (SHA-256 igual al registrado); universos y descripciones de `POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC` sustituidos por el texto oficial (ya no hay texto provisional), con localizador en `docs/semana-1/04-fuentes-calidad.md` §8; valores y coordenadas sin cambios. `python3 -I scripts/datos/verificar_diccionario_iter.py <zip>` → OK. `fecha_consulta` 2026-11-23 se conserva por estar respaldada por §7; no se atribuyó otra. El texto de universos y `fecha_consulta` que el bloque anterior marcaba como «pendiente de validación» queda así validado contra el ZIP (la `fecha_consulta` depende del registro del equipo en §7).
- **Pruebas:** `python -m pytest tests/backend` (SQLite simulado) 186 aprobadas, 8 omitidas; incluye verificador (ZIP sintético) y `test_integracion_frontend.py`.
- **Integración con el frontend (contrato HTTP, tokens simulados, sin navegador ni Firebase):** `tests/integracion/cliente_contrato.mjs` ejecuta con Node el cliente real (`api.mjs`, `clienteAutenticado.mjs`, `estado.mjs`) contra la API levantada con uvicorn local. Reproducir: `python -m pytest tests/backend/test_integracion_frontend.py -s` (`FRONTEND_DIR=<otro worktree>/frontend` para otra rama).

| Escenario | `frontend` de main (este PR) | `feature/t06-firebase-cliente` (321abcc, base 6e7e486) |
|---|---|---|
| Sin sesión: `/localidades`, `/fuentes` | 401 → «Requiere acceso» | 401 → «Requiere acceso» |
| Con token simulado y rol en BD | 20 localidades, 2 fuentes, detalle y comparación leídos; claves de 9 dígitos como texto, ids > 0, coordenadas en par | igual |
| Usuario sin registro (403) | agrupado como «Requiere acceso» | «Sin permiso» (`forbidden`) |
| 503 `DEPENDENCY_UNAVAILABLE` | «Dependencia no disponible» | **«No configurado»** (impreciso; la rama es anterior a T05) |
| Pruebas unitarias propias | 61/61 | 64/64 |

  Fusionar esa rama con este código **conflicta** en `README.md`, `docs/base/{ENTORNOS,FRONTEND,VERIFICACION}.md`, `docs/contratos/openapi-v1.yaml` y `frontend/src/utils/estado.mjs`; además esa rama renombra `API-v1-propuesta.md` a `API-v1.md`, que este PR sigue editando con el nombre anterior (registro histórico: en T06 el documento quedó como `API-v1.md` y los enlaces vigentes ya lo usan). Los conflictos son de texto, no de contrato HTTP. Orden recomendado: integrar T07, luego rebasar la rama de Andrés sobre main resolviendo `estado.mjs` conservando `forbidden` y `dependency_unavailable`.
- **No verificado:** ningún inicio de sesión real (la rama requiere las variables `VITE_*` del proyecto Firebase `consulta-territorial-topweb`, que existe pero cuyos valores no están en el repositorio) ni recorrido de interfaz en navegador; el contrato de integración está comprobado solo a nivel HTTP con tokens simulados. No debe declararse recorrido funcional hasta probar un token real emitido por el proyecto.

### Cliente de acceso Firebase de Andrés (28 de noviembre de 2026; registro histórico)

Base: `main` en `6e7e486`, que integra el contrato aceptado por el equipo. El cliente Firebase usa variables públicas específicas del entorno, correo/contraseña sin registro, persistencia limitada a la sesión del navegador y Bearer para catálogo/fuentes. No selecciona ni interpreta roles; el backend debe verificar tokens y permisos.

Esta actualización registra la aceptación de T01 indicada en el plan operativo posterior al merge. Las notas anteriores que decían que faltaba aceptación describen el estado previo a esa confirmación y quedan supersedidas; no se cambia el contenido del contrato.

| Comprobación | Resultado |
|---|---|
| `cd frontend && npm test` | 64/64 aprobadas, incluidas pruebas de configuración ausente, persistencia, login/logout y mensajes de error genéricos |
| `cd frontend && npm run build` | correcto; JS 488.43 kB (gzip 150.00 kB), CSS 43.33 kB (gzip 13.13 kB) |
| `cd frontend && npm audit --audit-level=high` | 0 vulnerabilidades reportadas |
| Chromium headless, 360 px | 11 rutas sin overflow horizontal ni errores de consola; sin configuración Firebase se muestra aviso y no formulario ni envío de credenciales |

**No verificado:** inicio/cierre de sesión contra un proyecto Firebase real, emisión y renovación de tokens, backend con verificación de token/roles, API con catálogo/datos aceptados, permisos 401/403 de servidor. El proyecto Firebase y las variables no están configurados; el backend permanece fail-closed.

> Nota (integración T06 sobre main 726473a): lo que esa sección llama «no verificado» sobre backend con verificación de token/roles ya existe desde T05/T07 (probado con tokens simulados); el inicio de sesión real sigue sin verificar.

### T06: integración del cliente Firebase de Andrés sobre main (2 de diciembre de 2026)

Se reutilizó con `git cherry-pick` el commit `321abcc` de `feature/t06-firebase-cliente` (autoría de AndyMonjaras conservada) sobre `main` en `726473a`. Conflictos resueltos: `estado.mjs` (se conservan **ambos** estados `forbidden` y `dependency_unavailable`), `README.md`, `ENTORNOS.md`, `FRONTEND.md`, `openapi-v1.yaml` y `VERIFICACION.md` (texto de las dos ramas, con el estado vigente de T05/T07); el renombre `API-v1-propuesta.md` → `API-v1.md` de esa rama se aplicó sobre el contenido actual del documento (sin perder las filas implementadas de T05/T07). Sin cambios de contrato HTTP ni de backend.

| Comprobación | Resultado |
|---|---|
| `cd frontend && npm ci && npm test` | 66/66 (64 de la rama + clasificación de `forbidden`/`dependency_unavailable`/`not_configured`; la prueba de `describirReady` de T05 se conserva) |
| `cd frontend && npm run build` | correcto; JS 489.23 kB (gzip 150.29 kB), CSS 43.33 kB; sin claves en el paquete (variables `VITE_FIREBASE_*` vacías) |
| `cd frontend && npm audit --audit-level=high` | 0 vulnerabilidades |
| `python -m pytest tests/backend` (SQLite simulado) | 186 aprobadas, 8 omitidas |
| Mismo comando con PostgreSQL 17 desechable local (eliminado al terminar) | 194 aprobadas |
| `python -I scripts/verificar_contrato.py` | válido; 6 implementadas, 16 propuestas |

**Integración con tokens simulados** (`tests/backend/test_integracion_frontend.py`, cliente real del frontend contra la API local): sin sesión → 401 «Requiere acceso»; usuario sin registro → 403 «Sin permiso»; con token simulado de usuario registrado → 20 localidades, 2 fuentes, detalle y comparación; 503 `DEPENDENCY_UNAVAILABLE` → «Dependencia no disponible»; ciclo con el módulo real `sesionFirebase.mjs` y un **SDK Firebase simulado**: antes de entrar no hay Bearer, tras iniciar sesión el Bearer abre la API, tras cerrar sesión no hay token y **no se hace ninguna petición**; sin configuración el inicio de sesión se rechaza (`FIREBASE_NOT_CONFIGURED`).

**No verificado:** inicio y cierre de sesión contra un proyecto Firebase **real** (el proyecto `consulta-territorial-topweb` existe, pero sus variables no están en el repositorio y no se dispone de cuenta ni token real en este entorno), emisión/renovación de tokens reales, compatibilidad de los ID tokens reales con la verificación del backend, y la interfaz en navegador (no se repitió la revisión Chromium de esa rama sobre este código fusionado). **No hay recorrido funcional probado hasta contar con un token Firebase real.**

**Revisión del PR #14 (2 de diciembre de 2026).** (1) Corregido: el proyecto Firebase `consulta-territorial-topweb` **existe** (confirmado por el equipo); lo que sigue sin verificarse es el inicio de sesión real y los tokens reales. (2) Enlaces: un recorrido de todos los enlaces relativos de los `.md` no encontró rotos; las únicas menciones de `API-v1-propuesta.md` son las notas históricas de esta bitácora (explicadas), y el ancla `API-v1.md#cors-por-método` de `ENTORNOS.md` existe. (3) Sesión y datos: `useConsulta` conservaba los datos del usuario anterior hasta que terminaban las cuatro solicitudes y no descartaba respuestas tardías por sesión. Ahora la lógica está en `frontend/src/hooks/gestorConsulta.mjs`: al cambiar de sesión (entrar, salir, cambiar de usuario) los datos protegidos se borran de inmediato, las solicitudes anteriores se cancelan y sus resultados se descartan por generación, y `datosVisibles` los oculta incluso en el render previo al efecto; renovar el token o reintentar con la misma sesión no borra nada. Pruebas: `frontend/tests/unit/gestorConsulta.test.mjs` (6; logout con solicitudes en vuelo y respuesta tardía, A→B antes de que B responda, orden inverso de respuestas, render previo al efecto, reintento y misma clave). Comprobado por mutación que las pruebas fallan si se quita la limpieza inmediata, el descarte por generación o el filtro de render. `npm test` 72/72, `npm run build` correcto. Siguen sin verificarse: login/token reales y el comportamiento en navegador (no hay prueba de renderizado de React, solo de la lógica).

## T09 — administración e importación CSV atómica (3 de diciembre de 2026)

| Comprobación | Resultado |
|---|---|
| `python -m pytest tests` (SQLite en memoria, **simulación**; tokens Firebase simulados) | 309 aprobadas, 11 omitidas (las de concurrencia real y colisión entre sesiones requieren PostgreSQL) |
| Mismo comando con `TEST_DATABASE_URL` a un PostgreSQL 17 desechable local (`postgres:17-alpine` en 127.0.0.1, eliminado al terminar) | 320 aprobadas, incluidas: importaciones simultáneas del mismo lote (una gana, sin duplicados ni filas parciales), 4 altas simultáneas de la misma clave natural (201 + 3×409), borrado de localidad frente a alta de observación (nunca huérfanas) y colisión insertada entre validación y commit (409 y rollback del lote completo) |
| `python -I scripts/verificar_contrato.py` | válido; 19 implementadas, 3 propuestas (`GET /indicadores` y las dos fichas PDF). El verificador ahora también resuelve parámetros de ruta compartidos y `allOf` |
| `cd frontend && npm test` / `npm run build` | 72/72 / correcto (sin cambios en el frontend) |

Cubierto: 401 (sin token, token inválido), 403 (rol `consulta` y UID sin registro, sin efectos en la base) en las 13 operaciones y antes que 404/409/422; 422 por cuerpos extra, tipos estrictos, regla estado/valor (cero es valor), coordenadas en par y rangos, fecha de consulta futura; 409 por duplicados y entidades referenciadas; CORS de `PATCH`/`DELETE`; CSV: encabezado, columnas, codificación, duplicados en archivo y en base, localidad/indicador/unidad/fuente/estado/valor inválidos, tope de errores, 413/415 y reversión total.

**Límites reales / no verificado**
- Ninguna prueba usó Firebase real: los tokens son simulados y el proyecto `consulta-territorial-topweb` sigue sin probarse con inicio de sesión ni token reales.
- El frontend **no** consume estas rutas (las maquetas de `#/prototipos` siguen deshabilitadas): queda como bloque siguiente, junto con probar el recorrido de administrador con token real.
- El CSV solo puede importar observaciones `DISPONIBLE`: no tiene columna `nota` y la base la exige en los demás estados (`NOTA_REQUERIDA`); ampliar el CSV o definir una nota por defecto requiere decisión del equipo. Tamaño (2 MiB), filas (20 000), BOM tolerado y tope de 100 errores son valores provisionales.
- Un JSON malformado sin credenciales recibe 400 antes que 401 (FastAPI lee el cuerpo antes de resolver dependencias); no ejecuta ninguna escritura.
- Sin auditoría de cambios, sin control de versión optimista (los PATCH concurrentes bloquean la fila con `FOR UPDATE` en PostgreSQL y el último gana) y sin alta de usuarios/roles por API. No se validó el prefijo municipal `11007` de la CVEGEO (decisión abierta). `POST /admin/indicadores` existe aunque el alcance cerrado sea de tres indicadores.

**Revisión del PR #15 (3 de diciembre de 2026).** Corregido: un `valor` de miles de dígitos pasaba la expresión regular y `int()` lanzaba `ValueError` (límite de conversión de Python) → 500; ahora la longitud se acota (máx. 19 dígitos) antes de convertir y la fila da `422 VALOR_INVALIDO` sin escribir nada. Probado con 100 000 dígitos dentro de 2 MiB, `BIGINT_MAX` exacto (válido), un dígito más, ceros a la izquierda, dígitos no ASCII, campo de 200 000 caracteres, NUL y negativos, con rollback total. Caída de la base durante consultas, durante la validación de la importación y en el commit: `503 DEPENDENCY_UNAVAILABLE` sin SQL, parámetros ni datos de conexión en la respuesta, sin cambios persistidos y con recuperación posterior (simulada con excepciones `OperationalError` inyectadas, **no** con una caída real de PostgreSQL). Los archivos multipart (`FormData`/`UploadFile`) se cierran en éxito, 422, 415 y 503. Resultados: SQLite simulado 327 aprobadas, 11 omitidas; PostgreSQL 17 desechable 338 aprobadas; contrato válido (19/3). Siguen siendo **provisionales y pendientes de acuerdo del equipo** (no aceptados): 2 MiB, 20 000 filas, BOM, 100 errores y el rechazo de estados no `DISPONIBLE` por falta de `nota`. Excepción documentada y probada: JSON malformado sin credenciales → 400 antes que 401.

## T10 — fichas PDF (3 de diciembre de 2026)

| Comprobación | Resultado |
|---|---|
| `python -m pytest tests` (SQLite en memoria, **simulación**; tokens Firebase simulados) | 343 aprobadas, 11 omitidas (concurrencia real, solo PostgreSQL) |
| Mismo comando con `TEST_DATABASE_URL` a PostgreSQL 17 desechable local (`postgres:17-alpine` en 127.0.0.1, eliminado al terminar) | 354 aprobadas |
| `python -I scripts/verificar_contrato.py` | válido; 21 implementadas, 1 propuesta (`GET /indicadores`) |
| `cd frontend && npm test` | 72/72 (sin cambios en el frontend) |

PDFs reales: se descargan por la API, se abren y se extrae su texto con `pypdf` (dependencia de desarrollo) y, cuando existe, con `pdftotext`/`pdfinfo` de poppler como segundo lector independiente. Cubierto: 401 (sin token, token inválido) y 403 (UID sin registro) en JSON; ambos roles descargan; 404 (localidad, periodo), 400 (A = B), 422 y 503 sin fugas, siempre JSON; contenido (CVEGEO con cero inicial, acentos, periodo y fecha de emisión por separado, unidad, universo, estado, fuente, nota, fuentes con fecha de consulta, cero ≠ faltante, faltantes explícitos, localidad sin filas en el periodo, comparación simétrica sin ganador ni porcentajes); paginación con 80 indicadores (varias páginas, cabecera repetida, «Página x de y»); texto adverso (marcado, `&`, emoji, CJK) sin romper el PDF.

**Límites / no verificado**
- Tokens simulados; ningún PDF se generó con Firebase real ni se probó el recorrido en navegador. (Superado: el botón de descarga del frontend llegó con T08 y su revisión con T08.)
- Se validó la apariencia a ojo solo en la revisión visual posterior (abajo); no hay validación de accesibilidad (PDF/UA) ni de impresión.
- Sin tope de tamaño ni caché; sin firma ni sello. `Content-Disposition` expuesto en CORS (decisión del contrato resuelta aquí; el equipo puede revisarla).
- La fecha de emisión es la del servidor (`date.today()`, zona del servidor), sin hora.
- Los PDF contienen metadatos de fecha de creación de reportlab (no son byte a byte reproducibles).

**Revisión visual y textos extremos de T10 (3 de diciembre de 2026).** Con el dataset T02 real cargado en un PostgreSQL 17 desechable (20 localidades, 3 indicadores, 60 observaciones; contenedor eliminado), se generaron la ficha individual (Celaya, 110070001) y la comparativa (Celaya 110070001 y Gasca 110070102, 2020), se convirtieron a PNG con `pdftoppm` y se **abrieron las imágenes**: una página cada una, texto legible, tablas sin cortes, acentos correctos, valores 378 143 / 2 254 etc. con su unidad, universo y fuente, periodo y fecha de emisión separados y pie «Página 1 de 1». La primera revisión (tipografía Helvetica estándar) mostró que los caracteres fuera de Latin-1 se perdían como «?» y que una celda más alta que una página lanzaría un error de maquetación: se corrigió con Bitstream Vera incrustada (`pdffonts`: incrustada y con subconjunto), marcador `[U+XXXX]` para lo que la fuente no dibuja (sin pérdida silenciosa), normalización NFC y fragmentación de celdas en filas consecutivas.
Extremos probados (en PostgreSQL con el dataset real modificado de forma efímera, y en pruebas automáticas con SQLite y PostgreSQL): `nota`, `descripcion` y `universo` de 10 000 caracteres, `enlace` de 2000 sin espacios, `institucion` de 200, `titulo` de 255, `edicion` de 100, con acentos, comillas, € y caracteres no dibujables → ficha de 22–23 páginas, sin 500, con todos los fragmentos presentes en el texto extraído (cabeceras repetidas y pie «Página x de y» en cada página; se abrieron páginas 1, 2, 11 y la última). La API administrativa ahora rechaza con 422 más de 10 000 caracteres en `nota`/`descripcion`/`universo` y más de 200 en `institucion` (la base tiene `varchar(200)`; el contrato y el esquema decían 255 y se alinearon también el nombre de localidad a 200). Resultados: SQLite simulado 347 aprobadas, 11 omitidas; PostgreSQL 17 desechable 358 aprobadas; contrato válido (21/1).
**Limitaciones que persisten:** `[U+XXXX]` es legible pero no es el glifo (CJK, emoji, controles y marcas sin precomponer); una fila fragmentada muy larga ocupa muchas páginas (20+ en el máximo permitido); no hay PDF/UA; no se compara con un visor distinto de `pdftoppm`/`pypdf`/`pdftotext`; tokens simulados y sin Firebase real.

## T08 — detalle, comparación y descarga de fichas en el frontend (3 de diciembre de 2026)

| Comprobación | Resultado |
|---|---|
| `cd frontend && npm test` | 87/87 (nuevos: `ficha.test.mjs`, `gestorFicha.test.mjs`) |
| `cd frontend && npm run build` | correcto |
| `python -m pytest tests` (SQLite en memoria, simulación; tokens simulados) | 348 aprobadas, 11 omitidas |
| Mismo comando con PostgreSQL 17 desechable local (`postgres:17-alpine` en 127.0.0.1, eliminado al terminar) | 359 aprobadas, incluida `test_fichas_t08_con_modulos_reales_del_frontend` |

**Integración real** (`tests/integracion/fichas_t08.mjs`, módulos reales del frontend contra la API con PostgreSQL y el dataset T02, tokens simulados): detalle y comparación validados con las funciones de la interfaz (periodo 2020, POBTOT/VIVPAR_HAB/VPH_C_ELEC con unidad, universo y fuente); el gestor carga con sesión y, al salir, no queda ningún dato; errores clasificados (sin token → 401 sin tocar la red, UID sin registro → 403, localidad inexistente → 404, periodo sin datos, A = B → 400); descarga real de ambos PDF con `descargarFicha` (tipo `application/pdf`, nombre del contrato) y su texto extraído con `pypdf`; sin periodo la API responde 422 (nunca se asume uno).

**Inspección en navegador** (Chrome headless contra un arnés fuera del repositorio: API real con PostgreSQL efímero, Vite con un SDK Firebase **simulado** que ya tiene sesión y un token firmado localmente): se abrieron capturas del catálogo con detalle, la comparación a 1100 px y a 390 px. Hallazgos corregidos: (1) la ficha se quedaba en «Cargando» tras el doble montaje de React StrictMode porque `detener()` no reiniciaba el gestor (ahora sí; prueba unitaria); (2) a 390 px las columnas A y B quedaban fuera de pantalla: las filas se apilan como tarjetas (roles ARIA explícitos). No se hizo clic en los botones de descarga dentro del navegador (la extensión de Chrome no estaba disponible y Chrome headless solo toma capturas); la descarga se verificó con los módulos reales en Node, no con el diálogo de descarga del navegador.

**No verificado / límites:** ningún inicio de sesión ni token de Firebase reales (el proyecto `consulta-territorial-topweb` sigue sin probarse); no hay pruebas de componentes React (sin jsdom/testing-library: la lógica está en módulos sin React que sí tienen pruebas); el arnés de navegador no se incluye en el repositorio; sin lector de pantalla probado (solo roles, etiquetas y regiones); `GET /indicadores` no existe (propuesta del contrato), por lo que el detalle muestra solo las filas existentes; el periodo 2020 está fijo en la interfaz por el alcance del proyecto.

**Revisión del PR #17 (3 de diciembre de 2026).**
- **README:** se reescribió el párrafo de estado separando *implementado y probado con tokens simulados*, *no probado con Firebase real*, *aún no conectado en el frontend* (administración/CSV) y *otros límites*; ya no dice que la comparación no muestra observaciones ni que el PDF no es funcional. La nota de T10 que decía «el frontend no tiene botón de descarga» queda marcada como superada.
- **Enlaces de fuentes:** `Ficha.jsx` ya no pone `f.enlace` directo en `href`: `enlaceSeguro()` solo acepta URL absolutas http/https sin credenciales (≤ 2000); el resto se muestra como texto plano «Enlace no válido (no se enlaza)». Pruebas unitarias con `javascript:` (incluidas mayúsculas, espacios, saltos y tabuladores), `data:`, `vbscript:`, `file:`, `blob:`, `ftp:`, relativos, `//host`, credenciales, URL inválida, vacío, no texto y el enlace oficial del ITER. En el navegador (Chrome headless, fuente con enlace manipulado en el PostgreSQL efímero): el enlace oficial se renderiza como `<a href="https://www.inegi.org.mx/…">`; `javascript:alert(1)`, `data:text/html,<script>…` y «no es una url» salen como texto escapado y ninguna aparece en un `href`.
- **Descarga y cambio de sesión:** la lógica salió del componente a `gestorDescarga.mjs` (sin React) y `descargarFicha` comprueba la señal tras recibir la respuesta. Pruebas (97/97 en total): cambio de usuario o cierre de sesión cancelan la solicitud y limpian estado y mensaje en el acto; una respuesta o error que llega tarde (simulando una petición que ignora la señal) no guarda archivo ni escribe estado; una descarga nueva cancela la anterior; desmontar cancela.
- **Clic de descarga en navegador (sí se pudo):** Chrome headless ejecutó el clic REAL en «Descargar ficha comparativa PDF» (arnés fuera del repositorio: API real con PostgreSQL efímero y dataset T02, SDK Firebase **simulado**): se creó un Blob `application/pdf` de 45 350 bytes, el enlace de descarga se llamó `ficha-comparacion-110070001-110070102-2020.pdf` y la interfaz mostró «PDF descargado». Segundo escenario: clic y cierre de sesión inmediato → ningún blob ni descarga, estado vacío y botón deshabilitado. El archivo no se guardó en disco (el arnés solo registra el clic); la respuesta tardía de verdad se probó con pruebas unitarias, no en el navegador.
- Resultados: frontend 97/97 y build; SQLite simulado 348 aprobadas, 11 omitidas; PostgreSQL 17 desechable 359 aprobadas. Siguen sin probarse un inicio de sesión ni un token de Firebase reales.

## T11 — administración y CSV en el frontend (3 de diciembre de 2026)

- Unitarias (`node --test`): 115 de 115 (18 nuevas: construcción de solicitudes, mapeo de errores 401/403/409/422/503, gestor de operación con cambio de sesión, respuestas tardías y reemplazo).
- Integración con módulos reales del frontend (`tests/integracion/admin_t11.mjs`, API real, tokens SIMULADOS): alta con valor 0, lectura, cambio a RESERVADO, 409 duplicado, 422 por campo, 401 sin token sin red, 403 consulta y sin registro, baja y 404, CSV correcto (2 filas), CSV con errores (filas 3 y 4, sin filas guardadas), 403 y 415 en CSV, cierre de sesión con operación en vuelo y con error mostrado. Backend: 349 pasadas/11 omitidas en SQLite; 360 pasadas en PostgreSQL 17 desechable.
- Navegador: Chrome headless (escritorio y 390 px) contra la API real y PostgreSQL desechable, con SDK Firebase simulado: 403 con cuenta de consulta, 422 con errores por campo, CSV con errores por fila y sin sesión sin formularios. No se hizo con Chrome interactivo ni Firebase real.
- No verificado: login/token Firebase reales; administración de localidades, indicadores y fuentes en la interfaz (fuera de alcance). Reglas CSV provisionales: pendientes de acuerdo, no aceptadas.

## T11b — catálogos administrables y GET /indicadores (3 de diciembre de 2026)

- Backend: `GET /indicadores` implementado conforme al contrato (`{"indicadores": [...]}`, orden por `clave`, 401/403/422/503; sin inventar datos). `openapi-v1.yaml` y `API-v1.md` pasan de «propuesta» a «implementada»; `verificar_contrato.py`: 22 implementadas, 0 propuestas. Pruebas nuevas: lista ordenada, catálogo vacío, rutas protegidas y openapi.
- Frontend: 123 pruebas unitarias (8 nuevas, `adminCatalogos.test.mjs`); build correcto.
- Integración con módulos reales (`tests/integracion/admin_catalogos_t11b.mjs`, API real, tokens SIMULADOS): GET /indicadores con administrador y consulta y 401 sin red; alta, 409, 422 por campo, cambio y baja de indicadores, fuentes y localidades; 409 al borrar registros con observaciones; 404 al repetir la baja; enlace `javascript:` guardado y nunca hipervínculo; coordenadas como par y nulas; 403 de consulta y sin registro; lista borrada al salir.
- Backend: 355 pasadas y 11 omitidas en SQLite; 366 pasadas en PostgreSQL 17 desechable. Navegador: Chrome headless (escritorio y 390 px) con SDK simulado: alta de indicador y de fuente, 422 por campo, 403 con cuenta de consulta, 409 al eliminar una localidad con observaciones, cancelar una baja y ausencia de `href` peligroso. La inspección encontró y corrigió un identificador duplicado (`cat-fuentes-titulo`) entre el encabezado y el campo.
- No verificado: login/token Firebase reales; Chrome interactivo; lectores de pantalla. Reglas CSV provisionales: pendientes de acuerdo, no aceptadas. Sin auditoría de cambios ni control de versión optimista (el último PATCH gana).

## T12 — auditoría (3 de diciembre de 2026)

Informe completo: [AUDITORIA-T12.md](AUDITORIA-T12.md). Corregido: un NUL en textos producía `503` engañoso en PostgreSQL (ahora `422`); documentación de errores desactualizada. Pruebas nuevas: `tests/backend/test_auditoria_t12.py`; recorridos de navegador reproducibles en `tests/navegador/` con salidas en `docs/base/evidencias/t12/`. Todo con tokens simulados; no se validó Firebase real, usuarios humanos, despliegue ni respaldo. Reglas CSV: siguen provisionales y no aceptadas.

## T13 — carga de 20 usuarios y respaldo/restauración (3 de diciembre de 2026)

Informe y límites: [ENSAYO-T13.md](ENSAYO-T13.md); evidencias en `docs/base/evidencias/t13/`. Equipo único, PostgreSQL 17 desechable, tokens simulados, dataset T02: p95 con 20 usuarios sin pausa de 146 ms (catálogo), 173 ms (detalle), 211 ms (comparación), 592 ms (PDF de detalle) y 656 ms (PDF de comparación), 0 errores; con pausa de 1 a 3 s, 16 a 36 ms. Respaldo `pg_dump -Fc` restaurado en un PostgreSQL independiente con contenido, esquema y respuestas de la API idénticos. **No acredita producción, Firebase real ni usuarios humanos.**


## T14 — guía reproducible, matriz RF/RNF y copia limpia (3 de diciembre de 2026)

Documentos nuevos: [GUIA-REPRODUCIBLE](GUIA-REPRODUCIBLE.md) y [MATRIZ-RF-RNF](MATRIZ-RF-RNF.md). Se corrigieron textos desactualizados: `AGENTS.md` aún decía que no existían login, administración, CSV ni PDF, y `API-v1.md` contaba 6 operaciones implementadas (son 22). Nuevo: `scripts/verificar_enlaces_docs.py` (enlaces locales de los `.md`, sin red; prueba en `tests/backend/test_enlaces_docs.py`).

Copia limpia (`git clone --no-hardlinks` de `f134f2c`, venv nuevo, `npm ci`; el árbol quedó limpio): pytest SQLite **427 pasadas, 13 omitidas y 2 fallidas**. Las 2 fallas (`test_carga_t13.py`, trampas de señal INT) ocurrían solo si pytest se lanzaba desde un proceso en segundo plano de un shell no interactivo, que hereda SIGINT ignorado y bash no puede atrapar una señal ignorada. Las pruebas ahora restablecen las señales antes de lanzar el subproceso. Repetida la copia limpia sobre el commit de esta rama (`27fd152`, también lanzada en segundo plano): **431 pasadas, 13 omitidas, 0 fallidas**; `verificar_enlaces_docs.py`: 23 archivos y 83 enlaces locales sin rotos (4 URL externas no visitadas); `npm test` 123/123. `verificar_contrato.py`: 22 implementadas, 0 propuestas. Dataset: «20 localidades, 60 observaciones» (`--solo-validar`). `npm ci` sin vulnerabilidades y `npm run build` correcto.

Pasos de la guía ejecutados con PostgreSQL 17 desechable (`postgres:17-alpine`, 127.0.0.1, contenedor eliminado): `alembic upgrade head` (0001 → 0002), carga T02 (2 fuentes, 3 indicadores, 20 localidades, 60 observaciones; segunda carga sin cambios), API real: `/health` 200, `/ready` 200, `/localidades` sin token 401. Suite completa con `TEST_DATABASE_URL`: 440 pasadas y 2 omitidas (las 2 de Docker real, que requieren `TOPWEB_PRUEBAS_DOCKER=1`). Una primera ejecución dio 1 falla en `test_contrato_con_cliente_real_del_frontend` (causa hallada después: ver abajo).

**No verificado en T14:** Firebase real, usuarios humanos, despliegue, respaldo/restauración operativos, Postman, aceptación docente, aceptación de las reglas CSV (siguen provisionales y no aceptadas), `npm audit`.

**Falla aislada investigada (T14b).** Causa reproducida: el shell que lanzó pytest tenía exportadas `DATABASE_URL` (a un PostgreSQL ya migrado) y `FIREBASE_PROJECT_ID`; con ambas `/ready` responde 200 y la prueba, que espera 503, fallaba con `KeyError: 'http'`. No era el fixture de puertos (puerto libre, espera de arranque, cierre del servidor y del hilo correctos) ni una carrera. Antes de la corrección: 1 de 1 con el entorno contaminado (con solo `FIREBASE_PROJECT_ID`, sin base migrada, no falla) y 0 de 20 en entorno limpio. Corrección: el fixture `servidor` elimina `FIREBASE_PROJECT_ID` del entorno (`monkeypatch`); con el entorno contaminado y PostgreSQL migrado, `test_integracion_frontend.py` completo: 0 fallas en 20 repeticiones. Nuevas pruebas del orden de errores (`test_orden_auth_t14.py`): sin cabecera → 401 `AUTH_REQUIRED`; con Bearer y sin `FIREBASE_PROJECT_ID` → 503 `AUTH_UNAVAILABLE`. La guía y la matriz se ajustaron (CSRF condicionado a no usar cookies de autenticación).

## T15 — colección Postman (3 de diciembre de 2026)

[docs/postman](../postman/README.md): colección v2.1 de 38 peticiones generada desde `openapi-v1.yaml` (cubre las 22 operaciones), entorno sin secretos y CSV ficticios. Pruebas: `tests/backend/test_postman_t15.py` (estructura, cobertura de rutas y métodos del OpenAPI, sin credenciales, toda escritura con compuerta o con rechazo esperado, generador sincronizado; 8 pasan sin Docker y 1 con `TOPWEB_PRUEBAS_DOCKER=1`). Ejecución real con `tests/postman/ejecutar.sh` (PostgreSQL 17 desechable, API real, tokens simulados, ejecutor propio en biblioteca estándar): sin escrituras 19 ejecutadas y 19 omitidas, 0 fallidas; con escrituras 38 ejecutadas, 0 fallidas, y la base termina con 20/3/2/60 (localidades/indicadores/fuentes/observaciones), como empezó. **No probado:** interfaz de Postman, Newman (no instalado; no se descargó), Firebase real. Hallazgo: el OpenAPI declara `Fuente.fecha_consulta` nullable pero `POST /admin/fuentes` la exige.

**T16 (revisión del PR #23).** La compuerta `skipRequest` puede fallar abierta en clientes antiguos, así que las escrituras pasaron a una colección separada (`…ESCRITURAS-DESTRUCTIVAS`) con `base_url` vacía además de la compuerta; la colección principal queda con 16 `GET` y sin cuerpos (prueba). **Newman 6.2.3** (npm, `--ignore-scripts`, directorio temporal fuera del repositorio): lectura 16 peticiones/31 aserciones/0 fallos; destructiva sin permiso 0 peticiones enviadas (22 omitidas); destructiva con permiso 22 peticiones/38 aserciones/0 fallos; base final 20/3/2/60. Mismo resultado con el ejecutor propio. No probado: GUI de Postman, otras versiones, Firebase real. **Contrato:** discrepancia real en `POST /admin/fuentes` (el YAML usaba la respuesta `Fuente`: fecha nullable y `enlace`/`edicion` obligatorios; el backend usa `FuenteEntrada`, fecha obligatoria no nula) y en `ObservacionEntrada.valor` (opcional en el backend); corregidos en `openapi-v1.yaml`. Prueba nueva `test_contrato_entradas_t16.py` (cuerpos JSON del YAML vs `app.openapi()`).

## T17 — revisión del PR #10 (expediente de justificación sectorial) (3 de diciembre de 2026)

PR #10 (Jesús, rama `docs/justificacion-sectorial`, 22 archivos) contra `main` `021c4f8`: GitHub lo reporta `MERGEABLE`/`CLEAN` y una fusión de prueba local sin commit dio **0 conflictos** (la rama de Jesús no se tocó). Revisado: enlaces locales sin rotos (`scripts/verificar_enlaces_docs.py`); los 2 PDF del equipo abren (8 y 11 páginas; texto extraíble) y los 2 oficiales también (211 y 853 páginas); el HTML de la NOM referencia 9 imágenes locales `pagina-17…25.png`, todas presentes y válidas (PNG), sin scripts ni recursos remotos cargados (solo enlaces `href`). El expediente declara que **no hubo entrevista ni encuesta** y no atribuye demanda a profesionales. No toca el dataset T02 ni el código. Adaptaciones aquí (rama propia, sin cerrar el PR #10): se restituye en el README, atribuida al equipo, la mención de que el profesor aceptó la idea y se aclara que no hay constancia en el repositorio; «Cubierto documentalmente» pasa a «Documentado; suficiencia ante el docente sin comprobar»; la matriz y la guía de T14 se alinean (ya no dicen «respaldo pendiente»). **No comprobado:** que el docente haya revisado o aceptado el expediente; el contenido de las 853 + 211 páginas oficiales (solo se verificó que abren); la exactitud de las citas del informe frente a esas fuentes. Observación: los PDF y la propuesta escriben el apellido del docente distinto («Aguayo» y «Aguayon»); el equipo debe confirmarlo.

## T18 — Docker Compose local (3 de diciembre de 2026)

[DOCKER.md](DOCKER.md): `compose.yaml`, `docker/backend.Dockerfile`, `docker/frontend.Dockerfile`, `docker/servidor_simulado.py`, `.env.example`, `.dockerignore`. Construcción de las 3 imágenes, migración `0001 → 0002`, carga T02 idempotente (20/3/2/60), recorrido con tokens **simulados** (catálogo, detalle, comparación, PDF, 403 de consulta en `/admin`, alta administrativa ficticia), frontend y proxy, reinicio con persistencia (`down` sin `-v`: 20/3/3/60), pruebas en una base separada (37 pasadas) con la demostración intacta, y limpieza de los recursos propios (proyecto `topweb-t18-prueba`; 0 restos; otros contenedores sin tocar). Prueba estática: `tests/backend/test_docker_t18.py` (sin secretos, solo loopback, persistencia explícita, pruebas separadas, migración como paso explícito). Un primer intento falló porque la etapa final del Dockerfile era la simulada (la API real arrancaba el servidor simulado y exigía `TOPWEB_SIMULADO`); se reordenó y se fijó `target` en compose. **No probado:** HTTPS, despliegue, Firebase real, interfaz web con sesión, respaldo/restauración sobre los volúmenes, escaneo de vulnerabilidades de las imágenes.

**T19 (revisión del PR #25).** La simulación quedó en una base y un servicio propios (`db-simulada`, `tmpfs`, sin volumen ni puerto) y `api-simulada` ya no depende de `db`; se niega a arrancar contra otra base. `entrypoint.sh` codifica la clave como componente de URL (pruebas con `@ : / # % %41`, espacios, `?x=1&y=2`, comillas, `$`, `\` y Unicode, sin imprimirla; con Docker, `migrar`/`cargar` conectan con esa clave). Prueba de aislamiento con Docker (`test_docker_aislamiento_t19.py`): la base real no cambia al alternar entre `api` y `api-simulada`; la imagen real no contiene la simulación; el proxy de `vite preview` sigue `VITE_API_TARGET` (`API_HOST=api-simulada` para la simulada) y las `VITE_FIREBASE_*` se incrustan al compilar (verificado con valores ficticios). Hallazgo: sin `API_HOST=api-simulada`, el frontend apunta a `api` y responde 500 con `api` detenida (documentado). No probado: HTTPS, despliegue, Firebase real, interfaz web con sesión, respaldo/restauración sobre los volúmenes, escaneo de vulnerabilidades.

## T20 — límites de cuerpo, documentación condicionada y tasa (3 de diciembre de 2026)

[SEGURIDAD-OPERACION](SEGURIDAD-OPERACION.md). Implementado: límite de cuerpo por streaming (`TOPWEB_MAX_BODY_BYTES`, 1 MiB; 413 `PAYLOAD_TOO_LARGE`; CORS coherente; contrato OpenAPI/YAML actualizado; CSV y sus reglas sin cambios) y `TOPWEB_DOCS` (`auto`: docs desactivadas con `TOPWEB_ENV=production`). Pruebas: `test_limites_t20.py` (20 casos, incluido el Content-Length que miente por llamada ASGI directa y CORS), uvicorn real con curl (3 MB con y sin chunked → 413; producción: `/docs`, `/redoc`, `/openapi.json` → 404), y 191 pruebas de limites/admin/auditoría en PostgreSQL 17 desechable. **Limitación de tasa: no implementada** (un contador en memoria sería engañoso con varios procesos); requisito y alternativas documentados. No probado: proxy inverso, despliegue, conexiones lentas, Firebase real.

## Cierre operativo de `main` d0a6631 (4 de diciembre de 2026 UTC)

Trabajo documental en clon temporal; no se alteró el checkout principal ni se creó un worktree. No se cambiaron roles, configuración ni datos de aplicación. Se usaron los perfiles privados ya autorizados y solo se guardaron conteos y hashes agregados; no se copiaron a la documentación UIDs, nombres, correos, tokens ni claves.

| Comprobación | Resultado |
|---|---|
| TLS efectivo del servicio aislado | Panel del servicio exacto `srv-dc91nfmc6qcc73as5b50`, despliegue Live: `DB_SSLMODE=verify-full`; `DB_SSLROOTCERT` apunta al Secret File `supabase-ca.crt` bajo `/etc/secrets`. Laravel configura `sslmode`/`sslrootcert` con esas variables; no se encontró `DB_URL` en el panel. `/salud/bd` devolvió 200 y el controlador ejecuta `select 1`, por lo que la conexión efectiva verificó CA y nombre del servidor en esa consulta. La copia privada local con `require` era obsoleta o de otro servicio y no se tomó como estado del producto. No se cambió configuración ni se reinició el servicio. Esto no demuestra el modo TLS de cada sesión concurrente. |
| Conteo inicial de `public` | 6 relaciones; `fuentes` 2, `indicadores` 3, `localidades` 20, `migrations` 5, `observaciones` 60, `usuarios` 2; 92 filas en total. |
| Actividad antes de la intervención | Se esperó a observar cero sesiones activas y cero transacciones `idle in transaction`; se guardó conteo/hash previo al reinicio. No se capturaron textos SQL ni identidades de conexión. |
| Respaldo nuevo | `public-20261204T045440Z.dump`, formato custom, 20 534 bytes, `0600` en directorio `0700`; contiene las 2 filas actuales de `usuarios`. El archivo y los manifiestos están en almacenamiento local privado y no forman parte de este PR. |
| Restauración y comparación | PostgreSQL 17 desechable, `--network none`, sin puerto publicado; `pg_restore --exit-on-error`. Los conteos y hashes del contenido de cada fila coincidieron; columnas, índices, nombres/validación de restricciones y secuencias coincidieron. Un rol inválido de prueba fue rechazado. |
| Reinicio aislado de aplicación | Render registró “Service restarted by you” a las 05:08 UTC. Solo se reinició el servicio Laravel; PostgreSQL no se reinició. Después: `/salud` 200, `/salud/bd` 200, `/api/v1/perfil` sin token 401. Los conteos y hashes permanecieron iguales: 2/3/20/5/60/2. |
| Automatización observada | Auto-deploy de Render activo; la instancia gratuita puede dormir y demorar 50 s o más. El campo Health Check Path estaba vacío. No se encontró respaldo de producción programado ni monitor/alerta externa confirmado; `tests/carga/respaldo.sh` solo ensaya bases desechables. |

En una verificación previa independiente, registrada el 4 de diciembre de 2026 a las 04:37 UTC, se confirmó SSL enforcement activo en el proyecto Supabase y una conexión nueva por pooler presentó TLS 1.3 y `pg_stat_ssl.ssl=true` con CA validada. Este dato de panel y sesión es evidencia global del proveedor en ese momento; no demuestra que todas las conexiones concurrentes o futuras hayan negociado TLS. No sustituye la comprobación `verify-full` propia de Laravel ni el respaldo y restauración del esquema `public`.

La [guía operativa](OPERACION-RESPALDO-MONITOREO.md) establece retención propuesta y manual, revisión semanal y después de cambios, verificación mensual en PostgreSQL desechable, pasos de respaldo y límites de recuperación/monitoreo. **No equivale a respaldo integral de Supabase ni incluye Auth, Storage u otra configuración del proveedor. El dump no se restauró en nube.** La restauración operativa en nube, el RPO/RTO real y la verificación TLS de todas las sesiones siguen sin demostrarse.
