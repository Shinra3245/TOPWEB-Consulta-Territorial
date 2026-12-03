# Definición vigente y cumplimiento docente

Actualización: 3 de diciembre de 2026 (arquitectura objetivo Laravel/Blade; ver sección 4). Arquitectura objetivo y criterios de aceptación; no constituyen funciones ya implementadas. El estado ejecutable está en README y VERIFICACION. La distribución de tareas y el calendario se comparten por separado y no forman parte del repositorio.

## 1. Acuerdos y propósito

El profesor aceptó la idea y **permite reutilizar el código de ATLAS**, según la confirmación expresa del usuario. La reutilización ya no es un pendiente de autorización académica. Se conservará su procedencia y se distinguirán las partes reutilizadas, adaptadas y desarrolladas por el equipo.

El proyecto será un sistema web de consulta y comparación demográfica y habitacional de localidades de Celaya. Partirá de ATLAS como base de código, estructura, vistas y diseño, y se desarrollará en el repositorio propio de TOPWEB.

El equipo preparó un expediente técnico-documental de fuentes oficiales y análisis sectorial como respaldo del rubro. Sus integrantes buscaron contactar a un profesionista pertinente, pero no lograron establecer contacto; por el tiempo disponible, la entrega se cerrará sin entrevista ni encuesta. El expediente delimita sus conclusiones y no atribuye necesidades o recomendaciones a profesionales.

### Objetivo general

Adaptar la plataforma ATLAS para consultar y comparar información documentada de 20 localidades de Celaya, administrar sus datos y generar fichas, demostrando las etapas de desarrollo y las competencias web de TOPWEB.

### Objetivos específicos

1. Reutilizar la estructura visual y técnica pertinente de ATLAS, conservando su procedencia.
2. Integrar datos oficiales y sus metadatos en PostgreSQL mediante un modelo relacional.
3. Implementar consulta, mapa, detalle y comparación con fuentes, periodos y faltantes explícitos.
4. Incorporar acceso por roles, administración e importación CSV validada.
5. Generar fichas PDF individuales y comparativas consistentes con la información del servidor.
6. Probar, documentar, desplegar y monitorear el sistema adaptado.

## 2. Problema, usuario y valor

El usuario previsto es un estudiante, analista o profesionista que consulta antecedentes demográficos y habitacionales de localidades y puede compararlos conservando sus fuentes y periodos. La herramienta busca reunir ese recorrido de consulta y documentarlo mediante una ficha.

Ejemplo: elegir dos localidades, consultar población y vivienda, reconocer información no disponible y descargar una comparación con referencias para un diagnóstico preliminar.

La utilidad anterior es una hipótesis de uso. El expediente documental aporta sustento sobre la pertinencia temática y el contexto institucional, pero no demuestra una necesidad profesional específica ni sustituye una evaluación de uso. Los indicadores permiten describir contexto; no decidir si un predio es seguro o apto para construir.

## 3. Alcance cerrado de la primera versión

### Incluye

- 20 localidades del municipio de Celaya, clave municipal `11007`.
- Tres variables del ITER 2020: `POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`.
- Acceso autenticado; roles `consulta` y `administrador`.
- Catálogo con búsqueda, mapa de puntos y detalle por localidad.
- Comparación de dos localidades diferentes, con los mismos indicadores y periodo solicitado.
- Información de unidad, definición, universo, fuente, periodo y estado del dato.
- Ficha individual y comparativa descargables en PDF.
- Administración de catálogos y observaciones; importación CSV de estructura fija.
- API documentada, pruebas, despliegue independiente, manuales y monitoreo básico.

### Excluye

Predicción o calificación de riesgos, permisos, dictámenes, análisis predial, ganador automático, cobertura estatal, ML, asistente de IA, planes comerciales, pagos, cuotas por suscripción y registro público abierto.

### Primera versión académica y ampliación ATLAS solicitada

Las exclusiones anteriores rigen la **primera versión académica**, que es la que se acredita ante el profesor: no incluye ML, predicción o calificación de riesgos ni suscripciones, planes o pagos.

Además, el usuario solicitó incorporar **todas las pantallas y funciones de ATLAS** y desarrollar un flujo de fuentes y ML. Es un **alcance adicional posterior** a la primera versión, no implementado. Cada pantalla o función se incorporará tras:

- inventario de lo que existe en ATLAS y de sus dependencias;
- validación de su pertinencia, permisos y límites dentro de TOPWEB;
- procedencia documentada de cualquier dato concreto que use (por ejemplo, el bundle territorial de ATLAS solo se cargará con fuente y aceptación registradas);
- evaluación de viabilidad técnica y de tiempo.

Los componentes de ML se presentarán, si se construyen, como análisis exploratorios con sus límites; no se prometen predicciones ni se emitirán dictámenes de riesgo o aptitud para construir. En ningún caso se usarán credenciales, usuarios, secretos ni servicios productivos de ATLAS: lo que se reutiliza es código y diseño, con atribución.

