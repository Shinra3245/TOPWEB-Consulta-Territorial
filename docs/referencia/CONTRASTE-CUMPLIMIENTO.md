# Contraste de cumplimiento: consigna y propuesta

Fecha: 3 de diciembre de 2026. Código de referencia: `main` en `1aa5f1a`.

Fuentes: [consigna del profesor](CONSIGNA-PROFESOR.md), [propuesta entregada](propuesta-entregada.pdf), código y documentación de esta revisión y reportes de validación del equipo. Es una evaluación de evidencias disponibles, no una aceptación docente ni una nueva ejecución integral de pruebas.

Leyenda: **Cumplido documentalmente**, **Implementado**, **Parcial** y **Pendiente de evidencia**. Implementado no implica validado en producción. Los reportes de agentes se identifican como evidencia reportada; no se presentan como una repetición independiente de pruebas en esta revisión.

## 1. Consigna explícita

| Punto | Estado | Evidencia disponible y cierre faltante |
|---|---|---|
| Objetivos | Cumplido documentalmente | Propuesta y definición describen consulta territorial, comparación y trazabilidad. |
| Alcance | Cumplido documentalmente | Propuesta fija 20 localidades, tres indicadores ITER 2020 y exclusiones. Mantener ampliaciones ATLAS/ML separadas. |
| Requisitos funcionales/no funcionales | Cumplido documentalmente | RF-01 a RF-08 y RNF-01 a RNF-05 en propuesta. Su implementación y aceptación se revisan abajo. |
| Cronograma | Parcial | Propuesta contiene siete semanas y existen planes externos. Actualizar cumplimiento real, desviaciones y cierre; no reemplazar estimaciones por resultados inventados. |
| Recursos | Cumplido documentalmente | Propuesta y planes identifican tres integrantes, equipos, teléfono y herramientas. Actualizar entorno definitivo de entrega. |
| Metodología | Parcial | Kanban incremental definido y uso de ramas/PR comprobable. Consolidar evidencia de seguimiento y revisión de tareas. No atribuir ceremonias Scrum no realizadas. |
| Requisitos técnicos y de usuario | Parcial | Contratos, modelo y reglas disponibles. Conciliar documentación anterior con Laravel actual. |
| Arquitectura | Parcial | Laravel/Blade, Firebase, PostgreSQL, Render y Cloudflare implementados. Actualizar diagrama de arquitectura y modelo de datos entregable. |
| Prototipos | Cumplido documentalmente | Prototipos Blade e inventario ATLAS existentes; distinguirlos de funcionalidades conectadas. |
| Código fuente | Implementado | Módulos académicos Laravel y pruebas integrados; aceptación final pendiente. |
| Control de versiones | Cumplido | Git, ramas, autorías y PR integrados. Los worktrees temporales se retiraron; eso no elimina el historial. |
| Entornos desarrollo/pruebas/producción | Parcial | Local, PostgreSQL desechable y despliegue aislado disponibles. Definir y documentar entorno final, configuración y procedimiento de promoción. |
| Pruebas unitarias/integración | Parcial | Suites Laravel/PostgreSQL reportadas en PR integrados. Consolidar ejecución y evidencia de revisión final. |
| Pruebas funcionales | Parcial | Navegador local, tokens simulados y autenticación Firebase real local reportados. Falta recorrido real completo hospedado con personas. |
| Rendimiento | Pendiente de evidencia Laravel | Ensayo previo corresponde a otra implementación; no trasladarlo como cumplimiento del Laravel desplegado. |
| Seguridad | Parcial | Roles, validación, límites, CSP, HSTS, secreto de origen y manejo de logs. Faltan roles reales hospedados y cierre TLS pooler–BD. |
| Herramientas de pruebas | Parcial | PHPUnit, herramientas de navegador y Postman/Newman. Colección regenerada contra rutas Laravel y ejecutada con Newman 6.2.3 contra Laravel local (PostgreSQL desechable, tokens simulados; ver `docs/postman/README.md`). Falta Postman GUI y ejecución hospedada. Los ejemplos docentes no obligan a usar todos los frameworks citados. |
| Corrección de errores | Parcial | PR contienen correcciones y regresiones. Consolidar registro de incidencias y resultados repetidos. |
| Despliegue | Parcial | Servicio aislado Live en `1aa5f1a`, salud y BD 200 vía Cloudflare según verificación reportada. Falta aceptación del recorrido público completo. |
| Configuración e integraciones | Parcial | Configuradas las cuatro plataformas y migraciones/dataset inicial. Cifrado interno pooler–BD y cierre operativo pendientes. |
| Manuales usuario/desarrollador | Parcial | Guías técnicas existentes con contenido obsoleto; completar manual de usuario y validar arranque reproducible Laravel. |
| Monitoreo de rendimiento y seguridad | Parcial | Rutas de salud y logs disponibles. Definir supervisión periódica, revisión de errores/tiempos y respuesta a fallos; una lectura aislada de salud no acredita monitoreo operativo. |

