# Decisiones y responsabilidades para continuar el proyecto

Este documento organiza las decisiones pendientes para que el equipo avance con Consulta Territorial. Las recomendaciones requieren acuerdo de quienes toman cada decisión; no afirman que un servicio ya esté configurado.

## Firebase: responsabilidad de Omar

Omar es responsable de las tareas de Firebase del proyecto:

1. Preparar y administrar un proyecto Firebase independiente de ATLAS, con los ambientes necesarios y acceso autorizado.
2. Configurar Firebase Authentication para el mecanismo de acceso acordado y establecer un procedimiento controlado de creación y desactivación de cuentas.
3. Impedir el registro público mediante una medida comprobable del lado del servicio o servidor; ocultar un formulario por sí solo no lo garantiza.
4. Configurar los dominios necesarios y una cuenta de prueba de consulta. Compartir su acceso solo mediante un mecanismo aprobado o una sesión supervisada.
5. Preparar las variables locales del cliente y el identificador del proyecto para el backend. Las contraseñas, tokens y claves permanecen fuera de Git y del chat.
6. Coordinar con Andrés la integración del cliente y con quien implemente el backend la verificación del ID token, su audiencia, emisor y expiración. El rol se consulta en PostgreSQL por UID y la autorización se valida en el servidor.
7. Revisar login, logout, token ausente o vencido y respuestas 401/403. La prueba de escritura denegada para consulta depende de que exista una ruta administrativa real.

### Por qué se eligió Firebase

Firebase Authentication ya formaba parte del mecanismo de identidad de ATLAS. La definición vigente de Consulta Territorial lo conserva en un proyecto independiente para aprovechar la adaptación autorizada de código y vistas y delegar el manejo de credenciales a un proveedor de identidad. El profesor autorizó reutilizar ATLAS según informó el equipo; no se ha documentado que haya impuesto Firebase.

Firebase cumple aquí la función de **identidad**. PostgreSQL almacena los datos territoriales y los roles de la aplicación. El equipo debe documentar el cambio de Laravel/Blade propuesto originalmente a React/FastAPI y explicar cómo el mecanismo real cumple los objetivos de seguridad de la propuesta.

## Decisiones del equipo sobre las demás herramientas

Andrés y Jesús coordinan la evaluación de las herramientas restantes y acuerdan la selección con el equipo. Pueden elegir opciones utilizadas en el semestre u otras adecuadas, registrando criterios, costos, acceso, responsables y disponibilidad antes de crear recursos.

| Decisión | Opciones y antecedentes | Criterio de cierre |
|---|---|---|
| PostgreSQL de desarrollo y pruebas | PostgreSQL local o Docker; se trabajó con PostgreSQL y contenedores durante el semestre. | Ambientes separados y reproducibles, migraciones y persistencia verificadas. |
| Alojamiento de PostgreSQL | **Supabase** es una opción: se usó en prácticas y en un examen. También pueden evaluar PostgreSQL administrado o alojado por el equipo. | Compatibilidad con FastAPI y migraciones, acceso del equipo, costos y límites, respaldo y restauración comprobable. |
| Alojamiento de frontend y backend | Vercel y Coolify son antecedentes del semestre; evaluar otros destinos compatibles si conviene. | Definir dónde se ejecuta React y dónde se ejecuta FastAPI, HTTPS, variables, costos y forma de publicar. Una base Supabase no aloja por sí sola todo el proyecto. |
| Contenedores y despliegue | Docker/Compose y Coolify se practicaron en clase. | Una configuración documentada que permita reproducir el entorno y cumplir la publicación comprometida, o un cambio acordado con el profesor. |
| Fichas PDF | Seleccionar una biblioteca compatible con FastAPI y la composición de ficha. | PDF individual y comparativo reales, con fuentes y periodo, abiertos y revisados. |
| Pruebas y monitoreo | Postman, pruebas de API y Prometheus/Grafana son antecedentes de la materia. | Definir herramientas, entorno y evidencia para permisos, recorrido, carga, disponibilidad y restauración. |

El examen bancario requirió Supabase para ese ejercicio. Su uso en Consulta Territorial queda a decisión del equipo; la propuesta del proyecto especificó PostgreSQL y dejó el proveedor a elegir.

## Reparto de avance

| Integrante | Trabajo y decisiones |
|---|---|
| **Omar** | Responsable de Firebase de extremo a extremo: proyecto, identidad, configuración y coordinación de integración. Mantiene sus tareas de backend ya acordadas, salvo que el equipo redistribuya explícitamente la implementación. |
| **Andrés** | Coordina la evaluación de frontend, publicación y alternativas de herramientas con Jesús; mantiene T03, T06, T08 y T11 según el plan. Colabora con Omar en la conexión del cliente a Firebase. |
| **Jesús** | Coordina la evaluación de PostgreSQL alojado, fichas, pruebas y operación con Andrés; mantiene T04, T10, T12 y T14 según el plan. T02 ya está integrado en el repositorio. |
| **Equipo** | Acordar proveedores y fecha; revisar el PR #10 y consultar al profesor si el expediente documental satisface la observación del rubro. Aprobar cualquier cambio que afecte contrato, alcance o responsabilidades. |

La propuesta entregada compromete catálogo/mapa, detalle, comparación, fichas PDF, administración, CSV, API, dos roles, pruebas, persistencia, publicación y documentación. Las decisiones de herramientas deben permitir demostrar esos resultados. El expediente T04 no contiene entrevista ni encuesta; su suficiencia académica sigue pendiente del criterio docente.

## Estado y registro

- El dataset T02 se integró en `main` mediante el PR #9; su carga en PostgreSQL está pendiente.
- El expediente T04 está publicado en el PR #10 y requiere revisión e integración.
- La rama `feature/t06-firebase-cliente` contiene trabajo de Andrés sobre el cliente Firebase; su presencia en una rama no acredita integración ni pruebas con servicios reales.
- Las plataformas mencionadas son opciones o antecedentes, salvo Firebase Authentication y PostgreSQL, que constan como decisiones de trabajo en la definición vigente.

Para cada elección, registrar herramienta, responsables, fecha, ambiente, costo o límite verificado, impacto y evidencia. No incluir credenciales ni datos de acceso.

Referencias: [definición vigente](DEFINICION.md), [entornos](base/ENTORNOS.md) y [propuesta entregada](referencia/propuesta-entregada.pdf).
