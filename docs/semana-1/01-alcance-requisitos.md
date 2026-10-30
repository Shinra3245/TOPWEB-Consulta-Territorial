# Alcance y requisitos técnicos

Responsable: Omar Gadiel Bolaños García. Fecha: 30 de octubre de 2026.

**Estado: diseño técnico preparado para revisión de semana 1.** La revisión cruzada con Andres y Jesus y el respaldo del rubro siguen pendientes. Este documento especifica el sistema futuro; no acredita funcionamiento, mediciones ni validación profesional.

## 1. Problema, usuario y utilidad

Se propone reunir información demográfica y habitacional de localidades de Celaya para consultar sus fuentes, comparar dos localidades y obtener una ficha. El usuario previsto es un estudiante o persona que prepara un diagnóstico comparativo y necesita conservar la procedencia y el periodo de los datos.

Ejemplo: el usuario seleccionará dos localidades, consultará sus cantidades de población y vivienda y descargará una ficha con fuentes y faltantes para documentar antecedentes de su estudio. La necesidad concreta y la pertinencia de los indicadores deben contrastarse con un profesionista o evidencia del rubro; no se presentan como necesidades ya verificadas. Véase [respaldo profesional](05-respaldo-profesional.md).

## 2. Alcance y límites

- Primera versión: 20 localidades de Celaya, Guanajuato; clave municipal `11007`. La selección y aceptación de los datos se coordinarán con Jesus.
- Tres indicadores iniciales de ITER 2020: `POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`.
- Catálogo/mapa de puntos, detalle, comparación A/B, ficha PDF, administración y carga CSV de estructura fija.
- Dos perfiles: `consulta` y `administrador`. Laravel + Blade + PostgreSQL como arquitectura prevista.
- Periodo, unidad, fuente y estado visibles. Un dato de 2020 no se mostrará como medición actual.

Fuera de la primera versión: dictámenes de construcción, permisos, evaluación de riesgos, análisis de predios, cobertura estatal, ML, pagos y selección automática de una localidad ganadora. No se incorpora registro público de usuarios ni OAuth; la provisión de cuentas se resolverá en la implementación administrativa.

**Alcance de esta entrega:** requisitos y diseño conceptual. No incluye aplicación, migraciones, SQL ejecutable, importador ni endpoints funcionando.

## 3. Requisitos funcionales

Se conservan los identificadores RF-01 a RF-08 de la propuesta. Las pruebas indicadas son criterios de aceptación futuros, no pruebas ejecutadas en semana 1.

| ID / actor | Entrada y resultado esperado | Criterio de aceptación futura |
| --- | --- | --- |
| RF-01 · Usuario | Correo y contraseña → sesión y permisos del perfil. | Credenciales incorrectas no abren sesión; `consulta` no puede administrar. La contraseña se almacena como hash y nunca se devuelve en respuestas. |
| RF-02 · Consulta/admin | Nombre o selección en lista/mapa → catálogo y localidad elegida. | Búsqueda consistente; localidades sin coordenadas se conservan en la lista con advertencia y no generan un marcador inventado. |
| RF-03 · Consulta/admin | Identificador de localidad → detalle de los tres indicadores. | Cada fila muestra cantidad o etiqueta de estado, unidad, periodo y fuente. `RESERVADO` no se convierte en cero. |
| RF-04 · Consulta/admin | Localidades A y B distintas → comparación con filas equivalentes. | A = B se rechaza con 422; misma definición/unidad por fila; periodos distintos se advierten; sin ganador automático. |
| RF-05 · Consulta/admin | Localidad o comparación → ficha PDF. | El contenido y las advertencias coinciden con la consulta utilizada; incluye fuentes, periodos y faltantes. Se evalúa consistencia de contenido, no igualdad binaria de archivos PDF. |
| RF-06 · Administrador | Formularios → gestión de localidades, indicadores, fuentes y valores. | Autorización en servidor; referencias válidas; rechazo de eliminación de catálogos que tengan valores asociados. |
| RF-07 · Administrador | CSV de ocho columnas → validación e importación del lote. | Archivo inválido informa fila/campo y no guarda registros parciales; no crea fuentes o localidades desconocidas automáticamente. |
| RF-08 · Usuario según permiso | Petición REST → JSON o descarga PDF según contrato. | La API distingue éxito, entradas inválidas, ausencia de sesión, prohibición y recurso inexistente; no expone hashes, secretos ni errores internos. |

### Historias de usuario

- Como usuario de consulta, quiero localizar una localidad para revisar sus indicadores y su procedencia.
- Como usuario de consulta, quiero comparar A/B y obtener una ficha para documentar mi diagnóstico.
- Como administrador, quiero mantener catálogos e importar observaciones para publicar datos consistentes.

