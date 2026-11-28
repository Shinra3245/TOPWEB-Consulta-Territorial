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

Propios (sin origen): `src/utils/localidades.mjs`, `src/utils/estado.mjs`, `src/services/api.mjs`, `src/hooks/useConsulta.js`, `src/pages/{Estado,Catalogo,Mapa}.jsx`, `src/components/EstadoRecurso.jsx`, `src/styles/app.css`, `public/mark.svg`, `tests/unit/*`.

No se llevaron: login/registro, planes, cuotas, asistente, guía/tour, mascota, análisis/comparación/reportes, `engine_result`, firebase, blobatar, imágenes y logos de ATLAS, e2e playwright.

## Comportamiento
- Rutas hash: `#/` (estado de API), `#/catalogo`, `#/mapa`, `#/acceso` (pendiente, sin credenciales).
- Consulta `GET /api/v1/{health,ready,localidades,fuentes}` en paralelo, con timeout, abort al desmontar y botón Reintentar/Actualizar.
- `503 NOT_CONFIGURED` → aviso honesto; error de red → `ErrorNotice`; 401/403 → "requiere acceso". Nunca se muestran localidades ficticias.
- Modelo `{id, clave_oficial, nombre, municipio, latitud|null, longitud|null}`; registros inválidos o IDs repetidos se descartan; coordenadas `0` son válidas y el cliente tolera `id 0` por robustez, aunque el contrato de la API exige `id` ≥ 1.
- Mapa: puntos y pin seleccionado solo con lat/lon reales; localidad sin coordenadas se lista y se avisa; atribución OSM; si falla el mapa base el listado sigue.
- Indicadores (POBTOT, VIVPAR_HAB, VPH_C_ELEC), PDF/CSV y administración: no hay botones; ficha indica "aún no disponibles".

## Comprobaciones reales (2026-11-18)
- `npm ci`/`npm install --package-lock-only`: ok. `npm test`: 17/17. `npm run build`: ok (JS 356 kB, CSS 31 kB).
- Vite dev en 127.0.0.1:5188 sirve `/` (200); `/api/v1/health` sin backend devuelve 500 del proxy, que la UI trata como error de API.
- **No verificado:** render visual en navegador ni mapa con datos reales (no hay backend). `dist/` se eliminó; `node_modules` ignorado, `dist` no está en el `.gitignore` raíz.

## Revisión de integración del coordinador

Vite actualizado a7.3.8 y source-map-js a1.2.2 por Claude tras auditoría. Header corregido tras revisión móvil; el coordinador comprobó360px y1366px. La conexión real al backend base y sus503 fue comprobada. Ver VERIFICACION.md para resultados finales.
