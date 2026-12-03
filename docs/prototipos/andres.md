# Recorrido de interfaz — propuesta de Andrés

Estado: implementación integrada; **la aceptación del equipo de T03 sigue pendiente**. Este documento resume el recorrido y los estados reales del código en `main`; no equivale a una aceptación humana ni a un recorrido con Firebase real.

## Recorrido

```mermaid
flowchart LR
  A[Acceso Firebase] --> B[Catálogo y búsqueda]
  B --> C[Mapa]
  B --> D[Detalle]
  D --> E[Comparación A/B]
  D --> F[Ficha PDF]
  A --> G[Administración protegida]
  G --> H[Observaciones y CSV]
  G --> I[Catálogos]
```

| Vista | Implementación actual | Estado que debe revisar el equipo |
|---|---|---|
| Acceso | `frontend/src/pages/Acceso.jsx`; inicio/cierre con Firebase cuando existe configuración. | Configuración ausente se comunica sin pedir credenciales; sin registro público ni selección de rol. Login real sigue sin comprobarse. |
| Catálogo y mapa | `Catalogo.jsx`, `Mapa.jsx`, componentes Leaflet; consulta API, búsqueda y selección recuperable. | Error, vacío, carga, acceso y localidades sin coordenadas; el mapa no inventa puntos. |
| Detalle | Ficha de localidad e indicadores servidos por la API, con periodo, unidad, universo, fuente y estado. | Cero y faltantes se distinguen; faltante sin fila se comunica. |
| Comparación | `Comparacion.jsx`, dos localidades distintas, periodo explícito y estado A/B persistido en URL. | No hay ganador ni porcentajes derivados. En móvil las columnas se presentan como tarjetas. |
| Fichas PDF | Descargas individuales y comparativas generadas por servidor. | Mismos metadatos y periodo de la consulta; errores y cambio de sesión controlados. |
| Administración | `Administracion.jsx` y `AdminCatalogos.jsx`; observaciones, CSV y catálogos. | Acceso exige token y rol en servidor; errores por campo/fila, conflictos y envío en curso. El rol consulta no ejecuta escrituras. |
| Estado | `Estado.jsx`; salud y preparación del servicio. | Distingue API disponible, dependencia ausente y configuración pendiente. |

## Decisiones de revisión T03

El equipo debe registrar conformidad u observaciones sobre navegación, estados de carga/vacío/error, móvil, detalle, comparación, administración y fichas. Las evidencias automatizadas en `docs/base/evidencias/t12/` cubren 1280 y 390 px con PostgreSQL local y SDK/tokens simulados; no prueban autenticación Firebase real, lector de pantalla ni aceptación del equipo. El registro de implementación y límites está en [VERIFICACION](../base/VERIFICACION.md), T08, T11 y T11b.

## Límites conocidos para la revisión

- Las tareas T06, T08 y T11 están implementadas e integradas; el login/token real sigue pendiente de configuración y validación coordinadas por Omar.
- Las reglas de CSV son provisionales y necesitan acuerdo del equipo.
- La inspección de navegador automatizada no reemplaza una prueba manual de teclado, foco y lector de pantalla.
- El catálogo contiene datos T02 cargables; la carga se realiza en una base explícitamente preparada, no viene implícita en la aplicación.
