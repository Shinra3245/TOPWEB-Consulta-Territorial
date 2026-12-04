# Consulta Territorial — TOPWEB

**Referencia central de la entrega:** [consigna explícita del profesor](docs/referencia/CONSIGNA-PROFESOR.md). Leerla junto con la [propuesta entregada](docs/referencia/propuesta-entregada.pdf); distingue obligaciones académicas, decisiones del equipo y ampliaciones.

Sistema académico para consultar y comparar tres indicadores demográficos y habitacionales de 20 localidades de Celaya (ITER 2020). El equipo comunicó que el profesor aceptó la idea y permite reutilizar ATLAS (sin constancia en el repositorio). Para el rubro hay un expediente técnico-documental de fuentes oficiales y análisis sectorial ([docs/justificacion](docs/justificacion/README.md)); el equipo buscó contactar a un profesionista, pero no hubo entrevista ni encuesta, y que el docente lo considere suficiente no está comprobado.

## Base Laravel/Blade (en transición)

Conforme a la propuesta académica entregada, el equipo retomó Laravel/Blade con PostgreSQL. La base técnica vive en [`laravel/`](laravel/README.md) y por ahora solo ofrece portada Blade, rutas de salud y endurecimiento de configuración; modelo, autenticación con Firebase y roles son fases futuras **no terminadas**. El React/FastAPI descrito abajo se conserva sin cambios mientras se decide su retiro.

## Estado de implementación · 28 de noviembre de 2026

Base ejecutable en preparación sobre `base/adaptacion-atlas`: React/Vite/Leaflet y FastAPI separados, con configuración propia. Es una **derivación selectiva**, no un fork completo ni una aplicación terminada. Se conserva el historial documental de TOPWEB. No se modifica ATLAS.

Estado, catálogo y mapa consultan la API. Situación por componente:

- **Implementado y probado con tokens Firebase simulados y PostgreSQL desechable** (no con Firebase real): backend de catálogo, fuentes, detalle, comparación, fichas PDF, administración (CRUD) e importación CSV atómica, todos protegidos con ID token y rol en PostgreSQL (`/api/v1/admin/*` solo para `administrador`); cargador del dataset T02 (`python -m app.services.carga_dataset`, ver `backend/README.md`); y, en el frontend, inicio y cierre de sesión (cuando el entorno define `VITE_FIREBASE_*`), el detalle de localidad y la comparación A/B del periodo 2020 con valores, estados, unidad, universo, fuente y nota (el cero es un valor; los faltantes se muestran explícitos), la descarga de las fichas PDF individual y comparativa con el Bearer (solo con sesión), y la administración de observaciones (alta, cambio, baja) y la importación CSV en `#/admin`, conectadas a `/api/v1/admin/*` con el Bearer; la interfaz no declara ni deduce el rol: el servidor responde 401/403 y eso se muestra.
- **No probado con Firebase real:** el proyecto independiente `consulta-territorial-topweb` existe (según el equipo), pero este repositorio no contiene sus variables y no se ha probado un inicio de sesión real, un token real ni el recorrido completo en un navegador con sesión real. Sin configuración, la interfaz lo avisa y recibe 401 «Requiere acceso». La pantalla de acceso no asigna ni interpreta roles.
- **Administración de catálogos (T11b):** `#/admin` también crea, edita y elimina localidades, indicadores y fuentes contra `/api/v1/admin/*`, con listas leídas del servidor (`GET /localidades`, `/indicadores`, `/fuentes`; `GET /indicadores` es nuevo) y la confirmación de bajas. Probado con tokens simulados y PostgreSQL desechable; **no** con Firebase real. Las reglas CSV (2 MiB, 20 000 filas, BOM, 100 errores, solo DISPONIBLE) siguen provisionales, pendientes de acuerdo del equipo y no aceptadas.
- **Otros límites:** el dataset se carga solo en la base que cada persona configure (nada viene precargado); no hay PostgreSQL de despliegue; el mapa no presenta polígonos calculados como límites oficiales.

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
- [Límites de cuerpo, documentación interactiva y limitación de tasa](docs/base/SEGURIDAD-OPERACION.md).
- [Operación manual de respaldos, recuperación aislada y monitoreo](docs/base/OPERACION-RESPALDO-MONITOREO.md): alcance `public`; retención y objetivos RPO/RTO son propuestas pendientes de aceptación.
- [Docker Compose local (desarrollo/demostración; no es un despliegue)](docs/base/DOCKER.md).
- [Colección Postman](docs/postman/README.md) (generada y contrastada contra las rutas Laravel; OpenAPI heredado como comprobación secundaria; sin secretos, lecturas y escrituras destructivas separadas; validada con Newman 6.2.3 y tokens simulados, no en la GUI de Postman).
- [Guía reproducible](docs/base/GUIA-REPRODUCIBLE.md) (instalación, desarrollo, datos, CSV, fichas) y [matriz RF/RNF → código, prueba, evidencia y pendientes](docs/base/MATRIZ-RF-RNF.md).
- [Contrato HTTP `/api/v1` (aceptado por el equipo; las 22 operaciones están implementadas)](docs/contratos/API-v1.md) y [OpenAPI](docs/contratos/openapi-v1.yaml).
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
