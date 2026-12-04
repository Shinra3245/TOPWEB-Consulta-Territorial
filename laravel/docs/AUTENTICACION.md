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
   - `sub` cadena de 1 a 128 caracteres;
   - **`email_verified` exactamente `true`** (booleano JSON). Falso, ausente, `"true"`, `1`, `null` o cualquier otro tipo → `403 EMAIL_NOT_VERIFIED`, **antes** de consultar la base. Aplica a toda ruta protegida y también a cuentas ya registradas (incluidos administradores): quienes no hayan verificado su correo deberán hacerlo; su rol no cambia.
3. El usuario se busca por `firebase_uid` en `usuarios` (PostgreSQL). **El rol solo sale de esa tabla**: los claims personalizados del token (`rol`, `admin`…) se ignoran y el cliente nunca elige ni envía su rol.
4. `GET /api/v1/perfil` (`PerfilController@mostrar`) devuelve `{ uid, nombre, correo, rol }` con `Cache-Control: no-store, private`.
5. `rol:administrador` (`ExigirRol`) exige un rol de servidor; si se usa sin `firebase` antes, niega.

Certificados: `ProveedorCertificadosGoogle` descarga las claves **públicas** de `securetoken@system.gserviceaccount.com` y las cachea según `Cache-Control: max-age`. No usa cuentas de servicio, credenciales ni servicios de ATLAS.

## Registro público con correo verificado

Apagado por omisión: `FIREBASE_REGISTRO_PUBLICO=false`. Activarlo es una decisión de despliegue (y requiere habilitar el proveedor *Email/Password* en Firebase).

- **Cliente (`/acceso`, `public/js/acceso.js`)**: el enlace «Crear cuenta de consulta» solo aparece con el registro activo y nace deshabilitado hasta que el SDK se inicializa. Pide correo, contraseña (≥ 8) y confirmación; los campos no tienen `name`, el formulario es `method="post"` y nunca se envía al servidor de Laravel. Usa `createUserWithEmailAndPassword` y `sendEmailVerification` de Firebase y muestra un panel de espera con:
  - «Ya verifiqué mi correo»: `user.reload()`; si `emailVerified` sigue en falso, avisa y no llama a la API. Si es verdadero, `getIdToken(true)` (token nuevo con el claim) y consulta el perfil;
  - «Reenviar»: `sendEmailVerification` con espera de 60 s (también tras `auth/too-many-requests`);
  - «Cerrar sesión»: `signOut` y limpieza de estado y contraseñas.
  La bandera `emailVerified` del cliente **solo decide qué se muestra**; si el servidor responde `EMAIL_NOT_VERIFIED`, se vuelve al panel de espera.
- **Alta explícita (`POST /api/v1/registro`, `RegistroController`)**: middleware `firebase:registro` (token válido + `email_verified === true`, sin exigir fila previa). Se llama solo cuando el perfil responde `403 FORBIDDEN` a una cuenta verificada. UID, correo y nombre salen **solo del token**; el cuerpo se ignora. Un único `INSERT … ON CONFLICT DO NOTHING` con rol fijo `consulta`:
  - `201` `{uid, nombre, correo, rol: "consulta", creado: true}` si se creó;
  - `200` con `creado: false` si el UID ya existía: **no cambia nombre ni rol** (un administrador sigue siéndolo; no hay escalamiento ni degradación);
  - `409 EMAIL_IN_USE` si el correo (sin distinguir mayúsculas) pertenece a otro UID: no se fusionan cuentas;
  - `422 EMAIL_INVALID` si el token no trae un correo válido (vacío, ausente, no cadena o mal formado);
  - `403 REGISTRATION_DISABLED` con el registro apagado; `401`/`403 EMAIL_NOT_VERIFIED`/`503` como el resto de la API. Solo `POST` (`GET` → 405).
  - `403 PROVIDER_NOT_ALLOWED` si `firebase.sign_in_provider` no es exactamente `"password"`.
  **Decisión sobre proveedores:** el alta pública es solo la del formulario de correo y contraseña. Un token de Google, teléfono, anónimo o personalizado se rechaza aunque traiga `email_verified: true`: así se evita que habilitar otro proveedor en Firebase abra el alta sin decidirlo. Las cuentas de otros proveedores que **ya** están en `usuarios` siguen accediendo con su rol (solo se les exige `email_verified`), y pueden provisionarse de forma administrativa.
  Concurrencia: dos altas simultáneas del mismo UID dejan una sola fila (la perdedora lee la ganadora). No se guardan contraseñas ni tokens; no se usa el registro de contraseñas de Laravel.

