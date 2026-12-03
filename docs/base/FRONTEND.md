# Frontend base · Consulta Territorial (Celaya)

Base derivada **selectivamente** del frontend de ATLAS (origen de solo lectura, commit `9047da8`, `frontend/`). No se copió historial. El profesor autorizó la reutilización; no se reclama licencia ni autoría sobre el código de origen. El código propio (utilidades, API, vistas) se marca como tal.

## Arranque
```
cd frontend && npm ci
npm run dev      # http://127.0.0.1:5188 ; proxy /api -> http://127.0.0.1:8018
npm test         # node --test tests/unit/*.test.mjs
npm run build
```
Variables (ver `frontend/.env.example`): `VITE_DEV_PORT`, `VITE_API_TARGET` y, cuando el equipo disponga de una app Firebase independiente, `VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_AUTH_DOMAIN`, `VITE_FIREBASE_PROJECT_ID`, `VITE_FIREBASE_APP_ID`. La configuración web es pública y específica por entorno; no agregar archivos `.env` al repositorio. La sesión se limita a la pestaña/ventana del navegador.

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
| `src/main.jsx`, `src/context/AuthContext.jsx` | `src/main.jsx` adaptado | Provider de sesión Firebase y suscripción al estado autenticado |
| `src/services/{firebase,sesionFirebase}.mjs` | nuevo | Inicialización opcional fail-closed, correo/contraseña, cierre de sesión y token ID; sin registro |
| `src/pages/Acceso.jsx` | idea de `src/pages/Access.jsx` | Formulario de acceso solo con configuración Firebase; sin registro ni asignación de rol |
| `package.json`, `vite.config.js` | idem | Dependencias mínimas; puerto 5188 y proxy 8018 |
| `package-lock.json` | nuevo | SDK modular de Firebase Auth y dependencias necesarias; sin Firestore, Blobatar ni Playwright |

Propios (sin origen): `src/utils/localidades.mjs`, `src/utils/estado.mjs`, `src/utils/seleccion.mjs`, `src/services/{api,clienteAutenticado,archivos}.mjs`, `src/hooks/useConsulta.js`, `src/pages/{Estado,Catalogo,Mapa,Comparacion,Administracion}.jsx`, `src/components/{EstadoRecurso,Footer}.jsx`, `src/styles/app.css`, `public/mark.svg`, `tests/unit/*`.

