# Contrato HTTP `/api/v1`

Estado: **contrato aceptado por el equipo e integrado en `main`** (revisión `6e7e486`). Este documento resume el contrato aceptado y enumera detalles de implementación que requieren acuerdo solo si una tarea necesita resolverlos o cambiar el alcance. La instalación desde un clon limpio sigue pendiente de comprobar. La fuente formal es [`openapi-v1.yaml`](openapi-v1.yaml) (OpenAPI 3.1); este documento resume convenciones y lista las decisiones abiertas.

Cada operación del YAML se clasifica en una de tres categorías, que no deben confundirse:

- **implementada**: existe, está conectada y la comprueba `verificar_contrato.py`.
- **scaffold**: la *ruta* existe, pero únicamente devuelve `503 NOT_CONFIGURED`; no acepta parámetros ni evalúa `Authorization`. El YAML describe solo ese comportamiento en `parameters`/`responses`; la operación funcional futura aparece aparte en `x-contrato-futuro`.
- **propuesta**: alcance de [`DEFINICION.md`](../DEFINICION.md) sin ruta en el backend. El estado indica implementación pendiente, no falta de aceptación del contrato. Hoy: 22 implementadas, 0 scaffold, 0 propuestas (resultado de `verificar_contrato.py` el 3 de diciembre de 2026).

`python -I scripts/verificar_contrato.py` (dependencias en `backend/requirements-dev.txt`) valida el YAML y exige que las operaciones implementadas/scaffold coincidan con `app.openapi()` en métodos, parámetros, códigos de respuesta y propiedades de esquema, y que `Localidad`, `Fuente` y `Observacion` tengan las propiedades de los modelos Pydantic (`universo` y `nota` ya existen en `ObservacionRead`). No valida las propuestas ni que el comportamiento futuro vaya a cumplirse.

## Rutas

| Operación | Rol (cuando exista verificación de identidad y persistencia) | Estado actual |
|---|---|---|
| `GET /health` (también `/health` sin prefijo) | público | **implementada**, `200` |
| `GET /ready` (también `/ready`) | público | **implementada**: `200` con `checks.database: ok` si PostgreSQL responde migrado y `checks.identity_configured: ok` si hay `FIREBASE_PROJECT_ID` con forma válida (**solo configuración**; `identity_verified: false`; `identity` es alias obsoleto de `identity_configured`); `503 NOT_CONFIGURED` sin configuración; `503 DEPENDENCY_UNAVAILABLE` si la base cae o no está migrada |
| `GET /localidades` | consulta, administrador | **implementada**: `{"localidades": [...]}`, `?q=` opcional; 401/403/503 |
| `GET /fuentes` | consulta, administrador | **implementada**: `{"fuentes": [...]}`; 401/403/503 |
| `GET /localidades/{cvegeo}?periodo=` | consulta, administrador | **implementada** |
| `GET /indicadores` | consulta, administrador | implementada |
| `GET /comparaciones?localidad_a=&localidad_b=&periodo=` | consulta, administrador | **implementada** |
| `POST /admin/localidades`; `PATCH`/`DELETE /admin/localidades/{cvegeo}` | administrador | **implementada** (T09) |
| `POST /admin/indicadores`; `PATCH`/`DELETE /admin/indicadores/{clave}` | administrador | **implementada** (T09) |
| `POST /admin/fuentes`; `PATCH`/`DELETE /admin/fuentes/{codigo}` | administrador | **implementada** (T09) |
| `POST /admin/observaciones`; `PATCH`/`DELETE /admin/observaciones/{cvegeo}/{indicador}/{periodo}` | administrador | **implementada** (T09) |
| `POST /admin/importaciones/observaciones` (multipart CSV) | administrador | **implementada** (T09) |
| `GET /fichas/localidades/{cvegeo}/pdf?periodo=` | consulta, administrador | **implementada** (T10) |
| `GET /fichas/comparacion/pdf?localidad_a=&localidad_b=&periodo=` | consulta, administrador | **implementada** (T10) |

