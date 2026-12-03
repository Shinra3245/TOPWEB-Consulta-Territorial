# Entornos, variables y Firebase independiente

Documento de preparación del entorno. Describe qué variables existen **hoy** y cuáles se esperan para persistencia, identidad y despliegue. El proyecto Firebase independiente `consulta-territorial-topweb` existe (confirmado por el equipo); este repositorio no lo verifica ni lo usa: no se ha hecho ninguna conexión ni prueba contra él (ni contra Google). No hay base PostgreSQL de despliegue. Ningún valor de este archivo es secreto.

## Variables

Las lee el backend desde el entorno; en desarrollo también desde `backend/.env` (ignorado por Git, nunca se versiona; `load_local_env` no corre con `TOPWEB_ENV=production` y no sobrescribe variables ya definidas).

| Variable | Estado | Desarrollo | Pruebas | Producción |
|---|---|---|---|---|
| `TOPWEB_ENV` | usada | `development` (por omisión) | `test` | `production` (desactiva `.env` local y los orígenes CORS por defecto) |
| `TOPWEB_HOST`, `TOPWEB_PORT` | usadas | `127.0.0.1`, `8018` | igual | los fija el contenedor/plataforma; escuchar en `0.0.0.0` solo dentro del contenedor |
| `TOPWEB_MAX_BODY_BYTES`, `TOPWEB_DOCS` | usadas (T20) | por omisión 1 MiB y `auto` (docs activas) | ídem | `TOPWEB_DOCS=auto` desactiva `/docs`, `/redoc` y `/openapi.json` con `TOPWEB_ENV=production` (salvo `on`); ver [SEGURIDAD-OPERACION](SEGURIDAD-OPERACION.md) |
| `TOPWEB_CORS_ORIGINS` | usada | opcional (se añaden `localhost:5188` y `127.0.0.1:5188`) | opcional | **obligatoria**: origen HTTPS exacto del frontend; `*` se ignora |
| `DATABASE_URL` | usada por Alembic y por `get_current_user` (esquema `postgresql://`; sin ella, 503 `DEPENDENCY_UNAVAILABLE`); `/ready` la sondea (`SELECT 1` y revisión Alembic) | PostgreSQL local o contenedor desechable | BD de pruebas aparte, vacía por corrida | secreto de la plataforma |
| `DATABASE_HOST/PORT/NAME/USER/PASSWORD` | reservadas (persistencia futura) | alternativa a `DATABASE_URL`; decidir una sola forma antes de configurar la BD | ídem | secreto |
| `FIREBASE_PROJECT_ID` | audiencia/emisor esperados al verificar el ID token; sin ella, 503 `AUTH_UNAVAILABLE` | proyecto de desarrollo | emulador o proyecto de pruebas | proyecto de producción (no es secreto, pero sí propio de cada entorno) |
| `FIREBASE_CREDENTIALS_PATH` | reservada; la verificación de ID tokens no la necesita | ruta **fuera del repositorio** a una cuenta de servicio de desarrollo | no usar credenciales reales | secreto montado por la plataforma; preferir identidad de plataforma si existe |
| `VITE_DEV_PORT`, `VITE_API_TARGET` | usadas por `vite.config.js` | `5188`, `http://127.0.0.1:8018` | — | no aplican: en producción el build estático llama a la API por HTTPS |

CORS por método: ver [contrato](../contratos/API-v1.md#cors-por-método). Reglas: un valor distinto por entorno (nunca compartir BD, proyecto Firebase ni credenciales entre desarrollo, pruebas y producción); ningún `.env`, clave o cuenta de servicio en Git ni en logs; no usar variables, usuarios ni servicios de ATLAS. El frontend acepta `VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_AUTH_DOMAIN`, `VITE_FIREBASE_PROJECT_ID` y `VITE_FIREBASE_APP_ID` para una app web autorizada; los valores son configuración pública, pero el proyecto y los dominios deben pertenecer al equipo. En esta rama están vacíos. El cliente limita la sesión al navegador y el servidor debe verificar cada Bearer y determinar roles desde la base de datos.

## Proyecto Firebase independiente (procedimiento a ejecutar por una persona autorizada)

No ejecutado. Requiere una cuenta del equipo y decisión sobre quién es propietario.

1. En la consola de Firebase, crear un proyecto **nuevo** con nombre propio (p. ej. con sufijo de entorno); no reutilizar el proyecto de ATLAS. Anotar el `projectId`.
2. Authentication → método **Correo/contraseña** únicamente. Desactivar el registro público (sin autorregistro): las cuentas se crean a mano en la consola o con la Admin SDK, y su rol se inserta en la tabla de usuarios de PostgreSQL por el procedimiento administrativo controlado. Verificar en la configuración de usuarios que no haya registro abierto, y que no se habiliten proveedores de terceros no necesarios.
3. Registrar una app web para obtener la configuración del cliente; guardarla solo en variables de entorno del frontend.
4. Dominios autorizados: `localhost`/`127.0.0.1` para desarrollo y el dominio real de producción; sin comodines.
5. Cuenta de servicio solo si el backend la necesita para la Admin SDK; la verificación de ID tokens usa las claves públicas del proyecto y exige `projectId` correcto (audiencia/emisor). Si se genera una clave, guardarla fuera del repositorio y con permisos `600`.
6. Crear proyectos separados (o al menos aislamiento claro) para desarrollo y producción; para pruebas automáticas, preferir el emulador o tokens firmados localmente, no cuentas reales.
7. Crear al menos una cuenta `consulta` y una `administrador` de prueba con correos del equipo; documentar el procedimiento, no las contraseñas.

El backend (`app/core/auth.py`) verifica la firma RS256 contra los certificados públicos de Google, `aud` = `FIREBASE_PROJECT_ID`, `iss` = `https://securetoken.google.com/<projectId>`, `exp`, `iat`, `auth_time` y `sub`; busca el UID en PostgreSQL y niega (403) si no existe o el rol no alcanza; no confía en claims personalizados ni en el cliente. Reglas temporales según la documentación oficial de Firebase: `exp` en el futuro, `iat` y `auth_time` en el pasado; los tres son obligatorios, numéricos, finitos y no booleanos. **Estado:** implementado y probado con tokens firmados localmente (Firebase simulado) y con PostgreSQL desechable; **no** probado con tokens reales del proyecto `consulta-territorial-topweb` y **no conectado** a ninguna ruta productiva todavía. Los certificados públicos se descargan de Google con caché según `Cache-Control`; si no se alcanzan, responde 503 `AUTH_UNAVAILABLE`.

## Reproducción del entorno de desarrollo

Comandos y salidas en [VERIFICACION.md](VERIFICACION.md) (registro de comprobaciones). Python: probado con 3.11, 3.12 y 3.14; Node ≥ 22.12.
