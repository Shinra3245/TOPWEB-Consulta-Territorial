# Contexto técnico para agentes

Leer primero `README.md`, `docs/DEFINICION.md` y las guías de `docs/base/`. La definición distingue arquitectura objetivo y funcionalidades implementadas. Los documentos de `docs/semana-1/` son antecedentes: no reintroducir Laravel, contraseñas propias ni autenticación por sesión del diseño anterior.

## Estado y arquitectura

Consulta Territorial:20 localidades de Celaya, municipio11007, tres conteos ITER2020 (`POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`). Frontend React/Vite/Leaflet y backend FastAPI ejecutables; PostgreSQL/SQLAlchemy/Alembic e identidad Firebase independiente son objetivos todavía pendientes. No existe login real, dataset cargado, administración, comparación, CSV ni PDF funcionales.

`/api/v1/health` responde200; ready/localidades/fuentes responden503 `NOT_CONFIGURED`. No convertir esas respuestas en éxitos simulados. El módulo provisional de autenticación rechaza acceso y no acredita verificación de tokens. Los roles futuros se resuelven en servidor, nunca mediante una selección del cliente.

## Reglas del dominio

CVEGEO se conserva como texto de nueve dígitos. Cero es válido; estados no disponibles exigen null. Coordenadas como par válido o ambas nulas; nunca inventar puntos. Una observación por localidad/indicador/periodo, con fuente. No calcular porcentajes de universos distintos ni emitir ganador, riesgo o aptitud para construir. El CSV histórico requiere contrastación y aceptación antes de cargarlo. Fixtures solo en pruebas.

## Comprobación y límites

Frontend: `cd frontend`, `npm ci`, `npm test`, `npm run build`. Backend: crear entorno virtual e instalar `backend/requirements-dev.txt`; desde raíz ejecutar `python -m pytest tests/backend`. Arranque y puertos: README. No usar las pruebas de ATLAS como evidencia de este proyecto.

Conservar atribución de ATLAS y no modificar su repositorio ni usar sus secretos o servicios. No subir `.env`, claves, dependencias o builds. Mantener documentación técnica coherente con el código. Los planes, cronogramas, reparto de personas y checklists se reciben por separado: no incorporarlos al repositorio. Implementar únicamente el encargo recibido, sin inferir autorización para completar todo el producto desde esta descripción.
