# Evaluación de herramientas — aporte de Andrés

Fecha de consulta de precios y documentación: 3 de diciembre de 2026. Esta es una evaluación para discutir con Jesús y el equipo; **no reserva servicios ni decide por los demás**. Importes en USD, sujetos a cambios, impuestos, uso y región.

## Recomendación breve

1. Mantener PostgreSQL en Docker Compose para desarrollo y pruebas; ya está reproducido en este repositorio.
2. Para una publicación académica con base administrada, evaluar Supabase Pro si el equipo aprueba un gasto recurrente y asigna responsable de BD. El plan Free sirve para una demostración corta, pero sus proyectos se pausan tras una semana de inactividad y no incluye backups automáticos.
3. Para alojar la aplicación completa, comparar Vercel para el frontend estático + un backend separado, frente a Coolify en un VPS usando el Compose existente. Coolify encaja con el backend Docker, pero exige que el equipo opere servidor, firewall, actualizaciones, backups y restauración. No seleccionar sin presupuesto y responsable de operación.
4. Conservar ReportLab, pytest, `node:test`, Chromium headless y Postman/Newman: ya forman parte de la solución verificada. No sumar Playwright, Prometheus o Grafana hasta que exista un entorno publicado y un requisito que lo justifique.

## Comparación por decisión

| Área | Alternativa | Encaje y coste/limitación observada | Recomendación para el equipo |
|---|---|---|---|
| PostgreSQL local/pruebas | PostgreSQL 17 con Docker Compose | Ya existe en `compose.yaml` y `docs/base/DOCKER.md`; separa la base de demostración de la base simulada y reproduce migración, carga y persistencia. Coste de licencia $0; requiere Docker y recursos locales. | Mantener como estándar local/CI. No requiere decisión adicional. |
| PostgreSQL alojado | Supabase Free / Pro | Free: $0, 500 MB y pausa tras 1 semana inactiva; sin backup automático. Pro: desde $25/mes, primer proyecto incluido, 8 GB de disco y backup diario por 7 días; uso extra puede cobrar aparte. Supabase provee PostgreSQL administrado, no aloja por sí mismo FastAPI y React. | Supabase Pro es la opción administrada más directa si hay presupuesto y se demuestra conexión SSL, migración, backup y restauración. Free solo para demo no crítica. Comparar con PostgreSQL en VPS antes de pagar. |
| Despliegue | Vercel + servicio separado para FastAPI | Vercel Hobby $0; Pro $20/mes con crédito de uso incluido de $20. Sirve para el frontend estático; FastAPI y PostgreSQL necesitan destino aparte, así que el costo y la operación no son el total del sistema. | Buena ruta si se quiere minimizar la operación del frontend y el equipo consigue/elige hosting del backend. Revisar límites del plan y consumo proyectado. |
| Despliegue | Coolify autohospedado + VPS | Coolify no cobra licencia en modalidad autohospedada; el VPS sí tiene costo. Documenta mínimo de 2 CPU, 2 GB RAM y 10 GB disco. El equipo opera OS, Coolify, firewall, TLS, secretos, backups y recuperación. El Compose ya ayuda a desplegar servicios, pero hay que adaptar configuración productiva. | Opción coherente con Docker y una sola infraestructura si Omar asume operación y hay presupuesto/servidor. No tratar Coolify como servicio de hosting gratuito. |
| PDF | ReportLab | Ya instalado (`backend/requirements.txt`) y genera ambos PDFs desde la lectura del backend; T10 documenta paginación, fuentes, metadatos y límites. | Mantener. Cambiar de biblioteca no agrega valor al alcance actual; revisión visual de salida es más importante. |
| Pruebas | pytest + `node:test` + scripts de integración + Chromium headless | Ya ejercitan API, reglas, cliente real, frontend, permisos simulados y PostgreSQL desechable. Los límites de Firebase real están documentados. Playwright es una alternativa completa multi-navegador, pero introducirlo añade dependencias y mantenimiento al arnés actual. | Mantener herramientas actuales para este corte. Si el equipo requiere E2E mantenible en CI, evaluar Playwright en un bloque separado, sin migrar pruebas a ciegas. |
| Pruebas API | Postman + Newman | Colección versionada sin secretos; Newman ya ejecutó flujos automatizados. | Mantener para revisión manual y automatización de contrato. |
| Monitoreo | Logs/health/readiness existentes; Prometheus + Grafana como siguiente nivel | Prometheus recopila series temporales y Grafana las visualiza; requerirían exponer métricas, retención, alertas, almacenamiento y responsables. No hay entorno de operación publicado donde validarlos. Grafana Cloud ofrece nivel gratuito limitado, pero envía telemetría a un tercero y hay que acordar datos/retención. | Para la entrega académica inicial, health/readiness y logs sin secretos más comprobación externa de disponibilidad; definir proveedor/responsable. Añadir Prometheus/Grafana solo si se necesita métricas/alertas y se puede operar. |

## Condiciones que debe cerrar el equipo

- Presupuesto mensual máximo y si se acepta un servicio de pago.
- Responsable con acceso para despliegue, dominio, secretos, backups y recuperación.
- Dónde vivirá FastAPI y PostgreSQL; frontend estático y API deben tener HTTPS, CORS exacto y variables separadas.
- Confirmar la política de pausa/backup/retención de la BD elegida con la cuenta que realmente se usará.
- Elegir qué disponibilidad/alertas demostrar; los health checks locales no son monitoreo de producción.

No se crearon cuentas, proyectos, bases, dominios, claves ni despliegues durante esta evaluación. La elección final, disponibilidad de cuentas y aceptación de costos corresponden al equipo.

## Fuentes oficiales consultadas

- [Supabase: precios y límites](https://supabase.com/pricing) (Free, Pro, backups y límites de uso).
- [Vercel: planes y precios](https://vercel.com/pricing) (Hobby y Pro; precios USD sin impuestos aplicables).
- [Coolify: requisitos de autohospedaje](https://coolify.io/docs/start-with-self-hosted) y [responsabilidades Cloud/autohospedado](https://coolify.io/docs/choose-your-path).
- [ReportLab: guía de generación PDF](https://docs.reportlab.com/reportlab/userguide/ch1_intro/).
- [Playwright: documentación de pruebas E2E](https://playwright.dev/docs/intro).
- [Prometheus: conceptos y modelo de métricas](https://prometheus.io/docs/introduction/overview/).
- [Grafana: inicio y alternativas de alojamiento](https://grafana.com/docs/grafana/latest/fundamentals/getting-started/).
