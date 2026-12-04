# Auditoría postdespliegue: Consulta Territorial, PR #71

Fecha de verificación: 2026-12-04 UTC. Se verificó la página exacta de consulta `19ab53f9-bde9-4019-b18a-a7f8068a7973`; no se abrió ni modificó la pestaña Administración. Las interacciones fueron lecturas de catálogo, detalle, comparación y PDFs; no hubo escrituras, cierres de sesión ni lectura de credenciales.

## Versión y datos

- `main` actual: `e3a745ebaf885dcf44052ffeb02ad0cfadd7d327`; incluye PR #71 (`0c7d2a1`) y el informe administrativo posterior PR #73.
- Render, servicio `srv-dc91nfmc6qcc73as5b50`: el historial muestra PR #71 `0c7d2a1` como **Deploy succeeded / Auto-Deploy** (31.1 s) y PR #73 `e3a745e` como **Deploy succeeded / Auto-Deploy** más reciente (30.8 s). No se lanzó otro despliegue.
- El recurso público `/js/consulta.js` respondió HTTP 200; su SHA-256 `1e0820fa5da3cd7ba5e2cf41e3c388b7ee59514639a8a2d9b996e5663fc9c14a` coincide byte a byte con `main:e3a745e`. `/salud` respondió HTTP 200 con `estado=ok`.
- El admin informó limpieza de `AUDIT2` terminada a las 07:45:54Z, residuo 0 y conteos base: 20 localidades, 3 indicadores, 2 fuentes y 60 observaciones de 2020; reportó el mismo hash de contenido de base `-1571932230`. Tras recargar Consulta, observé 20 localidades y 20 marcadores, sin `AUDIT` ni CVEGEO ficticio; los PDFs tampoco contienen el prefijo.

## Matriz de verificación

| Caso | Esperado | Observado / HTTP | Resultado y severidad | Evidencia y límite |
|---|---|---|---|---|
| Revisión publicada | JavaScript servido igual al de `main` desplegado y servicio activo | SHA-256 idéntico a `main:e3a745e`; `/salud` 200 `ok`; Render registra los dos Auto-Deploy exitosos | Pasa | Comparación del cuerpo del recurso público y estado Live del servicio exacto. No se consultaron valores de configuración ni secretos del servicio. |
| Periodo `1800` | Mensaje explícito, invalidación inmediata, sin conservar datos de 2020 ni habilitar acciones | `aria-invalid=true`; “El periodo debe ser un año entero entre 1900 y 2100.”; detalle reemplazado por el aviso, comparación oculta; comparar y ambos PDF deshabilitados; 0 solicitudes API con `1800` | Pasa | Reproducido con el campo de periodo del navegador autenticado. El cliente evita enviar el periodo inválido, por lo que no hay respuesta HTTP de API para ese caso. |
| Recuperación a `2020` | Limpiar error y volver a cargar datos para el periodo visible | Error vacío, tres filas de detalle y tres de comparación; respuestas observadas HTTP 200 | Pasa | Celaya: 378,143 / 102,775 / 107,992; Gasca: 2,254 / 493 / 488; ambas vistas con periodo 2020 y fuente `INEGI_CENSO_2020`. |
| Foco y teclado del mapa | Marcadores accesibles; Enter y Space seleccionan sin activar acciones ajenas | Tras recarga hay 20 marcadores con nombre accesible. Enfoqué Celaya y Enter seleccionó CVEGEO 110070001; enfoqué Gasca y Space seleccionó 110070102. | Pasa | Comprobado en la página publicada; el detalle cambió a la localidad correspondiente. |
| Clic y zoom del mapa | Clic selecciona un marcador visible; controles de zoom operables | Zoom in/out respondió. Tras centrar Gasca, Celaya quedó fuera del mapa y Orca rechazó inicialmente su clic; al alejar tres niveles, el clic de Celaya funcionó y el mapa volvió a centrarla. | Pasa con el marcador visible | No es fallo: el rechazo ocurrió porque el objetivo estaba fuera del área visible. Captura sanitizada: [comparación publicada](ui-pr71-postdeploy-comparison.png). |
| Comparación A/B 2020 | Misma respuesta/dataset para valores, periodo y fuente | Selector A Celaya y B Gasca; 3 filas; endpoint observado HTTP 200; valores coinciden con los detalles | Pasa | Se comprobó después de la limpieza y recarga; no aparecen indicadores `AUDIT`. |
| PDF individual 2020 | Descarga legible y completa, fuentes visibles y sin datos perdidos | Descarga UI HTTP 200; PDF A4 de 2 páginas; las 3 filas, definiciones y fuente están presentes; no hay texto `AUDIT` ni clipping observado | Pasa | Guardado local y abierto/renderizado con `pdfinfo`, `pdftotext` y `pdftoppm`. La tabla de fuentes queda en página 2, con bastante espacio libre. El PDF agrupa miles con espacios (`378 143`) mientras la UI usa coma (`378,143`); la secuencia numérica no cambia. Observación visual menor, severidad baja. |
| PDF comparativo 2020 | Misma respuesta/dataset actual, tres indicadores, dos localidades y fuentes | Descarga UI HTTP 200; PDF A4 de 2 páginas; los seis valores de Celaya/Gasca y las fuentes coinciden con la tabla; sin `AUDIT` ni clipping observado | Pasa | Guardado y renderizado local. Las fuentes quedan solas en página 2 con espacio libre; el agrupador de miles usa espacios como en el PDF individual. |
| Carrera con respuesta tardía | Respuesta anterior no reaparece bajo periodo inválido | Suite versionada sobre `main:e3a745e`: **8 pruebas Chromium pasan**, incluida respuesta simulada retrasada 1,200 ms, detalle, comparación y PDF | Pasa en arnés local | `cd laravel/tests/browser && npm ci && npm test -- --reporter=line`. El arnés usa Firebase/API falsos; no se introdujo retardo artificial en producción. |

## Límites

Los estados HTTP se leyeron solo como `responseStatus` de recursos del cliente; no se inspeccionaron encabezados ni tokens. No se provocó una falla de red real, una expiración de sesión, ni se probaron A=B o B vacío en esta repetición postdespliegue. La prueba de carrera retardada es local/simulada, no una carga o manipulación de la API publicada.