## 2. Funcionalidades comprometidas en la propuesta

| ID | Estado | Comprobado o implementado | Falta para aceptación |
|---|---|---|---|
| RF-01 acceso y dos roles | Parcial | Verificación Firebase y rol desde BD; diez comprobaciones con Firebase real y PostgreSQL efímero reportadas, incluido rechazo administrativo. Rama `feat/registro-correo-verificado`: `email_verified === true` exigido en servidor para toda ruta protegida y registro público opcional (apagado por omisión) con alta idempotente de rol fijo `consulta`, probado con tokens/SDK simulados. | Login/logout hospedados, consulta 403 real y administrador autorizado; comprobar limpieza/cambio de sesión. Registro y verificación de correo con el proyecto Firebase real (sin correos reales enviados hasta ahora) y aviso a cuentas existentes sin verificar. |
| RF-02 catálogo/mapa | Implementado; aceptación pendiente | Búsqueda, lista, selección y Leaflet en Blade. | Recorrido de lista y marcador con cuenta real en nube y móvil. |
| RF-03 detalle trazable | Implementado; aceptación pendiente | Valor/estado, unidad, periodo, fuente y nota. | Revisar disponible y faltante explícito en el recorrido final; no alterar T02 para fabricar evidencia. |
| RF-04 comparación | Implementado; aceptación pendiente | Dos localidades distintas, mismos indicadores y periodo solicitado. | Comprobar fuentes y periodos visibles, rechazo de A=B y comportamiento ante periodos diferentes/no disponibles. |
| RF-05 PDF | Implementado; aceptación pendiente | Individual/comparativo y descarga; pruebas locales con límites. | Descargar desde la nube y contrastar con consulta visible, fuentes y faltantes. |
| RF-06 administración | Implementado; aceptación pendiente | Formularios, CRUD y autorización del servidor. | Operación autorizada de administrador real y rechazo de consulta en entorno hospedado. |
| RF-07 CSV | Implementado; decisión/evidencia pendiente | Columnas, claves, tipos, duplicados, periodos y rechazo atómico. | Prueba hospedada controlada, cerrar límites provisionales y conciliar cualquier texto documental sobre guardar válidos frente a rechazo de todo el lote. |
| RF-08 API/Postman | Parcial | API JSON y códigos implementados. Colección cubre las 22 rutas `/api/v1` (incluidos `/perfil` y `/registro`) y `/salud`, `/salud/bd`; Newman 6.2.3 contra Laravel local (registro sobre `e234867`): lectura 19/47/0, destructiva sin permiso 0 enviadas, con permiso 25/49/0 (registro apagado), carpeta registro activo 3/11/0, base restaurada (20/3/2/60). | Firebase real y entorno hospedado no probados con la colección; importación en Postman GUI; revisión fina de formas JSON (las aserciones comprueban estado, JSON/PDF, perfil y códigos 401). |

## 3. Metas no funcionales de la propuesta