## 4. Arquitectura objetivo acordada

Por decisión reciente del usuario y conforme a la propuesta académica entregada, la arquitectura objetivo es **Laravel con vistas Blade y PostgreSQL**, con **Firebase Authentication** como proveedor de identidad y publicación prevista en **Render/Cloudflare**. Esta decisión sustituye la elección React + Vite + Leaflet / FastAPI que regía desde noviembre; la propuesta académica prevalece frente a ese estado documentado anterior.

Estado real, sin dar la migración por terminada:

- **Base Laravel nueva y parcial** en [`laravel/`](../laravel/README.md): portada Blade, rutas de salud (`/salud`, `/salud/bd` con consulta real), endurecimiento de configuración, imagen Docker con `pdo_pgsql` y pruebas de arranque. **No** incluye modelo del dominio, autenticación, roles, catálogo, mapa, comparación, fichas PDF ni importación CSV.
- **Código previo React/FastAPI** en `frontend/` y `backend/`: implementa y prueba (con tokens Firebase simulados y PostgreSQL desechable) las funciones descritas en el README. Se conserva como referencia y evidencia del trabajo previo; **no se ha migrado** a Laravel ni retirado. Su retiro o reutilización se decidirá por bloque.
- No se ejecutarán dos backends como producto final; mientras dure la transición, la evidencia de cada función debe indicar en cuál de las dos bases se obtuvo.

### Acceso

Se usará Firebase Authentication como proveedor de identidad en **un proyecto independiente de TOPWEB**. El servidor (Laravel en la arquitectura objetivo; FastAPI en el código previo) verificará el token y obtendrá el rol de una tabla de usuarios de PostgreSQL. No se copiarán usuarios o credenciales de ATLAS. En la base Laravel esta fase **no está implementada**.

- Roles exclusivos: `consulta` y `administrador`.
- Un usuario no podrá asignarse ni cambiar su rol desde el cliente.
- Las cuentas se provisionarán por un procedimiento administrativo documentado, sin autorregistro público.
- PostgreSQL guardará UID único, nombre, correo y rol; **no guardará contraseñas ni hashes propios** al delegarse la contraseña a Firebase.
- Todas las rutas de datos/administración exigirán identidad y permisos en cualquier entorno.
- El mecanismo de sesión en Laravel (token verificado por petición o sesión de servidor tras verificarlo) se decidirá en la fase de autenticación; si se usan cookies, se aplicará la protección CSRF de Laravel y se documentará.
- El cambio de “rol” entendido como plan en ATLAS no se reutilizará como autorización administrativa.

### Persistencia y dependencias

En la arquitectura objetivo, Laravel consultará PostgreSQL (`pdo_pgsql`) con migraciones de Laravel; el modelo del dominio aún no existe en `laravel/`. El código previo usa SQLAlchemy y Alembic.

Firestore no será fuente de autorización (los roles viven en PostgreSQL). Datos territoriales adicionales, como el bundle de ATLAS, solo entrarán dentro de la ampliación y con procedencia aceptada. Los servicios de catálogo, detalle, comparación, importación y PDF compartirán validaciones del dominio.

### Estructura de destino prevista

```text
laravel/app/               Controladores, servicios, reglas de dominio y modelos Eloquent
laravel/resources/views/   Vistas Blade (catálogo, detalle, comparación, administración, ficha)
laravel/routes/            Rutas web y, si se requiere, /api/v1
laravel/database/          Migraciones y seeders sin datos ficticios publicados
laravel/tests/             Pruebas de arranque, dominio, permisos e integración
docs/                      Decisiones, origen, contratos, manuales y evidencias
frontend/, backend/        Código previo React/FastAPI, conservado hasta decidir su retiro
```

La estructura es prevista y solo existe la base inicial de `laravel/`. Se evitarán carpetas vacías sin responsabilidad o interfaces duplicadas.

## 5. Qué reutilizamos y qué construimos

La tabla describe la reutilización realizada en el código previo React/FastAPI. En la arquitectura Laravel/Blade, lo reutilizable de ATLAS es principalmente diseño visual, textos de procedencia y criterios de dominio; la portabilidad de cada parte se revisará por bloque.

