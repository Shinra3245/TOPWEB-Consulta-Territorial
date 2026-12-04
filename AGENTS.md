# Contexto técnico para agentes

## Ancla académica obligatoria

Leer primero [la consigna explícita del profesor](docs/referencia/CONSIGNA-PROFESOR.md) y la propuesta entregada. Toda revisión de requisitos, checklist o plan debe partir de ambas y distinguir texto docente, compromisos de la propuesta, decisiones del equipo y ampliaciones. No afirmar que el profesor exige webhooks, ML o una plataforma concreta: no aparecen como exigencia explícita en la consigna recibida. Mantener esta referencia y registrar aclaraciones posteriores con fuente y fecha.

Leer primero `README.md`, `docs/DEFINICION.md` y las guías de `docs/base/`. La definición distingue arquitectura objetivo y funcionalidades implementadas. Los documentos de `docs/semana-1/` son antecedentes: no reintroducir contraseñas propias ni hashes de contraseña; la identidad es Firebase.

## Estado y arquitectura

Consulta Territorial: 20 localidades de Celaya, municipio 11007, tres conteos ITER 2020 (`POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`). **Arquitectura objetivo acordada: Laravel/Blade + PostgreSQL**, Firebase Authentication como identidad y publicación prevista en Render/Cloudflare; la propuesta académica entregada prevalece sobre el estado anterior documentado.

- `laravel/`: implementación objetivo con portada Blade, `/acceso`, `/consulta`, `/administracion`, `/salud`, `/salud/bd`, modelo relacional PostgreSQL (`laravel/docs/MODELO.md`), middleware Firebase/roles (`laravel/docs/AUTENTICACION.md`), cargador T02 (`laravel/docs/CARGA-T02.md`), API de lectura (`laravel/docs/API-LECTURA.md`), fichas PDF (`laravel/docs/FICHAS-PDF.md`), administración CRUD (`laravel/docs/API-ADMIN.md`) e importación CSV atómica (`laravel/docs/IMPORTACION-CSV.md`). Probado localmente **solo con tokens simulados y PostgreSQL desechable**; el recorrido autenticado completo con Firebase real en despliegue sigue pendiente.
- `frontend/` (React/Vite/Leaflet) y `backend/` (FastAPI/SQLAlchemy/Alembic): **código previo** conservado como referencia. Sus ensayos (T12, T13, T15) no acreditan automáticamente a Laravel; no retirarlo sin encargo.

No probado en operación real: recorrido autenticado completo con Firebase real (`consulta-territorial-topweb`), usuarios humanos, cifrado pooler–PostgreSQL, respaldo operativo y ensayo de carga sobre Laravel. Detalle y límites: README, `docs/base/MATRIZ-RF-RNF.md` y `docs/base/VERIFICACION.md`.

La primera versión académica (`docs/DEFINICION.md` §3) excluye ML, riesgos y suscripciones. La incorporación de todas las pantallas y funciones de ATLAS y un flujo de fuentes y ML está **solicitada como alcance adicional posterior**, no implementada: avanzar por inventario, validación, permisos, procedencia de datos y viabilidad; no prometer predicciones. Nunca usar credenciales, usuarios ni servicios de ATLAS.

Los roles se resuelven en el servidor desde la tabla `usuarios` por UID, nunca por una selección del cliente. No presentar pruebas con tokens simulados como validación de Firebase real. Las reglas CSV (2 MiB, 20 000 filas, BOM, 100 errores, solo `DISPONIBLE`) son provisionales, pendientes de acuerdo del equipo y no aceptadas.

## Reglas del dominio

CVEGEO se conserva como texto de nueve dígitos. Cero es válido; estados no disponibles exigen null. Coordenadas como par válido o ambas nulas; nunca inventar puntos. Una observación por localidad/indicador/periodo, con fuente. No calcular porcentajes de universos distintos ni emitir ganador, riesgo o aptitud para construir. El CSV histórico requiere contrastación y aceptación antes de cargarlo. Fixtures solo en pruebas.

## Comprobación y límites

Laravel: `cd laravel`, `composer install`, `vendor/bin/phpunit`, `vendor/bin/pint --test` (ver `laravel/README.md`). Código previo, pasos completos en `docs/base/GUIA-REPRODUCIBLE.md`. Frontend: `cd frontend`, `npm ci`, `npm test`, `npm run build`. Backend: entorno virtual con `backend/requirements-dev.txt`; desde la raíz `python -m pytest tests/backend`. Enlaces de los `.md`: `python -I scripts/verificar_enlaces_docs.py`. No usar las pruebas de ATLAS como evidencia de este proyecto.

Conservar atribución de ATLAS y no modificar su repositorio ni usar sus secretos o servicios. No subir `.env`, claves, dependencias o builds. Mantener documentación técnica coherente con el código. Los planes, cronogramas, reparto de personas y checklists se reciben por separado: no incorporarlos al repositorio. Implementar únicamente el encargo recibido, sin inferir autorización para completar todo el producto desde esta descripción.