| ID | Estado | Pendiente concreto |
|---|---|---|
| RNF-01 seguridad | Parcial | Documentar cómo Firebase cubre las credenciales delegadas frente al texto original de hashes propios; no añadir contraseñas locales. Verificar protección CSRF en formularios y explicar Bearer sin cookies en API. Completar roles reales, secretos, HTTPS y tramo TLS pendiente. |
| RNF-02 rendimiento | Pendiente de evidencia Laravel | Al menos 95 % de catálogo, detalle y comparación por debajo de 2 s con 20 usuarios concurrentes y conjunto definido. Medir PDF aparte; registrar versión y entorno sin extrapolar resultados locales a producción. |
| RNF-03 usabilidad | Parcial | Propuesta exige 360 px. Capturas de 390 px no acreditan ese ancho: probar 360 px, etiquetas, errores y ausencia de desbordamiento; ejecutar prueba humana. |
| RNF-04 integridad | Implementado; cierre final pendiente | Restricciones UNIQUE/FK/CHECK y reglas cero/faltante/fuente probadas en PostgreSQL desechable. Verificar su preservación en esquema hospedado y dataset aceptado. |
| RNF-05 operación | Parcial | Ver [guía operativa](../base/OPERACION-RESPALDO-MONITOREO.md): respaldo de `public` con cuentas restaurado y comparado solo en PostgreSQL desechable; datos preservados tras reiniciar únicamente la aplicación. Health Check Path de Render vacío; retención y revisión manuales. No es un respaldo integral ni autoriza restauración en nube; faltan backups programados, alertas y verificación TLS de todas las conexiones. |

## 4. Aceptación final explícita de la propuesta

- [ ] Dos usuarios de consulta completan el recorrido y reconocen periodo y fuente; registrar dificultades y correcciones.
- [ ] Consultar dos localidades y mostrar un dato disponible y uno faltante de forma honesta; si T02 no contiene un caso, definir un escenario de prueba separado y documentado.
- [ ] Comparación y PDF coherentes con pantalla, fuentes, periodos y estados.
- [ ] Consulta recibe rechazo al intentar administración; administrador completa una operación controlada.
- [x] Base conserva sus datos tras reiniciar la aplicación; se comprobó que PostgreSQL no se reinició. Conteos/hashes antes y después: [cierre operativo](../base/VERIFICACION.md#cierre-operativo-de-main-d0a6631-4-de-diciembre-de-2026-utc).
- [ ] Funcionamiento a 360 px y escritorio con sesión real.
- [ ] Carga de 20 usuarios y medición independiente de PDF.
- [ ] Entrega de código, Postman, diagrama de datos, manual de usuario, guía de instalación y resultados de pruebas.
- [ ] Monitoreo, errores, tiempos y procedimiento de respaldo/restauración documentados y comprobados en el alcance declarado.

## 5. Orden de cierre y responsables

| Orden | Entrega | Responsable |
|---|---|---|
| 1 | Cifrado pendiente, ventana/reconexión y verificación de datos | Omar |
| 2 | Configuración Firebase, cuentas/roles y recorrido público seguro | Omar, con intervención humana de las personas de prueba |
| 3 | Correcciones e integración A1/A2 y validación A3 | Andrés; revisión e integración Omar |
| 4 | Matriz, manual, incidencias, Postman y conciliación de documentos Laravel | Jesús; revisión Omar |
| 5 | Recorrido de dos usuarios y 360 px; correcciones observadas | Equipo |
| 6 | Rendimiento Laravel, persistencia, respaldo operativo y monitoreo | Omar; Jesús consolida evidencia |
| 7 | Revisión final de propuesta, entrega documental y demostración | Equipo |

Las asignaciones detalladas permanecen en el plan externo de coordinación. Esta tabla identifica responsabilidades de cierre sin sustituir ese plan.

## 6. Ampliaciones y decisiones

- Webhook: no exigido textualmente por la consigna o propuesta revisadas. Puede aportar evidencia de despliegue automático si se decide y verifica.
- ML y recuperación completa de funciones ATLAS: ampliaciones, no criterios para cerrar la primera versión académica. M2 conserva su veredicto experimental y espera decisión explícita de cierre.
- Descarga automatizada A1/A2/A3: ampliación útil para trazabilidad; no sustituye la validación y aceptación de datos iniciales.
- El profesor no exige en la consigna recibida proveedores concretos. Firebase/Supabase/Render/Cloudflare son decisiones de implementación del equipo.

## 7. Conclusión de la revisión

Los objetivos, alcance y requisitos están documentados; el producto académico está ampliamente implementado. No se considera terminado: faltan aceptación humana, evidencia del recorrido y roles en nube, rendimiento Laravel, ancho de 360 px y cierre documental/operativo. No asignar un porcentaje exacto sin una ponderación acordada; actualizar estados por evidencia y revisión.