La portada usa `public/images/celaya-alameda.webp`, versión optimizada de [Celaya - Vista a la Alameda](https://commons.wikimedia.org/wiki/File:Celaya_-_Vista_a_la_Alameda.jpg), de ViajanteVerde, bajo CC BY 4.0. El pie global conserva la atribución y el enlace a la licencia; el recorte se adapta al espacio de la interfaz.

No se llevaron: código de login/registro ni configuración Firebase de ATLAS, planes, cuotas, asistente, guía/tour, mascota, análisis/reportes, `engine_result`, blobatar, imágenes y logos de ATLAS, e2e playwright.

## Comportamiento
- Rutas hash: `#/` (estado de API), `#/catalogo`, `#/mapa`, `#/acceso` (inicio/cierre de sesión cuando Firebase está configurado; de otro modo muestra que falta configuración). Catálogo y mapa pueden conservar la selección como `?localidad=<CVEGEO>`; se resuelve únicamente contra el catálogo recibido de la API.
- El pie global se muestra en las vistas de consulta; se omite en `#/comparar` y `#/admin` para mantener esas hojas de trabajo compactas.
- `#/comparar?a=<CVEGEO>&b=<CVEGEO>` conserva dos localidades reales y distintas; catálogo y mapa comparten la ficha de localidad y su entrada a comparación A/B. Las observaciones siguen pendientes de API. `services/clienteAutenticado.mjs` exporta `crearCliente(getToken)` para Bearer, JSON, multipart y PDF; mantiene errores HTTP, representa fallos de red/JSON inválido y propaga cancelación/timeout. La sesión Firebase se inicializa solo cuando hay configuración del proyecto independiente. `services/archivos.mjs` usa rutas y campos multipart recibidos como argumentos; no fija endpoints.
- Consulta `GET /api/v1/{health,ready,localidades,fuentes}` en paralelo, con timeout, abort al desmontar y botón Reintentar/Actualizar.
- Salud y readiness usan el cliente público; catálogo y fuentes envían Bearer Firebase solo si hay sesión (el rol nunca se infiere en el cliente). 401 → «Requiere acceso»; 403 → «Sin permiso»; 503 `DEPENDENCY_UNAVAILABLE` → «Dependencia no disponible»; 503 `NOT_CONFIGURED` → aviso honesto; error de red → `ErrorNotice`. Nunca se muestran localidades ficticias.
- Cambio de sesión: los datos protegidos (catálogo, fuentes) se borran de inmediato al entrar, salir o cambiar de usuario y las respuestas de la sesión anterior se descartan (`hooks/gestorConsulta.mjs`).
- Integración T07 (contrato HTTP, tokens simulados): ver `VERIFICACION.md`; el recorrido funcional queda sin declarar hasta probar un token Firebase real.
- Modelo `{id, clave_oficial, nombre, municipio, latitud|null, longitud|null}`; `id` es entero positivo (en texto, solo dígitos sin ceros a la izquierda); CVEGEO es texto de nueve dígitos. Registros inválidos, `id` repetido o CVEGEO repetido se descartan y se conserva el primero. Las coordenadas `0` son válidas.
- Mapa: puntos y pin seleccionado solo con lat/lon reales; localidad sin coordenadas se lista y se avisa; atribución OSM; si falla el mapa base el listado sigue.
- Conteos (helpers sin vista que los consuma todavía): `formatearValor` solo acepta enteros; `observacionesParaTabla` muestra número únicamente con estado `DISPONIBLE` (0 incluido). `SIN_DATO`, `RESERVADO` y `NO_APLICA` muestran su etiqueta y nunca un cero; sin estado válido, `Sin dato`.
- Detalle, comparación y fichas PDF (T08): con sesión autenticada, el detalle de una localidad (catálogo y mapa) y la comparación A/B consultan `/localidades/{cvegeo}?periodo=2020` y `/comparaciones?...&periodo=2020` con el Bearer, validan estrictamente la respuesta (`utils/ficha.mjs`) y muestran periodo, valor (el cero es valor; no disponible sin número), estado, unidad, universo, fuente, nota y fuentes con fecha de consulta; el lado sin observación se muestra «Sin observación registrada». `gestorFicha.mjs` borra lo protegido al cambiar de sesión y descarta respuestas tardías. Los botones de descarga usan `descargarFicha` con `fetch` y `Authorization` (no un enlace directo), el cliente comprueba `Content-Type` y la firma `%PDF-`, y los errores JSON (401/403/404/400/503) se muestran sin guardar ningún archivo. En pantallas ≤ 800 px las filas se apilan como tarjetas. Sin sesión no se hacen solicitudes. `GET /indicadores` existe desde T11b, pero el detalle sigue listando solo las filas que existen (el PDF sí lista los faltantes).
- Administración y CSV (T11, `#/admin`): alta, cambio, baja y lectura de observaciones e importación CSV con el Bearer contra `/api/v1/admin/*`. Sin sesión no hay formularios; con sesión los controles se habilitan, pero el rol lo decide solo el servidor (401/403 visibles, sin deducirlo en el cliente). El cliente solo convierte tipos; la validación (422 por campo o por fila del CSV, 409, 413, 415) es del servidor y se muestra; un CSV con errores no guarda ninguna fila. Al cerrar sesión o cambiar de usuario se borran resultados, errores y formulario, y se cancela lo pendiente. Las reglas CSV siguen provisionales (no aceptadas).

## Comprobaciones (2026-11-28)
- `npm test`: 60 pruebas pasan en el árbol de trabajo de esa fecha. `localidades` y `seleccion`: 22/22; cinco pruebas nuevas fallan contra la versión anterior, por lo que detectan las correcciones de CVEGEO e ID repetidos, IDs de texto, conteos decimales y estados no disponibles.
- `npm run build`: ok (JS 372.41 kB, gzip 114.74 kB; CSS 42.88 kB, gzip 13.04 kB. `frontend/dist/` está ignorado por el `.gitignore` raíz y no se versiona.
- Chromium headless a 360 px, con API de prueba fuera del repositorio (fixtures ficticias): 11 rutas de catálogo, mapa, comparación, administración, acceso e inicio sin desbordamiento horizontal y sin errores de consola. El mapa dibuja 2 de las 3 localidades listadas; la localidad sin coordenadas aparece en la lista y se avisa. Con catálogo `503 NOT_CONFIGURED` no aparece ninguna localidad.
- **No verificado:** mapa base real (sin salida a teselas OSM), datos oficiales aceptados, API de observaciones (comparación y detalle siguen sin valores), foco y teclado completos, PostgreSQL e identidad. El 360 px se comprobó en pantallas de consulta, no en un recorrido completo con datos aceptados.
- Capturas actualizadas de comparación y prototipos: `docs/prototipos/evidencias/comparacion-escritorio-api-desconectada.png`, `comparacion-movil-prototipo.png`, `admin-y-fichas-escritorio-prototipo.png` y `admin-y-fichas-movil-prototipo.png`.

## Revisión de integración del coordinador

Vite actualizado a7.3.8 y source-map-js a1.2.2 por Claude tras auditoría. Header corregido tras revisión móvil; el coordinador comprobó360px y1366px. La conexión real al backend base y sus503 fue comprobada. Ver VERIFICACION.md para resultados finales.

- Catálogos administrables (T11b, `#/admin`): pestañas Localidades, Indicadores y Fuentes con alta, edición (PATCH solo con lo modificado; la clave no se cambia) y baja con confirmación en la propia fila. Las listas salen del servidor y se vuelven a leer tras cada cambio; la lista de indicadores y de fuentes alimenta las sugerencias (`datalist`) del formulario de observaciones, sin inventar valores. El cliente no valida reglas de negocio: 422 por campo (o en el aviso general cuando el servidor lo reporta a nivel de cuerpo, p. ej. fecha futura), 409 (clave repetida, o registro con observaciones al borrar), 403/401 y 404 son los del servidor. El enlace de una fuente solo es hipervínculo si es http/https (`enlaceSeguro`); `javascript:` u otro texto se muestra como texto. Límites: PATCH no admite null en textos, así que no se puede vaciar un enlace o edición ya guardados (se avisa en el campo); las coordenadas de una localidad se editan como par y pueden quedar vacías; no hay búsqueda ni paginación en las listas (el servidor devuelve todo); el rol no se conoce hasta que el servidor responde.

## Rediseño visual sobre ATLAS (T21, 3 de diciembre de 2026)

El usuario pidió reproducir el diseño de ATLAS con la marca Consulta Territorial. Se comparó en navegador (escritorio 1440 px y móvil 390 px) ATLAS `9047da8` —servido desde una copia temporal, sin modificar su carpeta— con esta interfaz, y se adaptó:

| Área | Qué se tomó de ATLAS | Adaptación a Consulta Territorial |
|---|---|---|
| Estilos | `styles.css` (tokens, botones, encabezado, hero, tarjetas, pasos, FAQ, responsive) y `public-ui.css` (menú público «Más»), filtrados a `src/styles/atlas.css`; paleta azul marino/turquesa, radios de 14 px, Manrope | Se retiró el estilo editorial anterior (serifa, papel, herrumbre). `src/styles/marca.css` añade logo, pie, acceso y vistas internas |
| Encabezado | Barra azul, placa blanca de marca, enlaces con subrayado activo, menú «Más», botón de acceso y llamada principal, menú móvil | Enlaces reales: Inicio, Catálogo, Mapa, Comparar, Administración; «Más» lleva a Estado del sistema y «Cómo funciona». El botón de acceso muestra «Mi sesión» cuando hay sesión Firebase |
| Portada `#/` (`pages/Inicio.jsx`) | Hero, vista previa, beneficios, funciones, pasos, FAQ y cierre | Contenido del alcance real: 20 localidades de Celaya, tres indicadores ITER 2020, comparación A/B sin ganador, fichas PDF, roles. La vista previa es **ilustrativa** (foto de Celaya, sin datos) y así se anuncia |
| Acceso | Composición dividida con fondo fotográfico y tarjeta | Misma lógica Firebase independiente de antes; sin registro, recuperación de contraseña ni «Recordarme» |
| Vistas internas | Tarjetas, controles y tablas con la forma de ATLAS | Catálogo, mapa, comparación y administración conservan sus funciones y conexiones |
| Pie | Barra azul | Conserva la atribución de la foto (CC BY 4.0) |

**Sin equivalente en Consulta Territorial (no copiado o sustituido):** planes y cuentas de pago, tipos de proyecto (vivienda/edificación/vialidad), análisis y reportes, guía «Geo» y recorrido, selector Irapuato/Celaya, páginas de metodología, fuentes y estados de información, las fotografías de públicos y funciones de ATLAS (se sustituyeron por iconos y por la foto de Celaya propia), logotipos de ATLAS, y cualquier promesa funcional de ATLAS. «Usuarios» de la portada se reemplazó por los dos roles reales. `/#/` pasó de ser el estado del sistema a la portada; el estado está en `#/estado`.

**Comprobado:** `npm test` (123), `npm run build`, capturas de escritorio y móvil con API real, PostgreSQL desechable y SDK Firebase **simulado** (el arnés `tests/navegador`; vista `#/`, catálogo, mapa, comparación, administración, acceso con y sin sesión), y la auditoría de DOM (sin desborde horizontal, un `h1` por vista, sin controles sin nombre, sin IDs duplicados, objetivos ≥ 24 px). **No comprobado:** Firebase real, lector de pantalla, teclado completo, navegadores distintos de Chrome headless.
