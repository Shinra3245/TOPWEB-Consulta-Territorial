# API administrativa Laravel (`/api/v1/admin`)

Altas, modificaciones y bajas de localidades, indicadores, fuentes y observaciones, según el [contrato](../../docs/contratos/API-v1.md) y el backend FastAPI previo (`backend/app/api/v1/admin.py`, `backend/app/schemas/admin.py`). La importación CSV (`POST /admin/importaciones/observaciones`) se documenta en [IMPORTACION-CSV.md](IMPORTACION-CSV.md). No incluye pantallas.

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

- **Orden de control**:
  1. **Límite de cuerpo**, en todas las rutas y antes de la autenticación: 413/411. No revela nada del usuario.
  2. Token (401) y rol leído de PostgreSQL (403).
  3. Validación del contenido.

  Sin identidad, un cuerpo malformado responde 401. Un rol dentro del token no cuenta.
- **Límite de cuerpo (1 MiB)**, en dos capas:
  1. **Apache** (`docker/apache.conf`), con mod_rewrite antes de invocar PHP y sin leer el cuerpo:
     - `Content-Length` > 1 048 576 o no numérico → 413 `PAYLOAD_TOO_LARGE`;
     - cualquier `Transfer-Encoding` (chunked) → 411 `LENGTH_REQUIRED`.

     Ambas respuestas son JSON (`ErrorDocument`), `nosniff`, sin trazas. `LimitRequestBody 1048576` queda como tope extra.
     Se comprobó que **`LimitRequestBody` sola no basta**: mod_php seguía ejecutando Laravel tras el 413 y, con chunked, recibía el cuerpo truncado.
     Un `Content-Length` sintácticamente inválido lo rechaza Apache con 400. Si se declara un `Content-Length` menor que los bytes enviados, Apache lee solo lo declarado y trata el resto como otra solicitud.
  2. **Laravel** (`LimitarCuerpo`, primero en la pila global): los middleware globales `TrimStrings` y `ConvertEmptyStringsToNull` decodifican el JSON antes de la autenticación, así que el límite tiene que ir antes que ellos. Esta capa repite el 411/413 por cabeceras y, sin `Content-Length`, lee como máximo 1 MiB + 1 de `php://input`. Cubre ejecuciones sin Apache (`php artisan serve`, pruebas). **No es streaming garantizado**: la SAPI de PHP puede almacenar el cuerpo que ya recibió. La garantía de memoria la da Apache.
  3. `EntradaAdmin::cuerpo` vuelve a comprobar el tamaño.

  **Dependencia**: la protección efectiva requiere esta configuración de Apache (o un proxy equivalente delante). Otro servidor o proxy debe replicar el límite y el rechazo de chunked.
  **CORS**: Laravel no publica configuración CORS y la aplicación se sirve en el mismo origen. Las respuestas 411/413 de Apache no llevan cabeceras CORS; un cliente de otro origen las vería como error de red.
