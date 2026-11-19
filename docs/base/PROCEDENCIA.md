# Procedencia de la base

Fecha: 2026-11-18. Origen: https://github.com/Shinra3245/ATLAS.git, commit `9047da8dc27a5753235cb2e717cd45a8fc2182a2`. Destino: TOPWEB-Consulta-Territorial, rama local `base/adaptacion-atlas`, basada en `origin/main` (`10c71a2`).

Se optó por derivación selectiva en el repositorio del equipo, conservando sus documentos. No se crea un segundo repositorio ni se importa todo el historial de ATLAS. El profesor permite reutilización según la confirmación del equipo. No se encontró una licencia general en la raíz del origen: no se inventa una ni se atribuye su autoría al equipo. Se mantienen las licencias de dependencias.

| Elemento | Decisión | Destino |
|---|---|---|
| React, Vite, estilos, componentes UI | Conservar y desacoplar; inventario de archivos en FRONTEND.md | frontend/ |
| Leaflet y patrón de selección | Conservar puntos, errores y atribución; retirar hulls y análisis | frontend/src/map/ |
| Cliente API, estados y utilidades | Nuevos para contrato TOPWEB | frontend/src/services/, hooks/, utils/ |
| FastAPI y esquema de aplicación | Base mínima propia inspirada en arquitectura; no motor territorial | backend/ |
| Esquemas de localidad/observación | Nuevos para reglas del proyecto | backend/app/ |
| Motor, ML, asistente, cuotas, planes, registro abierto | Excluir completamente de la base activa | No trasladados |
| Bundle de 755 localidades, resultados e imágenes ATLAS | Excluir | No trasladados |
| Credenciales, Firebase runtime y usuarios de ATLAS | Excluir; identidad futura independiente | No trasladados |
| Pruebas ATLAS | No se presentan como evidencia TOPWEB | Pruebas nuevas |
| PostgreSQL, roles, administración, CSV, PDF | Capacidades objetivo pendientes | docs/DEFINICION.md |

Claude preparó el frontend en worktree separado; Antigravity preparó backend/esquemas/pruebas; Codex coordinó selección, integración, revisión y documentación. Esta asistencia se distingue del trabajo posterior de Omar, Andres y Jesus. No se asignan commits ficticios a compañeros.

La documentación histórica se conserva. La definición vigente concilia stack, identidad, autorización y reutilización. Ningún resultado de ATLAS demuestra el cumplimiento del nuevo producto.
