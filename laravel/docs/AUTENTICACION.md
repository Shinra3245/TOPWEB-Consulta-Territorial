# Autenticación Firebase, pantalla de acceso y perfil en Laravel

Estado: **flujo de acceso Blade (`/acceso`), endpoint de perfil (`/api/v1/perfil`), middleware `firebase`/`rol` y verificación RS256 implementados y probados únicamente con SDK/tokens Firebase simulados y PostgreSQL desechable**. No se ha validado con un proyecto Firebase real, cuentas humanas ni endpoints productivos de escritura administrativa.

## Mecanismo de sesión elegido (Bearer explícito, sin cookies de autenticación)

- La pantalla pública `GET /acceso` inicia sesión contra Firebase Authentication en el navegador usando únicamente la configuración **pública** del proyecto web (`FIREBASE_API_KEY`, `FIREBASE_AUTH_DOMAIN`, `FIREBASE_PROJECT_ID`, `FIREBASE_APP_ID`).
- **Diseño fail-closed del formulario:** en el HTML renderizado por servidor, los campos no llevan atributos `name` (no pueden serializarse en query strings ni cuerpos nativos), el formulario declara `method="post"` y todos los controles nacen `disabled` con aviso `<noscript>`. Solo se habilitan en el navegador después de cargar e inicializar el SDK de Firebase; si JavaScript está deshabilitado, el SDK es bloqueado o falla la inicialización, los controles permanecen deshabilitados y nunca se exponen credenciales en la URL ni en logs.
- **Persistencia explícita (sin IndexedDB/local):** el cliente inicializa Firebase Auth con `initializeAuth(app, { persistence: [browserSessionPersistence, inMemoryPersistence] })` en lugar de `getAuth(app)` para evitar la persistencia local por defecto (IndexedDB/`localStorage`), permitiendo elegir entre sesión de pestaña o solo memoria. No se registran ni imprimen contraseñas ni tokens.
- Cada petición protegida al servidor (actualmente `GET /api/v1/perfil`, registrada en `routes/api.php` fuera del grupo `web`) envía `Authorization: Bearer <ID token>` con `credentials: 'omit'` y `cache: 'no-store'`.
- **Por qué no se mezclan cookies de sesión:** al usar `Authorization: Bearer` stateless sobre `routes/api.php`, las rutas protegidas no dependen de cookies de sesión ni requieren CSRF de formularios web; si en el futuro se adoptara autenticación por cookies, deberá activarse CSRF de forma explícita antes de habilitarla.
- **Limpieza al salir o cambiar de cuenta:** al cerrar sesión o detectar un cambio de usuario en `onAuthStateChanged`, `public/js/acceso.js` cancela cualquier petición en curso (`AbortController`), incrementa un contador de secuencia para descartar respuestas tardías, limpia el DOM del perfil y vacía el campo de contraseña para evitar fuga de datos entre sesiones.

## Verificación en servidor y resolución de rol

1. `firebase` (`App\Http\Middleware\AutenticarFirebase`) exige `Authorization: Bearer <ID token>`.
2. `App\Auth\VerificadorTokenFirebase` verifica, sin dependencias externas (OpenSSL):
   - cabecera `alg = RS256` y `kid` presente en los certificados públicos;
   - firma RS256 contra el certificado X.509 de ese `kid`;
   - `aud` = `FIREBASE_PROJECT_ID`; `iss` = `https://securetoken.google.com/<proyecto>`;
   - `exp` futuro; `iat` y `auth_time` no futuros; los tres numéricos (no texto ni booleanos);
   - `sub` cadena de 1 a 128 caracteres.
3. El usuario se busca por `firebase_uid` en `usuarios` (PostgreSQL). **El rol solo sale de esa tabla**: los claims personalizados del token (`rol`, `admin`…) se ignoran y el cliente nunca elige ni envía su rol.
4. `GET /api/v1/perfil` (`PerfilController@mostrar`) devuelve `{ uid, nombre, correo, rol }` con `Cache-Control: no-store, private`.
5. `rol:administrador` (`ExigirRol`) exige un rol de servidor; si se usa sin `firebase` antes, niega.

Certificados: `ProveedorCertificadosGoogle` descarga las claves **públicas** de `securetoken@system.gserviceaccount.com` y las cachea según `Cache-Control: max-age`. No usa cuentas de servicio, credenciales ni servicios de ATLAS.

## CSP aplicada por ruta

`App\Http\Middleware\EncabezadosSeguridad` mantiene la política mínima:
- En `/`, `/consulta`, `/salud`, `/salud/bd` y `/api/*`: `default-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'`.
- Únicamente en `/acceso`: agrega `script-src 'self' https://www.gstatic.com; connect-src 'self' https://identitytoolkit.googleapis.com https://securetoken.googleapis.com` para permitir el SDK modular de Firebase Auth y sus llamadas de autenticación/refresco sin `'unsafe-inline'`, sin `'unsafe-eval'`, sin comodines y sin abrir Firestore ni servicios de ATLAS.

## Respuestas HTTP

| Caso | HTTP | `error` |
| --- | --- | --- |
| Sin encabezado | 401 | `AUTH_REQUIRED` (+ `WWW-Authenticate: Bearer`) |
| Formato distinto de `Bearer <token>`; firma, `aud`, `iss`, tiempos o `sub` inválidos | 401 | `AUTH_INVALID` |
| UID válido sin registro en `usuarios` | 403 | `FORBIDDEN` |
| Rol insuficiente | 403 | `FORBIDDEN` |
| Sin `FIREBASE_PROJECT_ID` o certificados inalcanzables | 503 | `AUTH_UNAVAILABLE` |
| Base de datos no disponible | 503 | `DEPENDENCY_UNAVAILABLE` |

## Pruebas

- `tests/Unit/VerificadorTokenFirebaseTest.php`: 20 tokens inválidos y el caso válido que ignora un claim de rol.
- `tests/Feature/AutenticacionTest.php`: 401/503 por middleware, caché y fallo cerrado del proveedor de certificados (`Http::fake`, sin red).
- `tests/Feature/AccesoPerfilTest.php`: render de `/acceso` con y sin configuración pública Firebase, CSP estricta por ruta, ausencia de registro público y 401 en `/api/v1/perfil`.
- `tests/Postgres/AutorizacionTest.php` y `tests/Postgres/PerfilPostgresTest.php`: 403 por UID sin registro, `consulta` y `administrador` en `/api/v1/perfil`, cambio de sesión sin fuga de datos, claim de rol ignorado y cambio de rol en BD efectivo en la siguiente petición (PostgreSQL 17 desechable).
- Navegador headless (Playwright + Google Chrome a `1440 px` y `390 px`): flujo visual sin configuración y flujo simulado (interceptando el módulo SDK de Firebase en Playwright) para inicio de sesión, verificación contra `/api/v1/perfil`, error `403`, cierre de sesión y cambio de cuenta sin fuga de datos.

## Límites

- **No validado con Firebase real**: no se ejecutó un inicio de sesión contra un proyecto Firebase real ni la descarga real de certificados de Google (probado con SDK/tokens simulados y `Http::fake`).
- **No se afirma `403` sobre escritura administrativa productiva real**: todavía no existen endpoints productivos de administración ni escritura; el `403` de escritura solo se probó en rutas de prueba (`/_prueba/*`).
- **Alta controlada de cuentas**: no existe registro público (`/register` responde 404); la provisión administrativa de usuarios en `usuarios` sigue pendiente de un módulo dedicado.
