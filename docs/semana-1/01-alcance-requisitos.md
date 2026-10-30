# Alcance y requisitos — borrador para revisión

Responsable principal: Omar; revisión de interfaz: Andres; revisión de datos: Jesus.

## Problema, usuario y utilidad

El sistema reunirá información demográfica y habitacional por localidad para comparar dos ubicaciones con criterios equivalentes y generar una ficha con fuentes. El usuario inicial previsto es un estudiante o persona que prepara un diagnóstico comparativo. La necesidad concreta y utilidad de los indicadores deben contrastarse con un profesionista o con fuentes pertinentes del rubro.

Ejemplo previsto: consultar dos localidades, identificar sus diferencias de población y vivienda y documentar los antecedentes con su periodo y procedencia. No se determina aptitud para construir ni riesgo territorial.

## Incluido en la primera versión

- 20 localidades del municipio de Celaya; lista por seleccionar y justificar.
- Indicadores iniciales de ITER 2020: `POBTOT`, `VIVPAR_HAB` y `VPH_C_ELEC`.
- Catálogo y mapa de puntos de localidades, detalle, comparación A/B y ficha PDF.
- Dos roles: consulta y administrador; formularios y carga CSV de estructura fija.
- Fuente, periodo, unidad y estado del dato visibles. Los datos de 2020 no se presentarán como mediciones actuales.

Fuera: cobertura estatal, análisis de predios, dictámenes, permisos, modelos de riesgos, ML, suscripciones y recomendación automática de una localidad ganadora.

## Funcionales de referencia

| ID | Requisito | Criterio para revisar el diseño en semana 1 |
| --- | --- | --- |
| RF-01 | Autenticación y autorización por rol. | Se distingue qué podrá hacer cada rol y dónde se exigirá autorización. |
| RF-02 | Catálogo y mapa de localidades. | Boceto con búsqueda y selección desde lista o mapa. |
| RF-03 | Detalle con información trazable. | Indicadores con unidad, fuente, periodo y estado. |
| RF-04 | Comparación de dos localidades distintas. | Mismos indicadores; diferencias de periodo advertidas; sin ganador. |
| RF-05 | Ficha PDF individual o comparativa. | Se define su contenido: localidades, indicadores, fuente, periodo y faltantes. |
| RF-06 | Administración de localidades, indicadores, fuentes y valores. | Boceto administrativo y entidades correspondientes. |
| RF-07 | Carga CSV validada. | Contrato preliminar con claves, tipos, duplicados y estados; sin importador ejecutable. |
| RF-08 | API REST con respuestas coherentes. | Operaciones previstas descritas en arquitectura; no endpoints implementados. |

## No funcionales de referencia

Se mantienen las metas de la propuesta: credenciales con hash, permisos en servidor, CSRF para formularios, validación de entradas, secretos fuera de Git y HTTPS; interfaz a 360 px; respaldo/restauración y disponibilidad observable. Rendimiento propuesto para etapas posteriores: 95 % de consultas habituales por debajo de 2 s con 20 usuarios concurrentes y conjunto de prueba fijado; PDF por separado. Son objetivos por verificar, no resultados.

## Reglas del dato

1. Cero es un valor; falta de información, reservado o no aplicable son estados diferentes.
2. Toda observación referencia localidad, indicador, fuente y periodo.
3. Comparar cantidades con igual definición y unidad; mostrar las diferencias de periodo.
4. Mantener claves oficiales como texto, conservando ceros iniciales.
5. Las conclusiones del respaldo profesional pueden proponer ajustes; no cambian automáticamente el alcance.

## Preguntas que el equipo debe cerrar

- ¿Qué diagnóstico o trabajo específico respalda la consulta? ¿Quién lo necesita?
- ¿Los tres indicadores iniciales son suficientes para ese uso?
- ¿Qué criterio documentado seleccionará las 20 localidades?
- ¿Qué evidencia del rubro se presentará al profesor y qué queda pendiente?
