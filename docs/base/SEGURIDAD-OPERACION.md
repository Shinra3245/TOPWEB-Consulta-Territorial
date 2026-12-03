# Límites de cuerpo, documentación interactiva y limitación de tasa

Estado: 3 de diciembre de 2026 (T20). Atiende los hallazgos 3 y 4 de [AUDITORIA-T12](AUDITORIA-T12.md). No elige proveedor ni despliega.

## 1. Límite del cuerpo (implementado, configurable)

`backend/app/core/limites.py` (middleware ASGI) corta cualquier solicitud HTTP cuyo cuerpo supere `TOPWEB_MAX_BODY_BYTES` (**1 MiB** por omisión; mínimo 1 KiB; un valor no numérico vuelve al 1 MiB).

- **Por streaming**: cuenta los bytes que realmente llegan. `Content-Length` solo sirve para rechazar antes; un valor falso o `Transfer-Encoding: chunked` no evita el tope. Al excederlo se deja de leer y se responde `413 {"error": "PAYLOAD_TOO_LARGE", ...}`.
- **Va antes de la autenticación**: FastAPI lee el cuerpo antes de resolver permisos, así que una solicitud sin credenciales con un cuerpo enorme también recibe 413 (y no consume memoria).
- **CORS**: el middleware está por dentro del CORS, de modo que el 413 de un origen permitido lleva sus cabeceras `Access-Control-*` y el de un origen ajeno no.
- **Importación CSV**: conserva su propio límite en streaming (`FILE_TOO_LARGE`, 2 MiB). Las reglas CSV siguen **provisionales, pendientes de acuerdo del equipo y no aceptadas**; este cambio no las modifica.
- **Contrato**: los ocho `POST`/`PATCH` con cuerpo JSON declaran `413` en `openapi-v1.yaml` y en `app.openapi()` (comprobado por `scripts/verificar_contrato.py`).
- **Cobertura**: `tests/backend/test_limites_t20.py` (Content-Length enorme, chunked, Content-Length que miente con llamada ASGI directa, cuerpo justo en el tope y un byte más, CORS permitido y ajeno, CSV, variable inválida) y una prueba con uvicorn real (curl con 3 MB, con y sin `Transfer-Encoding: chunked`).
- **No cubre**: el tamaño de solicitudes lentas (slowloris), tiempos de espera ni conexiones simultáneas: eso es del servidor/proxy. Un proxy inverso debe fijar también su propio tope y sus tiempos.

## 2. Documentación interactiva (`/docs`, `/redoc`, `/openapi.json`)

`TOPWEB_DOCS`: `auto` (por omisión) las activa salvo con `TOPWEB_ENV=production`; `on` las fuerza; `off` las apaga. Desactivadas, esas rutas responden `404 NOT_FOUND` con el formato de error de la API. `app.openapi()` sigue funcionando, así que `scripts/verificar_contrato.py` y la colección Postman no dependen de la ruta HTTP. El contrato publicado sigue en `docs/contratos/openapi-v1.yaml`. **Riesgo residual:** con `TOPWEB_DOCS=on` en un entorno expuesto, el esquema de la API es público.

## 3. Limitación de tasa: NO implementada en la aplicación (a propósito)

No se añadió un limitador en memoria porque sería engañoso: cada proceso cuenta por separado, de modo que con `uvicorn --workers N`, varias réplicas o reinicios el límite real se multiplica por N o se pierde, y detrás de un proxy `request.client` es la IP del proxy (confiar en `X-Forwarded-For` solo es seguro si lo fija el proxy propio). Sin proveedor ni topología elegidos no hay un diseño correcto que declarar.

**Requisito para el despliegue** (pendiente de decisión del equipo): un límite compartido entre procesos/réplicas y con la IP de cliente correcta. Alternativas, con su costo:

| Alternativa | Ventaja | Costo o riesgo |
|---|---|---|
| Proxy inverso o ingress (p. ej. `limit_req` de nginx, equivalentes en Caddy/Traefik) | Corta antes de llegar a Python; sirve para todas las rutas | Depende del proveedor/topología; configurar la IP real del cliente |
| Servicio de borde o WAF del proveedor | Sin código; escala | Depende del proveedor elegido; costo |
| Almacén compartido (Redis u otro) con ventana fija o cubeta de fichas | Correcto con varios procesos; permite límites por UID autenticado | Añade un servicio; hay que decidir fallo abierto o cerrado |
| Contador en PostgreSQL (`INSERT … ON CONFLICT`) | Sin servicio nuevo | Una escritura por solicitud: puede convertirse en el cuello de botella o en un vector de denegación sobre la propia base |

El inicio de sesión lo hace Firebase (la API no recibe contraseñas), así que los intentos de contraseña no pasan por esta API; los límites de Firebase **no se probaron** aquí. Los endpoints de lectura y fichas PDF (el PDF es el más costoso: ~40 por segundo medidos en [ENSAYO-T13](ENSAYO-T13.md)) y las escrituras administrativas son los candidatos a limitar. Hasta decidirlo, la API no tiene protección propia contra ráfagas ni abuso de un usuario autenticado.

## 4. No probado

Un proxy inverso real, despliegue, HTTPS, Firebase real, conexiones lentas, cargas con muchos clientes enviando cuerpos grandes a la vez (el ensayo T13 no incluye solicitudes rechazadas).
