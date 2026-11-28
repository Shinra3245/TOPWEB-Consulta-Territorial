# Recorrido de interfaz — propuesta de Andrés

Estado: borrador para revisión del equipo (T03). El catálogo y el mapa son pantallas funcionales conectadas al estado real de la API; este documento no acredita aceptación del diseño ni integración de las funciones pendientes.

## Recorrido previsto

```mermaid
flowchart LR
  A[Acceso pendiente] --> B[Catálogo y búsqueda]
  B --> C[Mapa de puntos disponibles]
  B --> D[Detalle de localidad]
  D -. cuando exista API de observaciones .-> E[Comparación A/B]
  D -. cuando exista servicio PDF .-> F[Ficha individual]
  A -. rol verificado por servidor .-> G[Administración e importación]
```

## Pantallas y estados

| Pantalla | Base actual | Diseño/estado que se presenta | Dependencia para cerrar la función |
|---|---|---|---|
| Acceso | `frontend/src/pages/Acceso.jsx` | Explica que acceso, cuentas y roles están pendientes. No pide credenciales ni simula sesión. | Proyecto Firebase independiente, configuración y verificación de token/rol en backend (T06/T05). |
| Catálogo | `frontend/src/pages/Catalogo.jsx` | Búsqueda por nombre, municipio o CVEGEO en la respuesta real; selección recuperable, ficha local y entrada A/B; carga, error, vacío y `503 NOT_CONFIGURED` se distinguen. No incluye registros de muestra. | API protegida, dataset aceptado y revisión del equipo (T06/T07/T02/T03). |
| Mapa | `frontend/src/pages/Mapa.jsx`, `frontend/src/map/TerritoryMap.jsx` | Solo dibuja coordenadas presentes en el catálogo; las localidades sin par de coordenadas siguen en la lista. Fallo de teselas no sustituye la consulta. | Coordenadas aceptadas y API de catálogo (T02/T07). |
| Detalle | `DetalleLocalidad` en `frontend/src/pages/Catalogo.jsx` | Muestra identidad y coordenadas disponibles; comunica que las observaciones aún no están en la API. | Contrato de observaciones con fuente, unidad, universo, periodo y estado (T01/T07). |
| Comparación A/B | `frontend/src/pages/Comparacion.jsx` | Permite seleccionar dos CVEGEO diferentes desde el catálogo real, evita elegir la misma clave en ambos controles y conserva A/B en la URL. No muestra valores ficticios: deja claro que la API aún no configura observaciones. | Contrato de comparación y observaciones aceptadas (T01/T02/T07). |
| Administración/CSV | `frontend/src/pages/Prototipos.jsx` | Maqueta con campos y acciones deshabilitados; anuncia el rol servidor y los errores por fila/campo previstos. | Rol comprobado por servidor, contrato transaccional de importación y endpoints acordados (T05/T09). |
| Fichas PDF | `FichaPrototipo` en `frontend/src/pages/Prototipos.jsx` | Estructura individual y comparativa, sin datos y sin disparar impresión o descarga. | Contrato y servicio PDF individual/comparativo (T01/T10). |

## Navegación recuperable

La selección actual de catálogo/mapa se guarda en `#/catalogo?localidad=<CVEGEO>` o `#/mapa?localidad=<CVEGEO>`. Se resuelve contra el catálogo recibido: un CVEGEO mal formado o ausente no genera una localidad ni una ficha inventada. El selector conserva la clave oficial como texto, incluidos ceros iniciales.

## Material de referencia

Los bocetos de [catálogo](../semana-1/bocetos/01-catalogo.svg), [detalle](../semana-1/bocetos/02-detalle.svg), [comparación](../semana-1/bocetos/03-comparacion.svg) y [administración](../semana-1/bocetos/04-administracion.svg) son antecedentes de octubre, no capturas de esta versión. Los fragmentos de `ATLAS-referencias-Andres/` se consultan como referencia de procedencia `9047da8`; no se trasladan sus planes, análisis territoriales, cuentas ni resultados.

## Revisión pendiente

- Recorrer acceso → catálogo → selección → mapa/detalle con el equipo y acordar estados vacíos, errores y falta de coordenadas.
- Validar con el equipo la vista a 360 px y el recorrido con teclado/foco; las capturas son una inspección visual inicial, no sustituyen esa revisión.
- Revisión del equipo y conformidad del recorrido siguen pendientes; las capturas siguientes documentan únicamente prototipos y estados reales con la API desconectada:
  - [Acceso, móvil 360 × 844](evidencias/acceso-movil-prototipo.png).
  - [Catálogo, móvil 360 × 844](evidencias/catalogo-movil-api-desconectada.png).
  - [Mapa, móvil 360 × 844](evidencias/mapa-movil-api-desconectada.png); el viewport captura la parte superior del mapa.
  - [Comparación, móvil 360 × 844](evidencias/comparacion-movil-prototipo.png).
  - [Administración y fichas deshabilitadas, escritorio 1440 × 1700](evidencias/admin-y-fichas-escritorio-prototipo.png).

Este borrador no marca T03 como aceptada ni T06, T08 o T11 como terminadas. La API/dataset, la revisión del equipo y las capturas de un recorrido con datos aceptados siguen pendientes; las rutas de identidad, administración/CSV y PDF no están declaradas en el backend actual.