**`/health` y `/ready` sin prefijo:** el backend monta ambos también en la raíz para sondas de infraestructura. En el YAML se documentan una sola vez bajo `/api/v1` con `x-alias-raiz`, y el verificador comprueba que el alias exista. La API de negocio solo vive bajo `/api/v1`.

Los roles aplican cuando el servidor verifique el token; el alta y el cambio de rol de usuarios **no** son rutas de la API (procedimiento administrativo controlado, sin autoasignación).

## Convenciones alineadas con el código

| Tema | Regla |
|---|---|
| Unidad y universo | Pertenecen al **indicador** (`Indicador {clave, descripcion, unidad, universo}`), pero la observación de lectura conserva `unidad` (ya existe en `ObservacionRead`) y **añade** `universo`, copiados del indicador. Ver «Alineación de campos». |
| Periodo | Entero 1900–2100 (ya validado en `ObservacionBase`), explícito y obligatorio en detalle, comparación y fichas. Sin «último disponible». Es el año de los datos; la fecha de consulta (`Fuente.fecha_consulta`) y la de emisión del PDF son otra cosa. |
| Estados | `DISPONIBLE`, `SIN_DATO`, `RESERVADO`, `NO_APLICA`. Fila ausente ≠ `SIN_DATO`: en el detalle el indicador sin fila simplemente no aparece en `observaciones`; en la comparación `a`/`b` es `null`. |
| Valor | Entero estricto (`True`, `"12"`, `12.0` se rechazan). `0` + `DISPONIBLE` es válido; el resto de estados exige `null`. |
| CVEGEO e `id` | `clave_oficial`, texto `^[0-9]{9}$`; es el identificador en rutas. `id` es entero interno **≥ 1** (`gt=0` en `LocalidadRead`) y nunca vale 0; el cliente rechaza identificadores no positivos o con formato ambiguo. Los códigos de fuente e indicador (`codigo`, `clave`) también son identificadores de ruta. El prefijo municipal `11007` no se valida hoy (decisión abierta 7). |
| Coordenadas | `latitud`/`longitud` WGS84 decimales: par de números o par de `null`; sin inventar puntos. Sin coordenadas, la localidad igual aparece en la lista. |
| Fuentes | Toda observación cita `fuente` (código); detalle y comparación incluyen el arreglo `fuentes` con los códigos citados. `fecha_consulta`: propuesta de fecha ISO `AAAA-MM-DD` sin hora; el esquema actual es `str` libre (decisión abierta 8). |
| Listas | Objeto con la clave del recurso: `{"localidades": [...]}`, `{"fuentes": [...]}`, `{"indicadores": [...]}`. Las dos primeras son exactamente las que ya leen `extraerLocalidades` y `extraerFuentes` del cliente (que también aceptan un arreglo), así que el cliente no cambia. Sin paginación (20 localidades), orden por nombre y luego CVEGEO. Usar `items` habría exigido modificar el cliente y no se propone. |
| Comparación | Mismo indicador y periodo en A y B ⇒ misma unidad y universo. Sin porcentajes entre universos distintos, sin ganador, sin riesgo. A=B ⇒ `400 INVALID_COMPARISON`. |
| Formatos | JSON UTF-8 (`application/json`) salvo la carga `multipart/form-data` (parte `archivo`, `text/csv`) y las fichas `application/pdf` con `Content-Disposition: attachment`. Los errores siempre son JSON, también en PDF y CSV. |
| Autenticación | `Authorization: Bearer <ID token Firebase>` en toda ruta de datos; sin cookies. Hoy el módulo `core/auth.py` rechaza todo y no está conectado a las rutas. |

## Alineación de campos entre esquemas

Una sola definición por campo; «—» significa que no existe en ese contrato. Los ocho encabezados del CSV son los definidos en `DEFINICION.md` y no se modifican.