| Área | Se conserva de ATLAS | Se adapta o desarrolla |
| --- | --- | --- |
| Diseño | Tipografías, estilos, botones, paneles, avisos, disposición de acceso y ficha. | Textos, navegación, identidad del proyecto y administración. |
| Frontend | React/Vite, mecanismos de carga/error/cancelación y búsqueda. | Estado y contratos desacoplados de `engine_result/v1`, planes y motor territorial. |
| Mapa | Leaflet, selección A/B y manejo de fallos de teselas. | Solo Celaya; puntos válidos; sin polígonos derivados presentados como límites oficiales. |
| Detalle/comparación | Composición de paneles y tabla. | Tres variables, periodos, metadatos, estados y recuperación tras recargar. |
| Identidad | SDK de acceso Firebase y patrón de verificación de token. | Proyecto separado, cuentas controladas y autorización por rol en servidor. |
| Backend | Patrón FastAPI, errores, esquemas y configuración. | Persistencia PostgreSQL, servicios del nuevo dominio, administración e importador. |
| Ficha | Diseño de Report y estilos de impresión. | PDF real desde servidor, individual y comparativo, con consistencia y paginación comprobadas. |
| Pruebas | Infraestructura de Node, pytest y Playwright. | Casos y fixtures del producto nuevo; los resultados de ATLAS no se trasladan como pruebas TOPWEB. |
| Despliegue | Patrón de build frontend y contenedor backend. | Configuración, BD, recursos, dominio y variables propios; sin depender de servicios ni descargas de ATLAS en ejecución. |

El motor `engine/`, ML, asistente IA, planes y cuotas no forman parte de la primera versión; su incorporación corresponde a la ampliación ATLAS descrita en la sección 3. La matriz detallada y los acoplamientos están en el [análisis previo](base/PROCEDENCIA.md).

## 6. Modelo y reglas del dato

Se mantienen cinco entidades del diseño conceptual:

| Entidad | Contenido y regla principal |
| --- | --- |
| Usuario | UID Firebase único, nombre, correo, rol de servidor y fechas de registro/cambio. Sin password_hash propio. |
| Localidad | ID interno, CVEGEO texto de nueve dígitos, nombre, municipio y coordenadas como par nullable. |
| Indicador | Clave única, descripción, unidad y universo documentado; tres variables iniciales. |
| Fuente | Código único, institución, título, enlace, edición y fecha real de consulta. |
| Observación/Valor | FK a localidad/indicador/fuente, año, conteo entero nullable y estado. |

### Reglas obligatorias

1. No perder ceros de claves ni confundir un ID interno con CVEGEO.
2. Una observación por localidad + indicador + periodo; fuente obligatoria.
3. `DISPONIBLE` exige entero no negativo. `SIN_DATO`, `RESERVADO`, `NO_APLICA` exigen null y fundamento de la fuente. Cero no es faltante.
4. Coordenadas ambas presentes o ambas nulas; no se inventan. Sin ellas, la localidad sigue disponible en lista pero no se dibuja un marcador.
5. No calcular cobertura/ocupación mediante división directa entre variables con universos distintos ni aplicar `VPH_C_ELEC <= VIVPAR_HAB`.
6. Mostrar año de datos separado de fecha de consulta/emisión de ficha. No llamar actuales a datos de 2020.
7. No eliminar fuentes, indicadores o localidades referenciadas por observaciones.
8. Carga de observaciones con ocho columnas; coordenadas en catálogo separado:

```text
clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente
```

9. Validar todas las filas, referencias y duplicados antes de guardar. Importación atómica: un error no deja filas parciales. Conflicto concurrente se resuelve con restricción de BD y respuesta controlada.
10. Los datos ficticios de pruebas no pasan a la publicación ni se rotulan como INEGI.

## 7. Requisitos y evidencia exigible

Se mantienen RF-01 a RF-08 y RNF-01 a RNF-05. Lo siguiente expresa aceptación futura, no resultados actuales.

| ID | Comportamiento exigido | Evidencia de aceptación |
| --- | --- | --- |
| RF-01 | Identidad y roles verificadas por backend. | Sin token 401; consulta intentando administrar 403; admin autorizado; token inválido rechazado. |
| RF-02 | Catálogo/mapa de las 20 localidades. | Búsqueda por nombre/clave, lista consistente, ausencia de coordenadas y fallo de teselas sin bloquear consulta. |
| RF-03 | Detalle trazable. | Tres indicadores con unidad, periodo, fuente, universo y estados; cero/null diferenciados. |
| RF-04 | Comparar A/B. | A≠B, filas equivalentes, periodo solicitado respetado; error de identidad y falta de dato controlados, sin ganador. |
| RF-05 | Fichas individuales y comparativas. | Descarga PDF real desde servidor; mismos contenidos/advertencias que consulta; revisión visual de páginas. |
| RF-06 | Administración. | Formulario y petición directa respetan rol; validaciones, unicidad y borrado referenciado comprobados. |
| RF-07 | CSV. | Lote válido persistido; lote con error/duplicado rechazado sin escritura parcial; reporte de fila/campo. |
| RF-08 | REST. | Contrato documentado y pruebas Postman/integración de éxito y 400/401/403/404/409/415/422 según caso. |
| RNF-01 | Seguridad. | Token/rol en servidor, HTTPS, secretos aislados, validación y salidas seguras; logs sin información sensible. |
| RNF-02 | Rendimiento. | Al menos 95 % de consultas habituales <2 s en escenario de 20 usuarios concurrentes, con entorno/datos/duración fijados; PDF medido aparte. |
| RNF-03 | Usabilidad. | Operación a 360 px sin overflow de página; teclado/foco/errores; recorrido con al menos dos usuarios y dificultades registradas. |
| RNF-04 | Integridad. | FK/unicidad/estado y periodo probados; dataset publicado coincide con fuente aceptada. |
| RNF-05 | Operación. | Health/readiness, registros y respaldo con restauración aislada; identificación de revisión desplegada. |

