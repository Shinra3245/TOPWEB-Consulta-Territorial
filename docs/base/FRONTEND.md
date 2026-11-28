# Frontend base · Consulta Territorial (Celaya)

Base derivada **selectivamente** del frontend de ATLAS (origen de solo lectura, commit `9047da8`, `frontend/`). No se copió historial. El profesor autorizó la reutilización; no se reclama licencia ni autoría sobre el código de origen. El código propio (utilidades, API, vistas) se marca como tal.

## Arranque
```
cd frontend && npm ci
npm run dev      # http://127.0.0.1:5188 ; proxy /api -> http://127.0.0.1:8018
npm test         # node --test (17 pruebas)
npm run build
```
Variables opcionales (ver `frontend/.env.example`): `VITE_DEV_PORT`, `VITE_API_TARGET`. Sin secretos; Firebase no está instalado ni se inicializa.

## Procedencia
| Archivo nuevo | Origen ATLAS (`frontend/…`) | Cambios |
|---|---|---|
| `src/styles/base.css` | `src/styles.css` líneas 1-295, 513-540, 925-1148, 1701-1760, 2019-2043 | Solo tokens, base, botones, encabezado, notice, mapa, badges, error-box |
| `src/components/geo-pulse.css` | `src/components/geo-pulse.css` | Renombrada animación `ct-geo-pulse` |
| `src/components/GeoPulse.jsx` | `src/components/GeoPulse.jsx` | Sin marca ATLAS ni pasos; usa `/mark.svg` |
| `src/components/UI.jsx` | `src/components/UI.jsx` | Solo Button, Notice, ErrorNotice; Logo nuevo |
| `src/components/Badge.jsx` | `Badge` de `UI.jsx` | Tono directo |
| `src/components/Header.jsx` | `src/components/Header.jsx` | Solo navegación base, sin sesión/planes/guía |
| `src/map/TerritoryMap.jsx` | `src/map/TerritoryMap.jsx` | Sin zonas/envolventes municipales, minimapa ni pines A/B; centro Celaya; solo puntos con coordenadas |
| `src/hooks/useDelayedFlag.js` | `src/hooks/useDelayedFlag.js` | Sin cambios |
| `src/main.jsx` | `src/main.jsx` | ErrorBoundary; sin AccountProvider |
| `src/pages/Acceso.jsx` | idea de `src/pages/Access.jsx` | Pantalla pendiente rotulada, sin formulario |
| `package.json`, `vite.config.js` | idem | Dependencias mínimas; puerto 5188 y proxy 8018 |
| `package-lock.json` | idem | Copiado y regenerado con `npm install --package-lock-only` (sin firebase/blobatar/playwright) |

Propios (sin origen): `src/utils/localidades.mjs`, `src/utils/estado.mjs`, `src/utils/seleccion.mjs`, `src/services/{api,clienteAutenticado,archivos}.mjs`, `src/hooks/useConsulta.js`, `src/pages/{Estado,Catalogo,Mapa,Comparacion,Prototipos}.jsx`, `src/components/{EstadoRecurso,Footer}.jsx`, `src/styles/app.css`, `public/mark.svg`, `tests/unit/*`.

La portada usa `public/images/celaya-alameda.webp`, versión optimizada de [Celaya - Vista a la Alameda](https://commons.wikimedia.org/wiki/File:Celaya_-_Vista_a_la_Alameda.jpg), de ViajanteVerde, bajo CC BY 4.0. El pie global conserva la atribución y el enlace a la licencia; el recorte se adapta al espacio de la interfaz.

No se llevaron: login/registro, planes, cuotas, asistente, guía/tour, mascota, análisis/comparación/reportes, `engine_result`, firebase, blobatar, imágenes y logos de ATLAS, e2e playwright.

## Comportamiento
- Rutas hash: `#/` (estado de API), `#/catalogo`, `#/mapa`, `#/acceso` (pendiente, sin credenciales). Catálogo y mapa pueden conservar la selección como `?localidad=<CVEGEO>`; se resuelve únicamente contra el catálogo recibido de la API.
- El pie global se muestra en las vistas de consulta; se omite en `#/comparar` y `#/prototipos` para mantener esas hojas de trabajo compactas.
- `#/comparar?a=<CVEGEO>&b=<CVEGEO>` conserva dos localidades reales y distintas; catálogo y mapa comparten la ficha de localidad y su entrada a comparación A/B. Las observaciones siguen pendientes de API. `services/clienteAutenticado.mjs` exporta `crearCliente(getToken)` para Bearer, JSON, multipart y PDF; mantiene errores HTTP, representa fallos de red/JSON inválido y propaga cancelación/timeout. No se conecta a Firebase hasta configurar el proveedor independiente. `services/archivos.mjs` usa rutas y campos multipart recibidos como argumentos; no fija endpoints.
- Consulta `GET /api/v1/{health,ready,localidades,fuentes}` en paralelo, con timeout, abort al desmontar y botón Reintentar/Actualizar.
- `503 NOT_CONFIGURED` → aviso honesto; error de red → `ErrorNotice`; 401/403 → "requiere acceso". Nunca se muestran localidades ficticias.
- Modelo `{id, clave_oficial, nombre, municipio, latitud|null, longitud|null}`; `id` debe ser positivo, CVEGEO es texto de nueve dígitos, registros inválidos o IDs repetidos se descartan; las coordenadas `0` son válidas.
- Mapa: puntos y pin seleccionado solo con lat/lon reales; localidad sin coordenadas se lista y se avisa; atribución OSM; si falla el mapa base el listado sigue.
- Indicadores (POBTOT, VIVPAR_HAB, VPH_C_ELEC), PDF/CSV y administración: sin lecturas ni acciones de producción; las maquetas en `#/prototipos` mantienen deshabilitadas las operaciones pendientes.

## Comprobaciones reales (2026-11-18)
- `npm ci`/`npm install --package-lock-only`: ok. `npm test`: 17/17. `npm run build`: ok (JS 356 kB, CSS 31 kB).
- Vite dev en 127.0.0.1:5188 sirve `/` (200); `/api/v1/health` sin backend devuelve 500 del proxy, que la UI trata como error de API.
- **No verificado:** render visual en navegador ni mapa con datos reales (no hay backend). `dist/` se eliminó; `node_modules` ignorado, `dist` no está en el `.gitignore` raíz.

## Revisión de integración del coordinador

Vite actualizado a7.3.8 y source-map-js a1.2.2 por Claude tras auditoría. Header corregido tras revisión móvil; el coordinador comprobó360px y1366px. La conexión real al backend base y sus503 fue comprobada. Ver VERIFICACION.md para resultados finales.
