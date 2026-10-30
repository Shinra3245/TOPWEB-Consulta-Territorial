# Consulta territorial — TOPWEB

Proyecto académico nuevo para consultar y comparar información demográfica y habitacional de localidades de Celaya, Guanajuato.

La idea fue aceptada por el profesor, según lo comunicado por el equipo. La observación pendiente es respaldar su utilidad con un profesionista o con evidencia verificable de las necesidades del rubro. No existe todavía una validación profesional concluida.

## Estado actual

**Semana 1: definición, análisis y diseño inicial. Entrega prevista: viernes 30 de octubre de 2026.**

Este repositorio contiene bases documentales y bocetos preparados con asistencia para iniciar el trabajo. Cada integrante deberá revisar y completar su parte y registrar su contribución real. Los borradores no acreditan trabajo individual ya realizado ni un sistema implementado.

No se incluyen aplicación Laravel, migraciones ejecutables, autenticación funcional, datos territoriales cargados ni despliegue. Esas actividades corresponden a etapas posteriores y requieren continuar el proyecto fuera del alcance actual.

## Empezar por aquí

1. [Plan y reparto de semana 1](docs/semana-1/README.md).
2. [Alcance y requisitos](docs/semana-1/01-alcance-requisitos.md).
3. [Modelo conceptual y diccionario](docs/semana-1/02-modelo-datos.md).
4. [Flujo y cuatro bocetos](docs/semana-1/03-diseno-interfaz.md).
5. [Fuentes y calidad](docs/semana-1/04-fuentes-calidad.md).
6. [Respaldo profesional y necesidades del rubro](docs/semana-1/05-respaldo-profesional.md).
7. [Backlog y criterios de aceptación](docs/semana-1/06-backlog.md).
8. [Borrador del informe del viernes](docs/semana-1/07-informe-viernes.md).
9. [Propuesta entregada al profesor](docs/referencia/propuesta-entregada.pdf).

## Equipo y responsabilidades

| Integrante | Responsabilidad en semana 1 |
| --- | --- |
| Omar Gadiel Bolaños García | Requisitos técnicos, arquitectura inicial, modelo conceptual y diccionario. |
| Monjaras Ortega Andres | Flujo de navegación, bocetos y revisión de requisitos de interfaz. |
| Elguera Tovar Jesus Alejandro | Inventario de fuentes, selección de datos por verificar y criterios de calidad. |
| Equipo completo | Validación del problema, respaldo del rubro, revisión cruzada e informe del viernes. |

Las tareas y documentos iniciales no equivalen a asignaciones de GitHub; faltan los nombres de usuario de los colaboradores. El propietario podrá invitarlos desde Settings → Collaborators.

## Referencia conceptual: ATLAS

ATLAS orienta el patrón de consulta, comparación, fuentes, faltantes y ficha. La referencia remota es [Shinra3245/ATLAS](https://github.com/Shinra3245/ATLAS). En el equipo del coordinador se encuentra en `/home/omarbolanos/Documentos/INNOVATEC 2026 TECNOLOGIAS EMERGENTES/ATLAS`.

Este proyecto tiene alcance, repositorio y desarrollo propios. No se copian código, datasets ni resultados de ATLAS; sus evidencias no prueban el funcionamiento de este proyecto. La comparación no emitirá dictámenes de construcción, calificaciones de seguridad ni un ganador automático.

## Alcance de la primera versión aprobada

20 localidades de Celaya; población total, viviendas particulares habitadas y viviendas particulares habitadas con energía eléctrica; catálogo/mapa, detalle, comparación A/B, ficha PDF y administración por roles. Selección de localidades y utilidad de indicadores: por revisar en semana 1.

La arquitectura prevista es Laravel + Blade + PostgreSQL, Composer y NPM/Vite. Esta semana se documenta su diseño; no hay una aplicación que instalar o ejecutar.

## Colaboración

Consultar [CONTRIBUTING.md](CONTRIBUTING.md). El repositorio se inicia privado. No incluir credenciales, información personal de entrevistados ni evidencias privadas. La propuesta conserva los datos académicos proporcionados por los integrantes.