| Campo | Pydantic hoy (`ObservacionRead`) | Lectura (`Observacion`) | Alta admin (`ObservacionEntrada`) | CSV (8 columnas) | Indicador |
|---|---|---|---|---|---|
| `indicador` / clave | obligatorio | obligatorio | obligatorio | `indicador` obligatoria | `clave` |
| `unidad` | obligatorio | obligatorio (la del indicador) | opcional; si viene debe coincidir | `unidad` obligatoria; debe coincidir | obligatoria (fuente de verdad) |
| `universo` | — | **obligatorio (nuevo)**, el del indicador | nunca se envía | — (no viaja en el CSV) | obligatorio |
| `nota` | — | **nullable (nuevo)** | opcional | — (no viaja; se captura por administración) | — |
| `periodo`, `valor`, `estado`, `fuente` | obligatorios | obligatorios | obligatorios | obligatorios (`valor` vacío si no es `DISPONIBLE`) | — |

Consecuencias: `universo` y `nota` requieren ampliar `ObservacionRead` y el modelo de persistencia; los modelos de escritura se separan de los de lectura. Si el equipo quiere importar la `nota` por CSV habría que cambiar los ocho encabezados: **requiere aprobación del equipo; no se propone.**

## CORS por método

`backend/app/main.py` permite hoy `GET, POST, OPTIONS` y los encabezados `Content-Type, Accept, Authorization`. No se habilita ningún método ahora; cada uno se añade en la tarea que implemente su operación y solo si el contrato lo conserva.

| Método | Uso en el contrato | Estado CORS | Cuándo |
|---|---|---|---|
| `GET` | consulta, fichas PDF | permitido | — |
| `POST` | altas admin, importación CSV (multipart) | permitido | — |
| `OPTIONS` | preflight | permitido | — |
| `PATCH` | modificaciones admin | **no permitido** (preflight 400, comprobado) | al implementar modificaciones, si se mantiene `PATCH` |
| `DELETE` | bajas admin | **no permitido** | al implementar bajas, si se mantiene `DELETE` |

Descarga de PDF por `fetch` entre orígenes distintos: leer el nombre de archivo de `Content-Disposition` requiere `expose_headers=["Content-Disposition"]` (configurado desde T10); con el proxy de Vite en desarrollo no hace falta. Decisión por tomar antes de desplegar orígenes distintos.

## Errores

Cuerpo `{ "error": CODIGO, "message": texto, "details"?: ... }` (ya implementado en `core/errors.py`). Sin trazas, tokens ni secretos.

| HTTP | `error` | Origen |
|---:|---|---|
| 400 | `BAD_REQUEST` | JSON sintácticamente inválido — **implementado** |
| 400 | `INVALID_COMPARISON` | A y B iguales — **implementado** |
| 401 | `AUTH_REQUIRED` | Falta `Authorization` — **implementado** (`core/auth.py`, aplicado a todas las rutas salvo `/health` y `/ready`) |
| 401 | `AUTH_INVALID` | Formato distinto de `Bearer <token>`, o token inválido/vencido — **implementado** (`core/auth.py`, todas las rutas protegidas) |
| 403 | `FORBIDDEN` | UID sin registro o rol insuficiente — **implementado** (consulta/administrador; `/admin/*` solo administrador) |
| 404 | `NOT_FOUND` | Ruta inexistente — **implementado**; recurso administrado inexistente: también `NOT_FOUND` |
| 404 | `PERIODO_NOT_FOUND` | Periodo sin ninguna observación en el sistema — **implementado** |
| 405 | `METHOD_NOT_ALLOWED` | **implementado** |
| 409 | `CONFLICT` | Duplicado, concurrencia o borrado de recurso referenciado — **implementado** (T09) |
| 413 / 415 | `FILE_TOO_LARGE` / `UNSUPPORTED_MEDIA_TYPE` | CSV — **implementado** (T09); los límites concretos siguen provisionales |
| 413 | `PAYLOAD_TOO_LARGE` | Cuerpo JSON de `POST`/`PATCH` administrativos mayor a `TOPWEB_MAX_BODY_BYTES` (1 MiB por omisión), contado en streaming — **implementado** (T20) |
| 422 | `VALIDATION_ERROR` | **implementado** (`details` = errores de validación); en importación, `details` = lista `{fila, columna, codigo, mensaje}` |
| 500 | `INTERNAL_ERROR` | **implementado** |
| 503 | `NOT_CONFIGURED` | **implementado** (base) |
| 503 | `AUTH_UNAVAILABLE` | implementado en `core/auth.py`: sin `FIREBASE_PROJECT_ID` o certificados públicos inalcanzables |
| 503 | `DEPENDENCY_UNAVAILABLE` | implementado en `core/auth.py` para BD no configurada/caída; `/ready` también lo usa |

