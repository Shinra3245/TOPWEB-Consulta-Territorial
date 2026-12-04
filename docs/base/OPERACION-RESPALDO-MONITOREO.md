# Operación: respaldo, recuperación y monitoreo

**Corte verificado:** 4 de diciembre de 2026 UTC. **Alcance:** servicio Laravel aislado en Render y esquema `public` de PostgreSQL/Supabase. Esta guía no cubre otros esquemas, Supabase Auth, Storage, configuración del proveedor ni una recuperación integral del proyecto.

## Evidencia del corte

Se creó el archivo privado `public-20261204T045440Z.dump` con `pg_dump -Fc --schema=public`, permisos `0600`, dentro de un directorio `0700`. El respaldo contiene seis relaciones y 92 filas: 2 `fuentes`, 3 `indicadores`, 20 `localidades`, 5 `migrations`, 60 `observaciones` y 2 filas de `usuarios`. La tabla de cuentas guarda identificadores Firebase, nombre, correo y rol; no contiene contraseñas propias. El archivo y los hashes de comparación permanecen fuera del repositorio.

El respaldo se restauró con `pg_restore --exit-on-error` en un PostgreSQL 17 efímero, con `--network none`, sin puertos publicados y montando el dump en solo lectura. Los conteos y hashes del contenido de cada fila coincidieron con la base origen; también coincidieron columnas, índices, nombres y validación de restricciones, y secuencias. Una inserción ficticia con un rol inválido fue rechazada por la restricción. No se restauró ni se intentó restaurar sobre Supabase o Render.

Antes de reiniciar la aplicación, `pg_stat_activity` mostró cero sesiones activas y cero transacciones inactivas abiertas. Render registró el reinicio del servicio Laravel aislado el 4 de diciembre a las 05:08 UTC. Después, los seis conteos y sus hashes siguieron iguales; `/salud` y `/salud/bd` respondieron HTTP 200 y `/api/v1/perfil` sin token respondió 401. Se reinició solo la aplicación: PostgreSQL no se reinició.

La sesión de inspección PostgreSQL forzó `verify-full` con la CA autorizada y negoció TLS 1.3; `pg_stat_ssl.ssl=true` para esa sesión. En una revisión posterior se contrastó el panel del servicio exacto `srv-dc91nfmc6qcc73as5b50`: el despliegue Live mostraba `DB_SSLMODE=verify-full` y `DB_SSLROOTCERT` apuntaba al Secret File `supabase-ca.crt`, montado bajo `/etc/secrets`. La ruta efectiva no se copia aquí. Laravel configura `sslmode` y `sslrootcert` desde esas variables y no se encontró `DB_URL` en el panel. La ruta `/salud/bd` respondió HTTP 200 y su controlador ejecuta `select 1`; junto con el modo efectivo `verify-full`, esto confirma que la aplicación pudo conectarse usando la CA montada y verificar el nombre del servidor en esa comprobación. La copia privada local que declaraba `DB_SSLMODE=require` no correspondía a la configuración efectiva observada y no se usó para concluir el estado del producto. Esta comprobación no demuestra el modo de todas las sesiones concurrentes. No fue necesario cambiar configuración ni reiniciar el servicio.

Por separado, una verificación previa registrada el 4 de diciembre de 2026 a las 04:37 UTC confirmó SSL enforcement activo en Supabase; una sesión nueva por pooler mostró TLS 1.3 y `pg_stat_ssl.ssl=true` con CA validada. Esto confirma el estado del proveedor y esa sesión en ese momento. No certifica que todos los clientes, conexiones directas o sesiones concurrentes negocien TLS.

## Automatización existente y trabajo manual

| Función | Estado observado |
|---|---|
| Despliegue de Render desde `main` | Automático al publicarse commits; el panel muestra eventos `Auto-Deploy`. |
| Apagado por inactividad | Render muestra que la instancia gratuita puede dormir; el primer acceso puede tardar 50 segundos o más. |
| Health check periódico de Render | No configurado: el campo **Health Check Path** estaba vacío. Las rutas existen, pero no hay una comprobación periódica del proveedor configurada para este servicio. |
| Respaldo programado de `public` | No configurado ni evidenciado. No hay cron o tarea de respaldo de producción en el repositorio. |
| Restauración automática o alertas sintéticas externas | No configuradas ni verificadas en este alcance. |
| `tests/carga/respaldo.sh` | Automatiza un ensayo con PostgreSQL desechable; no se conecta a la nube ni respalda producción. |
| Comprobaciones de salud, actividad, TLS, conteos, logs y eventos | Manuales. La ejecución de este corte no instala ni programa monitoreo. |

## Política operativa de retención

Esta política manual para el esquema `public` es una **propuesta no aceptada por el equipo**; no está automatizada ni debe tratarse como retención vigente:

1. Crear un respaldo cada lunes antes de las 12:00 (America/Mexico_City) mientras haya cambios de datos, y antes de cada migración, cambio de esquema, importación extraordinaria o intervención administrativa de riesgo.
2. Conservar los cuatro respaldos semanales más recientes y un respaldo de fin de mes por los últimos seis meses. Mantener también cualquier respaldo previo a un cambio hasta que el nuevo respaldo supere la restauración aislada.
3. Verificar SHA-256, permisos, contenido de `public` y restauración aislada al menos una vez al mes y después de cada migración. Registrar fecha UTC, revisión de aplicación, conteos, resultado de comparación y límites; nunca registrar nombres, correos, UID, tokens, URL de conexión ni claves.
4. Mantener el archivo y su manifiesto en almacenamiento privado. El archivo actual tiene permisos `0600` y su directorio `0700`; antes de copiarlo fuera del equipo, cifrarlo para el destino autorizado. No subir dumps ni manifiestos con datos al repositorio.