- **Cuerpo**: JSON inválido (incluido UTF-8 inválido) → 400 `BAD_REQUEST`; algo que no sea objeto o un campo desconocido → 422 `VALIDATION_ERROR` con `details` `[{loc, msg, type}]`.
- **Textos**: se recortan los espacios de los extremos; 1..n caracteres; sin NUL. Límites: `nombre` 200, `municipio` 100, `clave` 50, `descripcion` y `universo` 10 000, `unidad` 100, `codigo` 50, `institucion` 200, `titulo` 255, `enlace` 2 000, `edicion` 100, `nota` 10 000 (sin recortar; vacía → null). Son los máximos que [FICHAS-PDF.md](FICHAS-PDF.md) prueba sin pérdida.
- **Dominio**: CVEGEO de nueve dígitos (el prefijo `11007` sigue sin exigirse, decisión abierta del contrato); coordenadas numéricas finitas, en rango y siempre en par; `fecha_consulta` ISO `AAAA-MM-DD` real y no futura; `periodo` entero 1900–2100; `valor` entero estricto (`"5"`, `1.5`, `true` → 422; mayor que bigint → 422, sin redondeo); `DISPONIBLE` exige `valor ≥ 0` (cero es dato); otro estado exige `valor` null y `nota`. Para cambiar `estado` hay que mandar también `valor`. `unidad` en la observación, si viene, debe coincidir con la del indicador. La clave natural no se modifica (enviarla en `PATCH` → 422). `PATCH` vacío → 422.
- **Claves en ruta** (desde 2026-12-04): las altas de indicador (`clave`) y fuente (`codigo`) solo admiten `[A-Za-z0-9_.-]`; `/`, `%`, `?`, `#`, espacios o no ASCII → 422, porque una clave así no sería alcanzable en `PATCH`/`DELETE` (Apache rechaza `%2F` con 404 HTML). Las claves ya existentes no se revalidan: siguen operables por su ruta codificada.
- **`enlace`**: null o URL absoluta `http://`/`https://` con host y sin espacios; `javascript:`, `data:`, `ftp:` o texto libre → 422 (alta y `PATCH`). Los enlaces guardados antes no se reescriben; la UI y el PDF los muestran siempre como texto, nunca como `href`.
- **Enteros grandes**: `valor` se conserva exacto hasta 9 223 372 036 854 775 807 en JSON, PostgreSQL, lectura y PDF. El cliente web nunca lo convierte a `Number`: lo valida como texto decimal y lo envía como literal exacto con `jsonExacto` (serializador determinista, sin marcadores ni regex sobre el texto; equivale a `JSON.stringify` salvo BigInt). Al leer, `parseJsonExacto` devuelve como BigInt los enteros fuera del rango seguro de JavaScript: usa `context.source` del reviver de `JSON.parse` cuando el navegador lo ofrece (Chrome/Edge 114+, Firefox 135+, Node 21+) y, si no, un analizador JSON estricto propio (`parseJsonExactoManual`) que acepta y rechaza lo mismo que `JSON.parse`, define `__proto__` como dato propio (sin mutar prototipos) y limita el anidamiento a 512 niveles (más → `SyntaxError`, sin desbordar la pila; las respuestas de la API no pasan de 4). Ningún camino devuelve un entero redondeado; decimales y exponentes siguen siendo `Number`, como en el contrato.
- **Claves JSON duplicadas**: el cuerpo se decodifica con `json_decode` de PHP, que conserva la **última** aparición (`{"localidad":"A","localidad":"B"}` → `B`). RFC 8259 deja ese caso sin definir; no es una vulnerabilidad por sí mismo (el rol y todas las reglas se aplican al valor efectivo), pero un intermediario que lea la primera aparición vería otro dato. No se rechaza todavía: hacerlo de forma robusta exige un analizador JSON propio o en flujo, con pruebas de anidamiento y escapes (`"\u006c..."` equivale a `"l..."`). Queda como propuesta; `AdminIntegridadTest` fija la semántica actual.
- **Integridad y concurrencia**: cada operación es una transacción. Antes de modificar o borrar se bloquea la fila (`FOR UPDATE`). Las restricciones UNIQUE, FK `RESTRICT` y CHECK de PostgreSQL siguen siendo la última barrera. Si otra solicitud gana entre la comprobación y la escritura: UNIQUE/FK → 409; otro CHECK o dato no representable → 422; otro fallo de base → 503. Los errores **no** incluyen SQL, parámetros ni datos de conexión; solo se registra el SQLSTATE.

## Pruebas

`tests/Postgres/ApiAdminTest.php` (PostgreSQL desechable, tokens simulados), más ajustes en `ArranqueTest` y `AutenticacionTest`. Cubren:

- las 12 operaciones contra 401 (sin token, audiencia ajena, token vencido), 403 (UID sin registro, rol consulta, rol falso dentro del token), sin cambios en la base;
- operaciones completas y límites exactos (n acepta, n+1 rechaza);
- duplicados y referencias (409);
- carreras simuladas: inserción concurrente antes del INSERT, observación concurrente antes del DELETE → 409 sin SQL en la respuesta;
- 400/405/411/413/422, con el 413/411 antes de la autenticación y sin escrituras;
- regresión: las escrituras se ven en la lectura y las dos fichas PDF conservan completos los textos máximos.

`docker compose --profile pruebas run --rm --build pruebas`: **OK, 200 pruebas, 10 162 aserciones**.

Imagen real Apache + mod_php: `sh docker/probar-limite-cuerpo.sh`, sin base ni credenciales. Resultado:

- 1 MiB exacto llega a Laravel (401 sin token).
- Responden 413 con **0 bytes subidos** (Apache responde antes de leer el cuerpo): 1 MiB + 1, 50 MB por POST y por PATCH, y `Content-Length` declarado de 999 999 999.
- Chunked pequeño y chunked de 50 MB → 411, también con 0 bytes subidos en el caso grande.
- Una sola respuesta JSON y ningún registro de PHP para las solicitudes rechazadas.
- Memoria del contenedor: unos 35 MiB.

## Límites

- No hay pantallas. La importación CSV tiene su propio límite por ruta (2 MiB + 16 KiB), descrito en [IMPORTACION-CSV.md](IMPORTACION-CSV.md).
- Se rechaza todo `Transfer-Encoding`. Navegadores y `fetch` envían `Content-Length` en cuerpos JSON, pero un cliente que solo use chunked recibirá 411.
- La carrera real entre procesos no se prueba con dos conexiones simultáneas. Se simula con eventos del modelo que escriben entre la comprobación y la escritura; la barrera es la misma restricción de PostgreSQL.
- `POST /admin/indicadores` existe como en el backend previo; si el catálogo debe limitarse a tres indicadores sigue siendo una decisión abierta del contrato.
- No hay auditoría de quién cambió qué, ni control optimista de versiones: dos `PATCH` sucesivos se aplican en orden, y gana el último.
- Las coordenadas se guardan con 7 decimales (`numeric(10,7)`); se redondea lo que exceda.
