# Recorrido de interfaz — propuesta de Andrés

Estado: borrador para revisión del equipo. El catálogo y el mapa leen la API real; este documento no acredita aceptación del diseño ni integración de las funciones pendientes.

## Recorrido previsto

```mermaid
flowchart LR
  A[Acceso Firebase configurado por entorno] --> B[Catálogo y búsqueda]
  B --> C[Mapa de puntos disponibles]
  B --> D[Detalle de localidad]
  D -. cuando exista API de observaciones .-> E[Comparación A/B]
  D -. cuando exista servicio PDF .-> F[Ficha individual]
  A -. rol verificado por servidor .-> G[Administración e importación]
```

## Pantallas y estados

| Pantalla | Base actual | Diseño/estado que se presenta | Dependencia para cerrar la función |
|---|---|---|---|
| Acceso | `frontend/src/pages/Acceso.jsx` | Inicio y cierre de sesión por correo cuando Firebase está configurado; sin registro público ni selección de rol. Sin configuración muestra el estado pendiente. | Configuración Firebase por entorno; validación del ID token y rol en backend siguen pendientes. |
| Catálogo | `frontend/src/pages/Catalogo.jsx` | Búsqueda por nombre, municipio o CVEGEO en la respuesta real; selección recuperable, ficha local y entrada A/B; carga, error, vacío y `503 NOT_CONFIGURED` se distinguen. No incluye registros de muestra. | API protegida con acceso, dataset aceptado y revisión del equipo. |
| Mapa | `frontend/src/pages/Mapa.jsx`, `frontend/src/map/TerritoryMap.jsx` | Solo dibuja coordenadas presentes en el catálogo; las localidades sin par de coordenadas siguen en la lista. Fallo de teselas no sustituye la consulta. | Coordenadas aceptadas y API de catálogo. |
| Detalle | `DetalleLocalidad` en `frontend/src/pages/Catalogo.jsx` | Muestra identidad y coordenadas disponibles; comunica que las observaciones aún no están en la API. | Contrato de observaciones con fuente, unidad, universo, periodo y estado (`GET /localidades/{cvegeo}`, contrato de API v1). |
| Comparación A/B | `frontend/src/pages/Comparacion.jsx` | Permite seleccionar dos CVEGEO diferentes desde el catálogo real, deshabilita la clave ya elegida en el otro lado y conserva A/B en la URL. No muestra valores ficticios: deja claro que la API aún no configura observaciones. | Contrato de comparación y observaciones aceptadas (`GET /comparaciones`, contrato de API v1). |
| Administración/CSV | `frontend/src/pages/Prototipos.jsx` | Maqueta del alta de observación con los campos del contrato (localidad, indicador, periodo, valor, estado, fuente y nota opcional) y del encabezado CSV de ocho columnas. Acciones y controles deshabilitados. | Rol comprobado por servidor y `POST /admin/observaciones`, `POST /admin/importaciones/observaciones` (contrato de API v1; no implementados). |
| Fichas PDF | `FichaPrototipo` en `frontend/src/pages/Prototipos.jsx` | Individual y comparativa con conteo, unidad y universo, periodo, estado y fuente; sin datos y sin disparar impresión o descarga. | `GET /fichas/localidades/{cvegeo}/pdf` y `GET /fichas/comparacion/pdf` (contrato de API v1; no implementados). |

## Estados y errores previstos

| Caso | Presentación prevista | Referencia |
|---|---|---|
| Catálogo no configurado (`503 NOT_CONFIGURED`) | Aviso; no se muestran localidades de ejemplo. | Implementado en `Catalogo.jsx`. |
| Catálogo con acceso requerido (`401`/`403`) | Aviso de que la API exige acceso; no se simula sesión. | Implementado en `Catalogo.jsx`. |
| Catálogo vacío | Aviso de respuesta sin localidades. | Implementado en `Catalogo.jsx`. |
| Error de red o respuesta inválida | Error con opción de reintentar. | Implementado en `Catalogo.jsx`. |
| Observación `DISPONIBLE` | Conteo entero; `0` es un valor válido. | Propuesta de API v1 y `DEFINICION.md`, regla 3. |
| Observación `SIN_DATO`, `RESERVADO`, `NO_APLICA` | Sin conteo (`null`), con su estado y su fuente visibles. | Propuesta de contrato de API v1. |
| Indicador sin fila para el periodo | No aparece en el detalle; en la comparación, lado `null`. | Propuesta de contrato de API v1. Pendiente de confirmar con el equipo. |
| Alta admin inválida (`422`) | Error junto al campo; sin éxito ficticio. | Propuesta de contrato de API v1 (`details`). Solo maqueta. |
| Importación CSV con error (`422`) | Lote rechazado completo; lista de errores por fila y campo. | Propuesta de contrato de API v1. Solo maqueta. |
| Duplicado o conflicto (`409`) | Mensaje de conflicto; el lote no se guarda. | Propuesta de contrato de API v1. Solo maqueta. |

## Navegación recuperable

La selección actual de catálogo/mapa se guarda en `#/catalogo?localidad=<CVEGEO>` o `#/mapa?localidad=<CVEGEO>`. Se resuelve contra el catálogo recibido: un CVEGEO mal formado o ausente no genera una localidad ni una ficha inventada. El selector conserva la clave oficial como texto, incluidos ceros iniciales.

## Material de referencia

Los bocetos de [catálogo](../semana-1/bocetos/01-catalogo.svg), [detalle](../semana-1/bocetos/02-detalle.svg), [comparación](../semana-1/bocetos/03-comparacion.svg) y [administración](../semana-1/bocetos/04-administracion.svg) son antecedentes de octubre, no capturas de esta versión. Las referencias de ATLAS (procedencia `9047da8`) no forman parte de este repositorio; no se trasladan sus planes, análisis territoriales, cuentas ni resultados.

## Evidencia visual

Las capturas documentan prototipos y estados observados con la API desconectada. La captura de acceso muestra la configuración ausente; no contiene un inicio de sesión real. Las vistas responsive se inspeccionaron en Chromium; no sustituyen la revisión del equipo ni las pruebas con datos aceptados:
  - [Acceso sin configuración Firebase, móvil 360 × 1783](evidencias/acceso-movil-prototipo.png).
  - [Catálogo, móvil 360 × 844](evidencias/catalogo-movil-api-desconectada.png).
  - [Mapa, móvil 360 × 844](evidencias/mapa-movil-api-desconectada.png); el viewport captura la parte superior del mapa.
  - [Comparación, móvil 360 × 1319](evidencias/comparacion-movil-prototipo.png) y [escritorio 1425 × 1128](evidencias/comparacion-escritorio-api-desconectada.png).
  - [Administración y fichas deshabilitadas, móvil 360 × 3388](evidencias/admin-y-fichas-movil-prototipo.png) y [escritorio 1425 × 1898](evidencias/admin-y-fichas-escritorio-prototipo.png).

Este borrador no acredita la aceptación del diseño ni las funciones terminadas. Los endpoints de observaciones, el dataset y la revisión del equipo siguen pendientes. Las rutas de identidad, administración/CSV y PDF no están declaradas en el backend actual.
