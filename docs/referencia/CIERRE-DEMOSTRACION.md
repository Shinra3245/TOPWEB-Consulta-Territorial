# Alcance de cierre para demostración funcional

Decisión de Omar, 4 de diciembre de 2026: priorizar una versión funcional para presentar al profesor y conservar como pendiente de aceptación el recorrido con dos personas. Resolver el registro público y consolidar los cambios/evidencias necesarios para esa demostración.

No continuar ahora con ensayo de rendimiento Laravel, revisión móvil adicional ni automatización de monitoreo/respaldos periódicos. Se conservan las comprobaciones manuales y respaldos ya verificados.

Esta es una decisión de prioridad y alcance de trabajo del equipo, no una dispensa atribuida al profesor. La propuesta entregada incluye rendimiento con 20 usuarios y usabilidad a 360 px; las pruebas adicionales no realizadas siguen declaradas como tales. La consigna exige monitoreo: las rutas de salud, registros y revisiones manuales aportan evidencia parcial, sin afirmar automatización ni supervisión continua.

## Incidencia de registro corregida

El 4 de diciembre de 2026 se comprobó en Firebase Authentication del proyecto `consulta-territorial-topweb`, Configuración → Acciones del usuario, que «Habilitar la creación (registro)» estaba desactivado. Se activó y guardó dentro del encargo de registro público autorizado. No se cambiaron las opciones de eliminación ni protección de enumeración de correo.

La interfaz y la bandera de Laravel ya estaban habilitadas; la configuración del proveedor impedía el alta. No se registró contraseña ni token y no se creó una cuenta desde la consola durante esta corrección. Falta repetir el registro humano, recibir el correo, verificarlo y confirmar el rol fijo `consulta`.

## Cierre pendiente

- Comprobar registro nuevo y correo real después de la corrección del proveedor.
- Ejecutar aceptación del recorrido con dos personas y registrar resultados/dificultades.
- Consolidar evidencia/documentación y PR operativos revisados sin presentar como cumplidas las pruebas omitidas.
