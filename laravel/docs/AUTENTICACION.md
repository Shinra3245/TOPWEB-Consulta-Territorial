# Autenticación Firebase y roles en Laravel (tarea 3, base inicial)

Estado: **middleware y servicios implementados y probados solo con tokens simulados y PostgreSQL desechable**. No se ha validado un token de Firebase real ni se protege todavía ninguna ruta productiva.

## Flujo

1. `firebase` (`App\Http\Middleware\AutenticarFirebase`) exige `Authorization: Bearer <ID token>`.
2. `App\Auth\VerificadorTokenFirebase` verifica, sin dependencias externas (OpenSSL):
   - cabecera `alg = RS256` y `kid` presente en los certificados públicos;
   - firma RS256 contra el certificado X.509 de ese `kid`;
   - `aud` = `FIREBASE_PROJECT_ID`; `iss` = `https://securetoken.google.com/<proyecto>`;
   - `exp` futuro; `iat` y `auth_time` no futuros; los tres numéricos (no texto ni booleanos);
   - `sub` cadena de 1 a 128 caracteres.
3. El usuario se busca por `firebase_uid` en `usuarios` (PostgreSQL). **El rol solo sale de esa tabla**: los claims personalizados del token (`rol`, `admin`…) se ignoran.
4. `rol:administrador` (`ExigirRol`) exige un rol de servidor; si se usa sin `firebase` antes, niega.

Certificados: `ProveedorCertificadosGoogle` descarga las claves **públicas** de `securetoken@system.gserviceaccount.com` y las cachea según `Cache-Control: max-age`. No usa cuentas de servicio, credenciales ni servicios de ATLAS.

## Respuestas (mismos códigos que la API FastAPI previa)

| Caso | HTTP | `error` |
| --- | --- | --- |
| Sin encabezado | 401 | `AUTH_REQUIRED` (+ `WWW-Authenticate: Bearer`) |
| Formato distinto de `Bearer <token>`; firma, `aud`, `iss`, tiempos o `sub` inválidos | 401 | `AUTH_INVALID` |
| UID válido sin registro en `usuarios` | 403 | `FORBIDDEN` |
| Rol insuficiente | 403 | `FORBIDDEN` |
| Sin `FIREBASE_PROJECT_ID` o certificados inalcanzables | 503 | `AUTH_UNAVAILABLE` |
| Base de datos no disponible | 503 | `DEPENDENCY_UNAVAILABLE` |

Nunca se registra ni se devuelve el token. Respuestas con `Cache-Control: no-store`.

## Pruebas

- `tests/Unit/VerificadorTokenFirebaseTest.php`: 20 tokens inválidos (aud/iss ajenos, vencido, `exp` = ahora, `iat`/`auth_time` futuros, claims ausentes o con tipo incorrecto, `sub` vacío/largo/numérico, otra clave, `kid` desconocido, `HS256`, `none`, payload alterado, sin firma) y el caso válido que ignora un claim de rol.
- `tests/Feature/AutenticacionTest.php`: 401/503 por middleware, caché y fallo cerrado del proveedor de certificados (`Http::fake`, sin red).
- `tests/Postgres/AutorizacionTest.php`: 403 por UID sin registro, `consulta` lee pero no escribe, claim de rol no eleva privilegios, `administrador` escribe, cambio de rol en BD efectivo en la siguiente petición.

Las rutas protegidas existen **solo dentro de las pruebas** (`/_prueba/*`); una prueba verifica que la aplicación no registra rutas productivas con `firebase`. Los tokens se firman con un par RSA efímero generado en memoria (`tests/Support/FirebaseSimulado.php`).

Evidencia (3 de diciembre de 2026): `docker compose --profile pruebas run --rm --build pruebas` → **OK, 62 pruebas, 170 aserciones** en PostgreSQL 17 desechable; local sin PostgreSQL: 48 OK, 14 omitidas.

## Límites

- **No validado con Firebase real**: no hay un token real disponible sin capturar sesiones o claves del usuario, y no se intentó. Tampoco se ejercitó la descarga real de certificados (probada con `Http::fake`).
- **403 sobre escritura productiva real** se verificará cuando existan las rutas de administración; hoy solo se prueba con rutas de prueba.
- Rutas futuras con Bearer deben ir fuera del grupo `web` (o excluir CSRF de forma explícita) para no mezclar sesión/cookies con el flujo Bearer; si se adoptan cookies, se aplicará CSRF.
- Alta de usuarios: procedimiento administrativo aún no implementado; no hay autorregistro.