## 8. Contrato común antes de integrar

Los esquemas de lectura/escritura y errores se documentan con ejemplos ficticios. El [contrato aceptado `/api/v1`](contratos/API-v1.md) y su [OpenAPI](contratos/openapi-v1.yaml) distinguen rutas implementadas de futuras; cualquier cambio al contrato aceptado debe registrar su impacto y volver a revisión del equipo. Variables y proyecto Firebase: [ENTORNOS](base/ENTORNOS.md). Prefijo acordado `/api/v1`; cambiarlo requiere actualizar a todos los consumidores en el mismo acuerdo.

- Catálogo y detalle devolverán identidades, coordenadas válidas o null y observaciones con metadatos.
- Comparación recibirá A, B y año; no sustituirá silenciosamente el año por el “último disponible”.
- Ficha recibirá los mismos identificadores/año que consulta; no dependerá de que un resultado permanezca en memoria React.
- Importación usará multipart; fichas responderán PDF; otros endpoints, JSON. El cliente actual de ATLAS debe admitir los tres casos.
- Administración tendrá recursos explícitamente permitidos; no aceptar nombres de tablas arbitrarios del cliente.
- OpenAPI, colección Postman y fixtures corresponderán al mismo contrato.

## 9. Cumplimiento de la estructura del profesor

| Punto solicitado | Resolución en este planteamiento | Cuándo se acredita |
| --- | --- | --- |
| Definición, objetivos y alcance | Secciones 1–3, con reutilización autorizada y límites. | Revisión documental del equipo y ajustes derivados del rubro. |
| Requisitos funcionales/no funcionales | Secciones 6–8 y RF/RNF existentes conciliados. | Diseño primero; pruebas de aplicación después. |
| Cronograma | Documento de coordinación compartido por separado, fuera del repositorio. | Calendario acordado con el equipo. |
| Recursos | Tres integrantes, base ATLAS, stack/BD/herramientas, entorno aislado. | Preparación reproducible y recursos disponibles. |
| Metodología | Kanban, PR, revisión, evidencia y aceptación de bloque. | Registro continuo, no solo declaración de Scrum. |
| Requisitos detallados de usuario/técnicos | Casos y contratos comunes; consulta al rubro. | Trazabilidad de RF a vista/API/prueba. |
| Arquitectura | Laravel/Blade/PostgreSQL (objetivo; base parcial en `laravel/`), Firebase de identidad separado; React/FastAPI como código previo. | Documentación conciliada y servicios verificados en la base Laravel. |
| Prototipos | Vistas ATLAS adaptadas al flujo TOPWEB, incluidas admin y ficha conjunta. | Inventario y prototipo revisado antes de conectar datos. |
| Código fuente | Base conservada y adaptación en repositorio TOPWEB. | Historial de cambios propios y procedencia explícita. |
| Control de versiones | Ramas por bloque, PR y revisiones. | Commit/PR verificable, sin atribución falsa de contribuciones. |
| Entornos | Desarrollo, pruebas y producción separados. | Arranque limpio y ausencia de conexiones al ATLAS productivo. |
| Pruebas y herramientas | Node/pytest/Playwright/Postman/carga. | Resultados de TOPWEB por tipo; Selenium/JUnit eran ejemplos, no obligación. |
| Corrección de errores | Incidencia, reproducción, responsable, corrección y regresión. | Caso reproducible y resultado posterior, no cierre por merge solamente. |
| Implementación/configuración | Contenedor/BD/HTTPS/variables y publicación propia. | Revisión pública identificada y recorrido real comprobado. |
| Manuales | Guía de instalación/desarrollador y uso/admin/datos. | Un integrante sigue instrucciones desde clon limpio; manual refleja versión final. |
| Mantenimiento/monitoreo | Salud de BD/API, logs, backups y revisión de dependencias. | Comprobaciones operativas y responsables asignados. |
| Respaldo del rubro | Expediente documental sectorial elaborado con fuentes oficiales y análisis trazable. | Sustenta pertinencia temática y contexto institucional; no incluye entrevista/encuesta ni atribuye demanda a profesionales. No consta que el docente lo haya revisado o aceptado. |