## 4. Matriz de permisos

La pantalla de acceso es pública. Las consultas del catálogo y de la API requieren sesión. El administrador también puede consultar.

| Operación | Sin sesión | Consulta | Administrador |
| --- | --- | --- | --- |
| Abrir pantalla de acceso | Sí | Sí | Sí |
| Catálogo, mapa, detalle y comparación | No | Sí | Sí |
| Descargar ficha | No | Sí | Sí |
| Gestionar catálogos y valores | No | No | Sí |
| Importar CSV | No | No | Sí |

En API, ausencia de sesión: 401; sesión sin permiso: 403. En navegación web, falta de sesión redirige al acceso; falta de permiso devuelve 403. Ocultar un botón no sustituye el control del servidor.

## 5. Reglas de negocio y errores

1. **Geografía:** claves de localidad como texto de nueve dígitos, conservando ceros; pertenencia al catálogo autorizado de Celaya. Verificar la fuente antes de publicar.
2. **Coordenadas:** latitud/longitud se registran juntas o ambas nulas. Sin coordenadas, mostrar “Coordenadas no registradas”, sin afirmar que la fuente carece de ellas hasta comprobarlo.
3. **Observaciones:** una por localidad + indicador + periodo. Fuente obligatoria; unidad y definición se obtienen del indicador.
4. **Estado y valor:** `DISPONIBLE` exige entero no negativo; `SIN_DATO`, `RESERVADO` y `NO_APLICA` exigen valor nulo y una etiqueta visible. Los estados deben corresponder a la evidencia de la fuente.
5. **Comparación:** A y B distintas; mismo indicador y unidad por fila. Si falta una observación, mostrar `SIN_DATO` sin inventar una medición ni persistirla automáticamente. Mostrar siempre la fuente; advertir periodos diferentes.
6. **Universos:** presentar conteos absolutos con su definición. No obtener ocupación ni cobertura por división directa entre los tres indicadores: sus universos censales no son equivalentes. No imponer `VPH_C_ELEC <= VIVPAR_HAB`.
7. **Importación:** validar todo el lote antes de guardar; persistencia atómica. Duplicados dentro del archivo o contra una observación existente se rechazan; las correcciones se realizarán mediante edición administrativa explícita.
8. **Errores:** identificador malformado o parámetro ausente: 422; recurso bien formado inexistente: 404; conflicto de unicidad o borrado referenciado: 409. JSON inválido: 400; tipo de contenido no admitido: 415. Errores internos: 500 con mensaje controlado, sin traza al cliente.

## 6. Requisitos no funcionales

Se conserva la numeración de la propuesta entregada. Todas son metas por comprobar durante implementación/pruebas.

| ID | Meta futura | Evidencia prevista |
| --- | --- | --- |
| RNF-01 · Seguridad | Hash de contraseñas, permisos en servidor, protección CSRF para escrituras por sesión, entradas validadas, secretos fuera de Git y HTTPS. | Casos de acceso/permiso y revisión de configuración. Consultas parametrizadas y salida escapada; validar entradas por sí solo no garantiza evitar SQLi/XSS. |
| RNF-02 · Rendimiento | Al menos 95 % de consultas de catálogo/detalle/comparación por debajo de 2 s con 20 usuarios concurrentes y un conjunto fijado. PDF se medirá por separado. | Prueba posterior con entorno, datos, duración y resultados documentados. |
| RNF-03 · Usabilidad | Interfaz legible y operable a 360 px, sin desbordamiento horizontal de página; etiquetas y errores comprensibles. | Revisión del navegador y recorrido posterior con al menos dos usuarios. |
| RNF-04 · Integridad | Fuentes/periodos trazables, unicidad de observaciones y diferenciación entre cero y faltantes. | Casos de validación y restricciones de base de datos. |
| RNF-05 · Operación | Configuración reproducible, registros de errores, comprobación de salud y respaldo restaurable. | Restauración en pruebas y registro de disponibilidad; sin afirmar resultados actuales. |

## 7. Revisión documental y dependencias

Hoy se revisan correspondencias entre RF, permisos, campos y contratos del [modelo de datos](02-modelo-datos.md). La [matriz del entregable](08-entregable-omar.md) define casos de aceptación para la implementación posterior.

- **Jesus:** corrección/aceptación de cifras, estados y procedencia; definición de universos; selección y coordenadas de las 20 localidades. Se conserva como dependencia abierta sin modificar su documento o CSV.
- **Andres:** consistencia de pantallas, ficha, mensajes de error, periodos y localidades sin coordenadas.
- **Equipo/profesor:** evidencia del rubro y decisión sobre la utilidad específica. No se atribuye revisión cruzada ni respaldo profesional concluido.
