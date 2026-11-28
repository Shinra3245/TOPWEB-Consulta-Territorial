# Consulta Territorial — TOPWEB

Sistema académico para consultar y comparar tres indicadores demográficos y habitacionales de 20 localidades de Celaya (ITER 2020). El profesor aceptó la idea y permite reutilizar ATLAS, según lo comunicado por el equipo. El respaldo profesional o sectorial continúa pendiente.

## Estado al 18 de noviembre de 2026

Base ejecutable en preparación sobre `base/adaptacion-atlas`: React/Vite/Leaflet y FastAPI separados, con configuración propia. Es una **derivación selectiva**, no un fork completo ni una aplicación terminada. Se conserva el historial documental de TOPWEB. No se modifica ATLAS.

La base muestra estado, catálogo, mapa, acceso y comparación en prototipo, además de maquetas para administración y fichas. Sin datos oficiales cargados, PostgreSQL ni identidad real; las observaciones, la administración, la importación y el PDF no son funcionales. Los recursos pendientes responden 503; no se sustituyen por datos ficticios. El mapa no presenta polígonos calculados como límites oficiales.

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
- [Contrato HTTP `/api/v1` (propuesta, no aceptada)](docs/contratos/API-v1-propuesta.md) y [OpenAPI](docs/contratos/openapi-v1.yaml).
- [Entornos, variables y Firebase independiente](docs/base/ENTORNOS.md).
- [Procedencia de ATLAS](docs/base/PROCEDENCIA.md).
- [Guía backend](docs/base/BACKEND.md) y [guía frontend](docs/base/FRONTEND.md).
- [Recorrido de interfaz propuesto por Andrés (borrador T03)](docs/prototipos/andres.md).
- [Verificación de la base](docs/base/VERIFICACION.md).
- [Antecedentes técnicos y bocetos](docs/semana-1/README.md).
- [Propuesta original entregada](docs/referencia/propuesta-entregada.pdf) y [versión editable](docs/referencia/propuesta-editable.docx).
- [Reglas de contribución](CONTRIBUTING.md).

Los planes de trabajo, cronogramas, asignaciones individuales y checklists del equipo se comparten por separado. Este repositorio contiene código y contexto técnico. Los antecedentes de octubre no sustituyen la definición vigente; el CSV documental todavía requiere aceptación y no está cargado en el sistema.

Repositorio: https://github.com/Shinra3245/TOPWEB-Consulta-Territorial. Origen permitido: https://github.com/Shinra3245/ATLAS, revisión `9047da8dc27a5753235cb2e717cd45a8fc2182a2`.

La base se preparó con asistencia de Codex, Claude y Antigravity. Se conserva la procedencia y se distingue reutilización de desarrollo propio.
