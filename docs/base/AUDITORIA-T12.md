# Auditoría T12 (3 de diciembre de 2026)

Alcance: el código en `main` tras la integración de T11b (PR #19, `5d922da`), la API (consulta, fichas, administración, CSV),
la interfaz y su documentación. Método: pruebas automáticas nuevas, sondeo de entradas hostiles, recorridos de navegador
(escritorio 1280 px y móvil 390 px) contra la API real con PostgreSQL 17 desechable. **Todos los tokens y el SDK de Firebase son
simulados**: nada de esto demuestra que funcione con Firebase real.

## Hallazgos

| # | Hallazgo | Gravedad | Estado |
|---|---|---|---|
| 1 | Un carácter NUL en un texto (clave de indicador, código de fuente, `indicador`/`fuente` de una observación, ruta `/admin/indicadores/{clave}`, `?q=`, `nota`) llegaba a PostgreSQL y la API respondía `503 DEPENDENCY_UNAVAILABLE` (la consulta previa de duplicado fallaba antes del commit): el cliente veía «base no disponible» ante un dato inválido. En SQLite se guardaba el NUL. | Media (respuesta engañosa; no hay pérdida de datos ni salto de permisos) | **Corregido**: el servidor rechaza NUL con `422 VALIDATION_ERROR` en cuerpos, rutas y consulta; prueba `test_nul_se_rechaza_con_422_en_todas_las_entradas_de_texto` (PostgreSQL y SQLite) |
| 2 | Documentación desactualizada: `API-v1.md` marcaba como «propuesta» o «aún sin rutas» códigos ya implementados (`CONFLICT`, `FILE_TOO_LARGE`, `UNSUPPORTED_MEDIA_TYPE`, `PERIODO_NOT_FOUND`, `INVALID_COMPARISON`, 401/403) y `core/auth.py` decía que las dependencias no estaban conectadas | Baja | **Corregido** (texto) |
| 3 | No hay tope de tamaño para cuerpos JSON: un cuerpo de 8 MiB se lee completo y recién entonces falla por validación (422). El CSV sí tiene tope (provisional). | Baja/media (agotamiento de memoria con muchos envíos; requiere un administrador autenticado) | **Corregido en T20**: tope configurable por streaming (413 `PAYLOAD_TOO_LARGE`, 1 MiB por omisión); un proxy inverso sigue siendo recomendable para tiempos y conexiones. Ver [SEGURIDAD-OPERACION](SEGURIDAD-OPERACION.md). Se deja la prueba que confirma que no hay 500 |
| 4 | Sin limitación de tasa ni bloqueo por intentos; `/docs`, `/redoc` y `/openapi.json` son públicos | Baja (informativa) | `/docs`, `/redoc` y `/openapi.json` quedan desactivadas con `TOPWEB_ENV=production` (T20); **limitación de tasa: sigue pendiente** (requiere decidir proveedor; ver [SEGURIDAD-OPERACION](SEGURIDAD-OPERACION.md)) |

No se encontraron fallos de autorización: ninguna ruta (20 operaciones recorridas desde el OpenAPI real) responde sin token, con token inválido o
con un UID sin registro; el rol `consulta` recibe 403 en toda `/admin/*` y no cambia ningún dato; los claims `role`/`rol`/`admin`, el UID con otra
mayúscula, espacios, caracteres invisibles o normalización distinta, el token en query/cookie/cabeceras alternas y los tokens manipulados
(`alg:none`, HS256, firma truncada, cuerpo alterado, otra clave, `kid`/`aud`/`iss` ajenos, vencido, `iat` futuro, `sub` vacío o de 129) son 401/403.
CORS no refleja orígenes ajenos. Las respuestas de error no contienen trazas ni rutas internas.

## Decisiones CSV provisionales

Sin cambios: 2 MiB, 20 000 filas, BOM tolerado, 100 errores reportados y solo `DISPONIBLE` importable (el CSV no tiene columna `nota`)
siguen **pendientes de acuerdo del equipo y no aceptadas**. Se añadió una prueba de que un NUL en el CSV da `422` por fila, no `500`.

## Evidencia reproducible

- Pruebas: `tests/backend/test_auditoria_t12.py` (26 pruebas: matriz de roles sobre las rutas del OpenAPI real, tokens manipulados, cabeceras,
  CORS, NUL, enteros enormes, CVEGEO estricto, cuerpos grandes/profundos, inyección SQL/HTML tratada como dato, errores sin filtraciones).
- Navegador: `tests/navegador/ejecutar.sh` (ver su cabecera) levanta la API real con Firebase simulado, el frontend con el SDK sustituido por
  `tests/navegador/stub-firebase.mjs` y Chrome headless. Salidas guardadas en `docs/base/evidencias/t12/*.json`:
  - `recorrido-{1280,390}.json`: sin sesión (catálogo y administración piden iniciar sesión, 0 datos), inicio de sesión, catálogo (20), ficha
    (3 filas con unidad, universo y fuente), comparación (sin ganador ni porcentajes), mapa, administración, cierre de sesión (sin formularios ni
    datos, comparación sin tablas), sin token en `localStorage`/`sessionStorage`, consola sin errores.
  - `dom-{1280,390}.json`: en 8 vistas, sin identificadores duplicados, sin controles sin nombre, sin `aria-describedby` rotos, sin enlaces vacíos,
    sin desborde horizontal, un `h1`, `lang="es"`, objetivos táctiles ≥ 24 px.
  - `admin-consulta-403-*`, `admin-422-*`, `admin-409-borrar-*`, `csv-errores-*`: 403 con cuenta de consulta, 422 por campo, 409 al borrar con
    observaciones y CSV con errores por fila sin guardar nada.

## Resultados de la batería completa (tokens simulados)

Backend 381 pasadas y 11 omitidas en SQLite; **392 pasadas en PostgreSQL 17 desechable** (migración Alembic real); frontend 123 de 123;
`verificar_contrato.py`: 22 implementadas, 0 propuestas; build correcto. (Una primera ejecución en PostgreSQL dio errores de fixture porque el
contenedor aún no estaba listo; se repitió con una base nueva y pasó.)

## Lo que NO se probó

- **Firebase real**: ningún inicio de sesión, token ni certificado reales; no se probó revocación de tokens ni usuario deshabilitado, ni que el
  formato de los tokens reales coincida con los simulados. El proyecto `consulta-territorial-topweb` sigue sin probarse.
- **Usuarios humanos**: ninguna prueba de usabilidad; lectores de pantalla y navegación completa por teclado no se probaron (solo comprobaciones
  automáticas del DOM). Chrome headless, no un Chrome interactivo ni Safari/Firefox/móvil físico.
- **Despliegue**: sin servidor de producción, TLS, proxy inverso, cabeceras de seguridad (CSP, HSTS), topes de tamaño ni límites de tasa.
- **Respaldo y recuperación**: no hay procedimiento de respaldo, restauración ni retención; las bajas son físicas.
- Carga y rendimiento; `npm audit` y análisis de dependencias (requieren servicios externos); teselas del mapa de OpenStreetMap (recurso externo,
  no se contactó); concurrencia de muchos administradores más allá de las pruebas existentes de T09.
