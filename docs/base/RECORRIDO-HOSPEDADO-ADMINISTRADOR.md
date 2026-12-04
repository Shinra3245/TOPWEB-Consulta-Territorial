# Validación hospedada: administrador

Fecha: 3 de diciembre de 2026 (hora local). Entorno: `consulta-territorial-laravel-aislado.shinra3245.workers.dev`. Versión del producto previamente identificada: `1aa5f1a`; no se volvió a contrastar el SHA en el panel durante esta prueba.

La persona inició sesión directamente. El coordinador verificó el perfil mediante el cliente real y utilizó la sesión existente en el navegador sin extraer contraseña, UID ni token. La pantalla `/administracion` reconoció `administrador`.

## Prueba autorizada de fuentes

Se creó un código aleatorio exclusivo para un registro ficticio sin observaciones relacionadas. Las solicitudes se ejecutaron mediante `apiRequestJson` del cliente real contra el despliegue; esta comprobación no equivale a rellenar todos los formularios manualmente.

| Operación | Resultado |
|---|---|
| POST fuente ficticia | 201 |
| PATCH de su título | 200 |
| POST duplicado del mismo código | 409 |
| DELETE del registro creado | 204 |
| Lectura posterior | Dos fuentes originales; código temporal ausente. |

Un primer intento utilizó la fecha UTC del navegador y recibió 422; no insertó ninguna fuente. El segundo usó `2026-12-03`, fecha de consulta no futura para el servidor, y completó la secuencia. Se debe revisar el tratamiento de fechas locales/UTC si el flujo de producto genera fechas automáticamente; esta prueba por sí sola no acredita un defecto de implementación.

## Pendientes

- CRUD real de observaciones y otros catálogos.
- CSV válido, inválido y comprobación de ausencia de inserciones parciales.
- Confirmación integral de conteos de observaciones después de las pruebas.
- Pruebas humanas de los formularios administrativos y revisión móvil.

La cuenta de consulta conserva su rol. No se elevaron sus permisos ni se alteraron fuentes originales. El registro ficticio de esta prueba fue eliminado.
