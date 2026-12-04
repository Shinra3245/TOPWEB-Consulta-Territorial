# Preparación de la integración de Laravel

El servicio Render `consulta-territorial-prueba-laravel` observado sirve el código temporal de `pruebas-nube/laravel` desde la rama `prueba/laravel-integracion-nube`; no es el producto fusionado en `main`. No se cambió su origen ni sus variables, porque hacerlo reemplazaría la prueba existente. El Worker existente tampoco es el nuevo Worker de `main`.

En el panel de Supabase se observó Data API desactivada, SSL enforcement desactivado y plan Free sin respaldos programados. No se cambió ninguna opción. La ausencia de respaldo y de una prueba de restauración impide ejecutar migraciones o cargar datos hasta verificar el proyecto y base exactos y disponer de una estrategia de respaldo y restauración comprobada.

## TLS PostgreSQL

Laravel admite `DB_SSLROOTCERT`: en el entorno aislado, montar el certificado CA del proyecto en una ruta legible por el usuario del contenedor y configurar `DB_SSLMODE=verify-full` y `DB_SSLROOTCERT` con esa ruta; no incluir certificados privados, cadenas de conexión ni contraseñas en el repositorio o registros. El [proveedor indica](https://supabase.com/docs/guides/platform/ssl-enforcement) que `verify-full` valida la CA y el nombre del servidor. Si se usa `DB_URL`, verificar que sus parámetros no anulen estas opciones y que el nombre coincida con el certificado.

Se probó localmente PostgreSQL efímero con una CA sintética: Laravel/PDO aceptó la CA y el nombre correctos, y rechazó una CA y un nombre incorrectos. Esto no prueba una conexión a Supabase. Si se usa pooler, la [documentación de Supabase](https://supabase.com/kb/troubleshooting/pg_stat_ssl-shows-ssl-false-when-connecting-via-the-connection-pooler-59edc3) advierte que, sin SSL enforcement, el tramo del pooler a la base puede no estar cifrado aunque el cliente use TLS; activar esa opción reinicia conexiones y requiere evaluar sus consecuencias, por lo que aquí no se activó.

## Origen, proxy y registros

No se estableció una cadena de confianza segura para las cabeceras de proxy. Mantener sin configurar la confianza global; verificar primero qué proxy conecta a Apache y qué encabezados sustituye Render, probar cabeceras falsificadas a través del Worker y del origen directo, y aceptar únicamente el protocolo del salto confiable. Confirmar HTTPS, cookies seguras, URLs generadas y HSTS en el servicio real antes de pedir credenciales. La prueba actual de Render respondió HTTPS 200 tanto sin cabeceras como con `X-Forwarded-Proto` y `X-Forwarded-Host` sintéticos, sin HSTS; eso caracteriza únicamente la prueba temporal y no acredita el producto ni demuestra que los encabezados falsificados sean ignorados.

En producción y staging, las URL generadas por Laravel usan el origen HTTPS explícito de `APP_URL`, sin derivarlo de cabeceras del cliente. Configurar `APP_URL` con el origen público del Worker, no con el de Render, y comprobar la configuración antes de habilitar Firebase. Esta medida evita generar acciones y recursos HTTP o hacia un host falsificado, pero no establece confianza de proxy, no impide el acceso directo al origen Render y no activa HSTS por sí sola.

Apache registra ahora método, estado, bytes y duración sin URL, consulta, Referer ni User-Agent; una prueba local con marcadores sintéticos devolvió 200 y ninguno apareció en el log. El reporte de errores PostgreSQL de `main` cubre excepciones identificadas, no garantiza la sanitización de excepciones ajenas ni de los registros de Render, Cloudflare o Supabase: confirmar su nivel, acceso y retención antes de usar credenciales reales.

## Integración posterior

Usar una instancia aislada desde el commit revisado de `main` con raíz `laravel`, variables privadas y `SESSION_DRIVER=file` para una sola instancia de prueba; no sobrescribir el servicio temporal. Configurar el Worker revisado, su origen HTTPS y las variables Firebase web del proyecto independiente. Comprobar primero salud, conexión TLS, origen y ausencia de token; solo después de validar el formulario y el trayecto completo solicitar que la persona autorizada ingrese sus credenciales directamente, sin recogerlas. Las migraciones, carga y asignación de roles deben esperar a la comprobación del destino y respaldo descrita arriba.
