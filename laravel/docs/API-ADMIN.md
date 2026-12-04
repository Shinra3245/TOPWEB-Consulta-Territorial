# API administrativa Laravel (`/api/v1/admin`)

Altas, modificaciones y bajas de localidades, indicadores, fuentes y observaciones, según el [contrato](../../docs/contratos/API-v1.md) y el backend FastAPI previo (`backend/app/api/v1/admin.py`, `backend/app/schemas/admin.py`). **No incluye** la importación CSV (`POST /admin/importaciones/observaciones`) ni pantallas.

Código: `app/Http/Controllers/Api/AdminController.php`, `app/Http/Api/EntradaAdmin.php`, rutas en `routes/api.php`.

## Rutas (todas con `firebase` + `rol:administrador`)

| Método y ruta | Éxito | Errores |
|---|---|---|
| `POST /admin/localidades` | 201 `Localidad` | 400, 401, 403, 409, 413, 422 |
| `PATCH`/`DELETE /admin/localidades/{cvegeo}` | 200 / 204 | 404; `DELETE` con observaciones → 409 |
| `POST /admin/indicadores` | 201 `Indicador` | ídem |
| `PATCH`/`DELETE /admin/indicadores/{clave}` | 200 / 204 | ídem |
| `POST /admin/fuentes` | 201 `Fuente` | ídem |
| `PATCH`/`DELETE /admin/fuentes/{codigo}` | 200 / 204 | ídem |
| `POST /admin/observaciones` | 201 `ObservacionAdmin` (lectura + `localidad`) | duplicado → 409; referencia inexistente → 422 |
| `PATCH`/`DELETE /admin/observaciones/{cvegeo}/{indicador}/{periodo}` | 200 / 204 | 404 |

## Reglas

- **Orden de control**: el token (401) y el rol leído de PostgreSQL (403) se verifican **antes** de leer el cuerpo. Sin identidad, un cuerpo malformado o de más de 1 MiB responde 401/403. Un rol dentro del token no cuenta.
- **Cuerpo**: más de 1 MiB → 413 `PAYLOAD_TOO_LARGE`; JSON inválido (incluido UTF-8 inválido) → 400 `BAD_REQUEST`; algo que no sea objeto o un campo desconocido → 422 `VALIDATION_ERROR` con `details` `[{loc, msg, type}]`.
- **Textos**: se recortan los espacios de los extremos; 1..n caracteres; sin NUL. Límites: `nombre` 200, `municipio` 100, `clave` 50, `descripcion` y `universo` 10 000, `unidad` 100, `codigo` 50, `institucion` 200, `titulo` 255, `enlace` 2 000, `edicion` 100, `nota` 10 000 (sin recortar; vacía → null). Son los máximos que [FICHAS-PDF.md](FICHAS-PDF.md) prueba sin pérdida.
- **Dominio**: CVEGEO de nueve dígitos (el prefijo `11007` sigue sin exigirse, decisión abierta del contrato); coordenadas numéricas finitas, en rango y siempre en par; `fecha_consulta` ISO `AAAA-MM-DD` real y no futura; `periodo` entero 1900–2100; `valor` entero estricto (`"5"`, `1.5`, `true` → 422; mayor que bigint → 422, sin redondeo); `DISPONIBLE` exige `valor ≥ 0` (cero es dato); otro estado exige `valor` null y `nota`. Para cambiar `estado` hay que mandar también `valor`. `unidad` en la observación, si viene, debe coincidir con la del indicador. La clave natural no se modifica (enviarla en `PATCH` → 422). `PATCH` vacío → 422.
- **Integridad y concurrencia**: cada operación es una transacción. Antes de modificar o borrar se bloquea la fila (`FOR UPDATE`). Las restricciones UNIQUE, FK `RESTRICT` y CHECK de PostgreSQL siguen siendo la última barrera. Si otra solicitud gana entre la comprobación y la escritura: UNIQUE/FK → 409; otro CHECK o dato no representable → 422; otro fallo de base → 503. Los errores **no** incluyen SQL, parámetros ni datos de conexión; solo se registra el SQLSTATE.

## Pruebas

`tests/Postgres/ApiAdminTest.php` (PostgreSQL desechable, tokens simulados), más ajustes en `ArranqueTest` y `AutenticacionTest`. Cubren:

- las 12 operaciones contra 401 (sin token, audiencia ajena, token vencido), 403 (UID sin registro, rol consulta, rol falso dentro del token), sin cambios en la base;
- operaciones completas y límites exactos (n acepta, n+1 rechaza);
- duplicados y referencias (409);
- carreras simuladas: inserción concurrente antes del INSERT, observación concurrente antes del DELETE → 409 sin SQL en la respuesta;
- 400/405/413/422;
- regresión: las escrituras se ven en la lectura y las dos fichas PDF conservan completos los textos máximos.

`docker compose --profile pruebas run --rm --build pruebas`: **OK, 197 pruebas, 10 076 aserciones**.

## Límites

- No hay importación CSV ni pantallas.
- La carrera real entre procesos no se prueba con dos conexiones simultáneas. Se simula con eventos del modelo que escriben entre la comprobación y la escritura; la barrera es la misma restricción de PostgreSQL.
- `POST /admin/indicadores` existe como en el backend previo; si el catálogo debe limitarse a tres indicadores sigue siendo una decisión abierta del contrato.
- No hay auditoría de quién cambió qué, ni control optimista de versiones: dos `PATCH` sucesivos se aplican en orden, y gana el último.
- Las coordenadas se guardan con 7 decimales (`numeric(10,7)`); se redondea lo que exceda.
