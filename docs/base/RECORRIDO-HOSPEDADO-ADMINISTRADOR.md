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

## Ampliación: observaciones y CSV, 4 de diciembre de 2026

Se verificó perfil 200 con rol administrador usando sesión iniciada directamente por la persona en Orca. Se utilizó el cliente real del producto (`apiRequestJson`, `apiUploadMultipart` y `apiFetchJson`) contra la infraestructura hospedada. Esta validación HTTP no equivale a una prueba manual de todos los formularios.

Se crearon un indicador y una fuente exclusivos `TEST_59b32bd77e`, identificados explícitamente como fixtures temporales; no se editaron indicadores ni fuentes oficiales. La observación se vinculó temporalmente a Celaya, periodo 2020, con ese indicador ficticio.

| Caso | Resultado |
|---|---|
| Alta de indicador y fuente ficticios | 201 en ambas operaciones |
| Alta de observación con valor cero | 201 |
| Edición de valor a 7 | 200 |
| Duplicado de observación | 409 |
| Cambio a NO_APLICA, valor null y nota | 200 |
| Baja de observación | 204 |
| CSV con una fila válida y otra con valor inválido | 422, VALOR_INVALIDO |
| Lectura posterior al lote inválido | 200; indicador temporal ausente de las observaciones de Celaya: la fila válida no se publicó |
| CSV de una fila válida | 201, insertadas=1 |
| Repetición del CSV | 422 por duplicado |
| Limpieza de observación, indicador y fuente | 204 en las tres operaciones |
| Lecturas finales | Tres indicadores, dos fuentes; código temporal ausente en catálogos y detalle de Celaya |

El CSV utilizó las ocho columnas vigentes y se envió como multipart `archivo` de tipo `text/csv`. La prueba comprueba rechazo completo en validación; no simula un fallo de BD durante commit ni una carrera concurrente en producción. No se consultó un conteo global SQL de observaciones durante esta ampliación. La limpieza del indicador y fuente fue aceptada y su ausencia se comprobó por API.

Las pruebas de observaciones y CSV indicadas arriba quedan verificadas en el entorno hospedado. Persisten las pruebas humanas de formularios, otros catálogos, límites máximos y carga, y el cierre operativo general. Los límites provisionales CSV no se convierten en decisiones aprobadas por haber pasado estos casos.
