# Entregable de Omar — semana 1

Responsable: Omar Gadiel Bolaños García. Fecha: 30 de octubre de 2026.
Rama: `semana1/modelo-datos`.

**Estado: diseño técnico preparado para revisión.** La preparación asistida y revisión documental no sustituyen la revisión de compañeros ni prueban funcionamiento de una aplicación.

## 1. Qué se entrega

1. [Alcance y requisitos técnicos](01-alcance-requisitos.md): problema y usuario previstos, RF-01 a RF-08, permisos, reglas de comparación/importación y RNF-01 a RNF-05 de la propuesta.
2. [Arquitectura y modelo](02-modelo-datos.md): arquitectura modular, ER de cinco entidades, diccionario completo, restricciones, contrato CSV y operaciones API propuestas.
3. Este resumen con trazabilidad y pendientes para integrar al informe del equipo.

La aplicación se desarrollará desde cero; ATLAS permanece como referencia conceptual. No se copiaron su implementación o datos para preparar estos documentos.

## 2. Matriz de trazabilidad y aceptación

Los casos son verificaciones previstas para la implementación posterior. En semana 1 se comprueba que el diseño contemple los campos, permisos y resultados necesarios.

| RF | Diseño que lo respalda | Caso de aceptación futura |
| --- | --- | --- |
| RF-01 | USUARIO; sesión y matriz de permisos. | Consulta intenta administrar: 403. No se devuelve password_hash. |
| RF-02 | LOCALIDAD; catálogo/mapa y par de coordenadas. | Sin coordenadas: permanece en lista, con aviso, sin marcador inventado. |
| RF-03 | VALOR, INDICADOR y FUENTE. | Cero disponible se muestra como cero; reserva se muestra como estado, con valor nulo. |
| RF-04 | Comparación y reglas de indicador/unidad/periodo. | A=B: 422; no sustituir el año solicitado ni producir un ganador. |
| RF-05 | Servicio de ficha en la misma aplicación. | Ficha y consulta contienen los mismos datos, periodos y advertencias. |
| RF-06 | Catálogos y reglas de referencias. | Borrar fuente referenciada: 409 y datos conservados. |
| RF-07 | CSV de ocho columnas y transacción. | Una fila inválida rechaza el lote completo; conflicto concurrente no deja filas parciales. |
| RF-08 | Contratos JSON, permisos y errores. | Sesión ausente: 401; localidad inexistente: 404; entrada inválida: 422; PDF usa su formato propio. |

## 3. Comprobación de esta entrega

Antes de dar por listo el documento se revisan: consistencia RF/permisos/modelo, cobertura de campos del diagrama por el diccionario, enlaces locales, JSON ilustrativo y formato del diff. Los diagramas Mermaid son parte del diseño; no se atribuye validación de renderizado sin una comprobación específica.

- [x] Se conserva el alcance de veinte localidades y tres indicadores, sin implementar funciones posteriores.
- [x] Se documentan cinco entidades, sus campos, tipos, nulabilidad y restricciones.
- [x] Se conserva el contrato CSV de ocho columnas; coordenadas en catálogo separado.
- [x] Se distingue el trabajo documental de las pruebas futuras y las dependencias externas.
- [ ] Revisión cruzada con Jesus de fuentes, universos y coordenadas.
- [ ] Revisión con Andres de pantallas, ficha y mensajes.
- [ ] Aceptación del equipo e incorporación de evidencia de revisión al informe del viernes.

Se comprobaron los seis enlaces locales, el JSON ilustrativo, la cobertura de los 29 campos del ER por el diccionario, la presencia de RF-01 a RF-08 y RNF-01 a RNF-05 y el formato con `git diff --check`. También se comprobó que los documentos y el CSV de los compañeros permanecen iguales a la base de la rama. No se ejecutaron pruebas de aplicación, base de datos, concurrencia, rendimiento, despliegue o renderizado Mermaid.

## 4. Dependencias y siguiente paso

| Dependencia | Responsable | Estado |
| --- | --- | --- |
| Corrección y aceptación de valores/estados del CSV y metadatos oficiales. | Jesus | Abierta; su archivo no se modifica en esta entrega. |
| Coordenadas y representación de localidades sin georreferencia. | Jesus y Andres, con Omar | Por contrastar. |
| Coherencia de mensajes, tabla comparativa y ficha. | Andres y Omar | Revisión pendiente. |
| Respaldo profesional o evidencia de necesidades del rubro. | Equipo/profesor | Pendiente en el [registro de respaldo](05-respaldo-profesional.md). |

Siguiente paso: revisar estos documentos con los compañeros y registrar observaciones reales. No se da por cerrado el trabajo de otros roles ni la validación profesional.
