# API de lectura `/api/v1` en Laravel

Estado: **implementada y probada en PostgreSQL 17 desechable con el dataset T02 y tokens Firebase simulados**. No probada con Firebase real ni en despliegue. Rutas en `routes/api.php` (grupo `api`: sin sesión, cookies ni CSRF); controlador `App\Http\Controllers\Api\ConsultaController`.

| Ruta | Respuesta |
| --- | --- |
| `GET /api/v1/localidades?q=` | `{"localidades": [...]}`, orden por nombre (sin acentos/mayúsculas) y CVEGEO; `q` 1–100 busca en nombre (sin acentos ni mayúsculas) o CVEGEO |
| `GET /api/v1/localidades/{cvegeo}?periodo=` | `{periodo, localidad, observaciones, fuentes}`; solo filas existentes; `fuentes` = las citadas |
| `GET /api/v1/fuentes` | `{"fuentes": [...]}` por código |
| `GET /api/v1/indicadores` | `{"indicadores": [...]}` por clave |
| `GET /api/v1/comparaciones?localidad_a=&localidad_b=&periodo=` | `{periodo, localidad_a, localidad_b, indicadores: [{indicador, a, b}], fuentes}`; `a`/`b` = `null` si no hay fila |

Todas exigen `firebase` + `rol:consulta,administrador` (rol leído de PostgreSQL). La identidad se valida antes que los parámetros: sin token siempre 401.

## Reglas respetadas

- Observación: `indicador, unidad, periodo, valor, estado, fuente, universo, nota`; unidad y universo copiados del indicador.
- `0` con `DISPONIBLE` se devuelve como `0`; estados no disponibles devuelven `valor: null` con su `nota`; una fila ausente **no** se convierte en `SIN_DATO` (se omite en detalle, `null` en comparación).
- Periodo explícito y obligatorio (1900–2100, entero estricto); sin «último disponible». Periodo sin observaciones → `404 PERIODO_NOT_FOUND`.
- CVEGEO texto `^[0-9]{9}$`; coordenadas como par de números o par de `null`.
- Comparación: A ≠ B (`400 INVALID_COMPARISON`); mismo indicador y periodo; sin porcentajes, diferencias, ganador ni riesgo.
- Errores `{error, message, details?}`: `401 AUTH_REQUIRED/AUTH_INVALID`, `403 FORBIDDEN`, `404 NOT_FOUND/PERIODO_NOT_FOUND`, `405 METHOD_NOT_ALLOWED`, `422 VALIDATION_ERROR`, `500 INTERNAL_ERROR` (sin trazas fuera de depuración), `503` de identidad/BD.

## Compatibilidad con el contrato y la API FastAPI previa

Formas, nombres y orden de campos replican `backend/app/schemas/consulta.py`, `localidad.py`, `fuente.py` y `repositories/consulta.py`; las pruebas fijan las claves exactas. Diferencias justificadas:

1. **`details` de 422**: lista `{loc, msg}` generada por Laravel, no el formato de errores de Pydantic (`type`, `input`, `ctx`). El contrato solo exige que `details` describa los errores.
2. **Búsqueda sin acentos**: transliteración ASCII de Laravel (`Str::ascii`) en lugar de NFKD + `casefold`; coincide para el español del dataset, puede diferir en caracteres exóticos.
3. **Salud**: Laravel expone `/salud` y `/salud/bd` (base previa); `/api/v1/health` y `/ready` no se replican en esta tarea.
4. Sin `/docs`/`openapi.json` generados; el contrato formal sigue siendo `docs/contratos/openapi-v1.yaml`.
5. Fichas PDF y administración (`/admin/*`, CSV) **no** están implementadas aquí.

## Evidencia (3 de diciembre de 2026)

`docker compose --profile pruebas run --rm --build pruebas`: **OK, 154 pruebas, 675 aserciones** (incluye `tests/Postgres/ApiConsultaTest.php`). Local sin PostgreSQL: 112 OK, 42 omitidas.

- 401 (sin token y token ajeno), 403 (UID sin registro) y 200 para `consulta` y `administrador` en las cinco rutas.
- 20 localidades con orden y coordenadas exactas; búsqueda `CÉLAYA` y por CVEGEO; `q` vacío/largo/arreglo → 422.
- 2 fuentes (fecha `2026-11-23`), 3 indicadores con universo literal.
- Detalle de Celaya 2020: 3 observaciones, `POBTOT` 378143 `persona`, solo la fuente citada.
- 422 por CVEGEO/periodo inválidos o ausentes; 404 localidad, periodo, ruta; 405.
- Cero devuelto como 0; fila borrada omitida en detalle y `null` en comparación; `RESERVADO` con `valor: null` y nota.
- Comparación sin campos derivados; A=B → 400; sin cookies de sesión.

## Límites

- Sin Firebase real; sin despliegue; sin caché HTTP.
- La búsqueda filtra en memoria (20 localidades), igual que la versión previa; no escala a catálogos grandes.