Objetivos propuestos, **no aprobados ni medidos**, para `public`: RPO máximo de siete días y RTO de una hora. El RTO de recuperación en nube no está establecido y requeriría un procedimiento y autorización independientes.

## Crear y verificar un respaldo

Preparar un directorio nuevo bajo almacenamiento privado, con `umask 077`, modo `0700`; mantener el archivo de variables PostgreSQL en modo `0600`. Preparar esa configuración desde el gestor autorizado, sin escribir valores en comandos, terminales compartidas, logs o Git. La conexión de respaldo debe usar `PGSSLMODE=verify-full` y la CA aprobada.

```sh
umask 077
BACKUP_DIR="$(mktemp -d "$PRIVATE_BASE/public-XXXXXX")"
chmod 700 "$BACKUP_DIR"
# Crear $BACKUP_DIR/pg.env desde el gestor autorizado; no imprimirlo.
chmod 600 "$BACKUP_DIR/pg.env"

docker run --rm --network bridge \
  --env-file "$BACKUP_DIR/pg.env" \
  -v "$PG_CA_FILE:/ca/root.crt:ro" \
  -e PGSSLMODE=verify-full -e PGSSLROOTCERT=/ca/root.crt \
  postgres:17-alpine pg_dump --no-password --format=custom \
  --schema=public --no-owner --no-acl \
  > "$BACKUP_DIR/public-UTC.dump"

chmod 600 "$BACKUP_DIR/public-UTC.dump"
sha256sum "$BACKUP_DIR/public-UTC.dump" > "$BACKUP_DIR/public-UTC.dump.sha256"
chmod 600 "$BACKUP_DIR/public-UTC.dump.sha256"
pg_restore --list "$BACKUP_DIR/public-UTC.dump" | rg 'TABLE DATA public usuarios'
```

El archivo `pg.env` debe contener únicamente variables `PG*` necesarias para el cliente de respaldo; no copiar el `.env` completo de Laravel. Antes de respaldar, contar sesiones activas y transacciones `idle in transaction` mediante una consulta agregada sin seleccionar usuarios, direcciones ni SQL. Si hay actividad activa, esperar a que cese o documentar la ventana; no terminar sesiones ni reiniciar PostgreSQL como atajo.

## Restauración de verificación

La restauración disponible en esta guía es **solo local y desechable**. Se usa una red de contenedor aislada, sin puerto de host, autenticación de confianza solo en el socket local del contenedor y el archivo montado en solo lectura:

```sh
docker run --rm --network none \
  -v "$DUMP:/tmp/public.dump:ro" \
  postgres:17-alpine sh -ec '
    install -d -o postgres -g postgres /tmp/pgdata
    su postgres -s /bin/sh -c "initdb -D /tmp/pgdata -A trust --no-locale"
    su postgres -s /bin/sh -c "pg_ctl -D /tmp/pgdata -o \"-k /tmp -c listen_addresses= -p 55432\" -w start"
    trap "su postgres -s /bin/sh -c \"pg_ctl -D /tmp/pgdata -m immediate -w stop\" || true" EXIT
    createdb -h /tmp -p 55432 -U postgres restorecheck
    psql -h /tmp -p 55432 -U postgres -d restorecheck -v ON_ERROR_STOP=1 -c "DROP SCHEMA public CASCADE"
    pg_restore --exit-on-error --no-owner --no-acl -h /tmp -p 55432 -U postgres -d restorecheck /tmp/public.dump
    psql -XAt -h /tmp -p 55432 -U postgres -d restorecheck -c "SELECT count(*) FROM usuarios"
  '
```

Para aceptar el ensayo, comprobar que el TOC incluye `TABLE DATA public usuarios`, comparar por cada tabla el conteo exacto y un hash de filas ordenadas, comparar columnas, índices, restricciones (nombre/tipo/validación) y estado de secuencias, y confirmar cero restricciones no validadas. Las restricciones `CHECK` pueden representarse con texto SQL distinto tras `pg_dump`/`pg_restore`; comparar su nombre y estado y probar al menos una fila inválida ficticia dentro de la base desechable. Guardar solo el resultado agregado y los hashes en el directorio privado.

**No restaurar este dump en nube.** `public` no contiene Supabase Auth, Storage, otros esquemas, secretos ni configuración de proveedor. Una recuperación de nube exigiría antes definir alcance integral, copias del resto de servicios, una ventana aprobada y un plan separado de reversión; esta guía no autoriza esa operación.

## Monitoreo manual

Después de cada despliegue y una vez por semana, comprobar en el navegador:

1. `https://consulta-territorial-laravel-aislado.shinra3245.workers.dev/salud` → HTTP 200 y `estado=ok`.
2. `/salud/bd` en el mismo origen → HTTP 200 y `base_datos=disponible`.
3. `/api/v1/perfil` sin sesión → HTTP 401; no generar ni copiar tokens como parte de esta revisión.
4. En Render, revisar servicio activo, última revisión desplegada y eventos. Si algo falla, abrir el intervalo correspondiente de logs; conservar solo categorías, hora y código, nunca líneas con secretos, contenido de usuarios, UID o datos de conexión.
5. En la base, revisar solo conteos agregados de `public`, estado de actividad y la bandera SSL de la conexión de verificación. No seleccionar `query`, `usename`, `client_addr` ni datos de `usuarios` para el reporte.

Por el modo gratuito, esperar hasta 60 segundos por el arranque en frío. Si dos intentos separados por un minuto siguen fallando, registrar la hora y el código, revisar eventos/logs y escalar al responsable; no reiniciar la base de datos ni ejecutar una restauración como primer recurso. Estas comprobaciones son manuales: hoy no hay health check periódico, alerta externa ni respaldo programado confirmados.
