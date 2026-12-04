# Revisión de integración local

Base combinada: PR #45 `c048385`, PR #47 `5146c15` y PR #48 `5ba8b25`; los commits originales se conservan como ancestros del merge. `firebase-sesion.js` contiene una sola función `validarRutaApi`, aplicada a las cuatro llamadas; se conservan las pruebas de ambas ramas.

## Resultados

- `DB_PASSWORD=<valor-local> APP_KEY=<clave-local> docker compose -p ct-integration-review --profile pruebas run --rm --build pruebas`, ejecutado desde `laravel/`: 214 pruebas y 10 295 aserciones, PostgreSQL 17 efímero en tmpfs; incluye `ImportacionCsvTest` con archivos CSV reales multipart mediante el cliente de pruebas de Laravel, inserción, errores y reversión. Tokens simulados, sin servicio remoto ni tráfico HTTP real a través de Apache para esos casos.
- `node --test infra/tests/redirecciones.test.mjs` y `node --test laravel/tests/js/redirecciones.test.mjs`: pasan las pruebas locales de redirecciones y las cuatro funciones.
- Navegador integrado Orca sobre servidores HTTP loopback: para las cuatro funciones, las 20 combinaciones de respuestas 301/302/303/307/308 rechazaron la redirección; el segundo origen recibió cero Bearer sintéticos y cuatro URLs externas se rechazaron antes de pedir el token. Se ejecutó JavaScript del archivo integrado; no se probó inicio de sesión ni datos reales.
- Wrangler 4.169.1 y workerd local: la bandera `fetch_redirect_error` no se reconoce y la implementación anterior no arrancó. Se cambió el Worker a `redirect: manual` con rechazo explícito de los cinco códigos: un arnés con upstream y destino loopback observó cada estado de upstream para GET y POST, devolvió 502 en los diez casos y el segundo servidor recibió cero Bearer sintéticos. El arnés adapta el destino HTTPS fijo a un servidor HTTP local, por lo que no acredita el TLS ni la configuración del Worker publicado; no se desplegó.
- La suite incluye `ReporteErrorBaseDatosTest`; adicionalmente el ensayo Docker previo de #48 observó un 500 y evento sanitizado ante fallo sintético, sin host, SQL ni marcador de clave en logs. Esto cubre las excepciones identificadas, no todos los componentes o proveedores de registros.

## Secuencia propuesta

1. Revisar #47 como cambio apilado sobre #45 y aplicar la protección de sus cuatro funciones a #45; no integrarlo como cambio paralelo duplicado.
2. Incorporar #48 después de #45/#47, conservar el validador único y reemplazar el Worker y configuración de ese PR por la corrección manual ensayada en esta rama. Resolver con cuidado los PR si sus cabezas cambian y repetir las pruebas en el commit final.
3. Antes de publicar, comprobar el runtime efectivo de Cloudflare, TLS a Render, tratamiento de `X-Forwarded-*`, encabezados falsificados, acceso directo a Render, cookies, cargas multipart, PDF y logs; la configuración segura de proxies permanece sin demostrar. No asumir que localhost demuestra el entorno hospedado.
4. Antes de migraciones o datos, verificar de manera independiente el proyecto y destino, alcance exacto, respaldo y restauración, y obtener autorización específica para esas escrituras. No se conectó ni modificó la base remota ni Data API.