El borrador anterior usaba `UNAUTHENTICATED`; se sustituye por los códigos que ya emite el backend.

## Importación CSV

Exactamente las ocho columnas, en orden: `clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente`. UTF-8, separador coma. Se valida todo el archivo antes de escribir; un solo error rechaza el lote (`422`) sin filas parciales; la colisión concurrente la resuelve la restricción de BD (`409`). `fila` es la línea del archivo (encabezado = 1). `valor` vacío ⇔ estado distinto de `DISPONIBLE`. `unidad` y `nombre_localidad` deben coincidir con el catálogo. `universo` y `nota` no son columnas: el universo sale del indicador. Una combinación localidad/indicador/periodo repetida en el archivo **o ya presente** se rechaza (no hay upsert; decisión abierta 7). Éxito: `201 {"insertadas": n}`.

## Detalles de implementación fuera del contrato aceptado

La versión aceptada fija las formas y reglas descritas en este documento y en el OpenAPI. Los puntos siguientes no reabren ese contrato: requieren acuerdo antes de implementar una variación o cuando el trabajo dependiente necesite precisar un detalle todavía no fijado. No cambiar una regla aceptada sin registrar impacto y revisión del equipo.

1. **Forma de lectura**: observaciones planas con `unidad`, `universo` y `nota` (propuesto, compatible con `ObservacionRead`) frente a anidar el indicador. Afecta a las vistas de detalle, comparación y fichas.
2. **Fila ausente**: omitirla en el detalle y `null` en `a`/`b` (propuesto) frente a materializar `SIN_DATO`; y `404 PERIODO_NOT_FOUND` frente a `200` vacío para un periodo inexistente.
3. **Campo `nota`** (fundamento de estados no disponibles, regla 3 de DEFINICION): confirmar que existe, si es obligatoria fuera de `DISPONIBLE` y, si debe importarse por CSV, aprobar el cambio de los ocho encabezados. Depende de la revisión y aceptación de los datos.
4. **Métodos y CORS**: resuelto en T09: `PATCH` y `DELETE` se mantienen y CORS los admite. Y `expose_headers` para `Content-Disposition` si front y API quedan en orígenes distintos.
5. **Formato de listas**: `{"localidades"}` / `{"fuentes"}` (propuesto, sin cambiar el cliente actual) frente a `{"items"}` o arreglo plano; cualquier cambio exige actualizar `extraerLocalidades`/`extraerFuentes` y el YAML en el mismo acuerdo.
6. **Fichas por `GET`** con las mismas consultas que la lectura (propuesto) frente a `POST` con cuerpo; y rutas finales.
7. **Importación y administración** (T09 implementó valores provisionales: 2 MiB, 20 000 filas, BOM tolerado, 100 errores, duplicados existentes rechazados sin upsert, códigos por fila; **pendiente de acuerdo del equipo**, y el CSV solo puede importar `DISPONIBLE` porque no trae `nota`); si `POST /admin/indicadores` debe existir (el alcance son tres indicadores); y si CVEGEO debe validar el prefijo municipal `11007`, que hoy no se valida y depende de confirmar los datos oficiales.
8. **`fecha_consulta`**: pasar de `str` libre a fecha ISO `AAAA-MM-DD` sin hora (propuesto) requiere cambiar el esquema; el modelo actual acepta cualquier cadena.
9. **Documentación interactiva** (`/docs`, `/redoc`, `/openapi.json`) en producción: hoy siempre activa.

## Ejemplos

Los ejemplos del YAML son ficticios: claves `1100790xx`, fuente `FUENTE_EJEMPLO`, valores como `1111`; no son datos del INEGI ni acreditan existencia de localidades. Los datos de prueba permanecen en `tests/`; no se cargan al runtime.