## CSP aplicada por ruta

`App\Http\Middleware\EncabezadosSeguridad` mantiene la política mínima:
- En `/`, `/consulta`, `/salud`, `/salud/bd` y `/api/*`: `default-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'`.
- Únicamente en `/acceso`: agrega `script-src 'self' https://www.gstatic.com; connect-src 'self' https://identitytoolkit.googleapis.com https://securetoken.googleapis.com` para permitir el SDK modular de Firebase Auth y sus llamadas de autenticación/refresco sin `'unsafe-inline'`, sin `'unsafe-eval'`, sin comodines y sin abrir Firestore ni servicios de ATLAS.

## Respuestas HTTP

| Caso | HTTP | `error` |
| --- | --- | --- |
| Sin encabezado | 401 | `AUTH_REQUIRED` (+ `WWW-Authenticate: Bearer`) |
| Formato distinto de `Bearer <token>`; firma, `aud`, `iss`, tiempos o `sub` inválidos | 401 | `AUTH_INVALID` |
| Token válido sin `email_verified === true` | 403 | `EMAIL_NOT_VERIFIED` |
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

- `tests/Feature/AutenticacionTest.php` (registro): `email_verified` falso, ausente, cadena, entero, `null` y lista → 403 antes de la base; modo `firebase:registro` sin fila previa.
- `tests/Postgres/RegistroPostgresTest.php`: alta nueva con rol `consulta` ignorando cuerpo y claims de rol, idempotencia, administrador conserva rol, 409 por correo de otro UID, 422/403 sin escritura, 401, 405, registro apagado, cuenta existente sin verificar bloqueada sin cambio de rol y carrera simulada con `ON CONFLICT`.
- `tests/js/registro/ejecutar.mjs`: Chrome headless sobre el HTML real de `/acceso` con SDK de Firebase y API **simulados** (9 casos: alta, espera, reenvío con espera, verificación con token forzado, alta POST sin cuerpo, 409, contraseñas distintas, cuenta existente sin verificar, servidor que rechaza aunque el cliente diga verificado, cierre de sesión y ausencia de credenciales en URL/almacenamiento).

## Límites

- **No validado con Firebase real**: no se ejecutó un inicio de sesión contra un proyecto Firebase real ni la descarga real de certificados de Google (probado con SDK/tokens simulados y `Http::fake`).
- **No se afirma `403` sobre escritura administrativa productiva real**: todavía no existen endpoints productivos de administración ni escritura; el `403` de escritura solo se probó en rutas de prueba (`/_prueba/*`).
- **Registro público**: implementado y apagado por omisión. **No se envió ningún correo real** ni se creó ninguna cuenta en Firebase: todo se probó con SDK y tokens simulados. Falta probarlo con el proyecto real (proveedor Email/Password, plantilla y dominio del correo de verificación, dominios autorizados) antes de activarlo. `/register` de Laravel sigue sin existir.
- **Cuentas existentes**: al desplegar este cambio, toda cuenta cuyo token no tenga `email_verified: true` queda bloqueada con `EMAIL_NOT_VERIFIED` hasta verificar su correo (su rol no cambia). Conviene avisar y comprobar el estado de las cuentas en Firebase antes del despliegue.
