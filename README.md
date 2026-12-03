# Consulta Territorial — TOPWEB

Sistema académico para consultar y comparar tres indicadores demográficos y habitacionales de 20 localidades de Celaya (ITER 2020). El profesor aceptó la idea y permite reutilizar ATLAS, según lo comunicado por el equipo. El respaldo profesional o sectorial continúa pendiente.

## Estado de implementación · 28 de noviembre de 2026

Base ejecutable en preparación sobre `base/adaptacion-atlas`: React/Vite/Leaflet y FastAPI separados, con configuración propia. Es una **derivación selectiva**, no un fork completo ni una aplicación terminada. Se conserva el historial documental de TOPWEB. No se modifica ATLAS.

Estado, catálogo y mapa consultan la API. Desde T07 el backend implementa catálogo, fuentes, detalle y comparación protegidos con ID token Firebase y rol en PostgreSQL, y un cargador del dataset T02 (`python -m app.services.carga_dataset`, ver `backend/README.md`). El frontend incluye inicio y cierre de sesión con Firebase (correo/contraseña) cuando el entorno define las variables `VITE_FIREBASE_*`, y envía el Bearer en catálogo y fuentes solo con sesión. **El proyecto Firebase independiente `consulta-territorial-topweb` existe (según el equipo), pero este repositorio no contiene sus variables y no se ha probado un inicio de sesión real, un token real ni el recorrido en navegador**; sin configuración la interfaz lo avisa y recibe 401 «Requiere acceso». La pantalla de acceso no asigna ni interpreta roles, y la comparación permite elegir dos localidades pero no muestra observaciones. Desde T09 el backend expone la administración (CRUD de localidades, indicadores, fuentes y observaciones) y la importación CSV atómica bajo `/api/v1/admin/*` solo para el rol `administrador`; **el frontend aún no usa la administración ni la importación CSV** (siguen siendo una maqueta con controles deshabilitados en `#/prototipos`). Desde T08 el frontend muestra el detalle y la comparación A/B del periodo 2020 con las rutas reales y descarga las fichas PDF (individual y comparativa) con el Bearer, solo con sesión; esto se verificó con tokens simulados, no con un inicio de sesión Firebase real. El dataset se carga solo en la base que cada persona configure (nada viene precargado); no hay PostgreSQL de despliegue ni se ha probado Firebase real (los tests usan tokens simulados); la interfaz de administración, de importación y el PDF no son funcionales. El mapa no presenta polígonos calculados como límites oficiales.

## Arranque local

Requisitos: Node >=22.12, Python 3.11 o superior (las pruebas pasaron con 3.11, 3.12 y 3.14; ver [verificación](docs/base/VERIFICACION.md)). Dos terminales desde el repositorio:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-dev.txt
.venv/bin/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8018
```

```bash
cd frontend
npm ci
npm run dev
```

Abrir http://127.0.0.1:5188. Vite redirige `/api` al backend en 8018. No se necesitan credenciales de ATLAS. Consultar ejemplos de configuración y [backend](docs/base/BACKEND.md), [frontend](docs/base/FRONTEND.md).

## Documentación del proyecto

- [Definición, arquitectura, modelo, requisitos y criterios de aceptación](docs/DEFINICION.md).
- [Contrato HTTP `/api/v1` (aceptado por el equipo; operaciones futuras aún sin implementar)](docs/contratos/API-v1.md) y [OpenAPI](docs/contratos/openapi-v1.yaml).
- [Entornos, variables y Firebase independiente](docs/base/ENTORNOS.md).
- [Procedencia de ATLAS](docs/base/PROCEDENCIA.md).
- [Guía backend](docs/base/BACKEND.md) y [guía frontend](docs/base/FRONTEND.md).
- [Recorrido de interfaz propuesto por Andrés (borrador de diseño)](docs/prototipos/andres.md).
- [Verificación de la base](docs/base/VERIFICACION.md).
- [Antecedentes técnicos y bocetos](docs/semana-1/README.md).
- [Propuesta original entregada](docs/referencia/propuesta-entregada.pdf) y [versión editable](docs/referencia/propuesta-editable.docx).
- [Reglas de contribución](CONTRIBUTING.md).

Los planes de trabajo, cronogramas, asignaciones individuales y checklists del equipo se comparten por separado. Este repositorio contiene código y contexto técnico. Los antecedentes de octubre no sustituyen la definición vigente; el CSV documental todavía requiere aceptación y no está cargado en el sistema.

Repositorio: https://github.com/Shinra3245/TOPWEB-Consulta-Territorial. Origen permitido: https://github.com/Shinra3245/ATLAS, revisión `9047da8dc27a5753235cb2e717cd45a8fc2182a2`.

La base se preparó con asistencia de Codex, Claude y Antigravity. Se conserva la procedencia y se distingue reutilización de desarrollo propio.
