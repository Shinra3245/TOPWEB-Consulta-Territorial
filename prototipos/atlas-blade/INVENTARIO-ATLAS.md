# Inventario y clasificación de ATLAS para traslado a Laravel / Blade

Estudio visual y de código en modo **solo lectura** del proyecto original **ATLAS** (`https://github.com/Shinra3245/ATLAS`, revisión de procedencia `9047da8dc27a5753235cb2e717cd45a8fc2182a2`), sin modificar su directorio ni reutilizar credenciales, datos ni servicios.

El objetivo de este documento es clasificar qué existe realmente en ATLAS, qué es prototipo o demostración, cuáles son sus dependencias técnicas y cómo se separan los **requisitos de la propuesta TOPWEB** frente a las **ampliaciones propias de ATLAS** al trasladar la interfaz a la futura base Laravel/Blade.

---

## 1. Inventario de pantallas y componentes de ATLAS

| Pantalla / Componente en ATLAS | Archivos origen (solo lectura) | Clasificación en ATLAS | Encaje en Consulta Territorial (Laravel/Blade) |
| --- | --- | --- | --- |
| **Encabezado adaptable** | `frontend/src/components/Header.jsx`, `public-ui.css` | **Existente** (navegación pública, desplegable «Más», variante workspace y auth, menú móvil). | **Requisito de navegación (trasladado en prototipo):** adaptado a Consulta Territorial (`partials/header.blade.php`), sin planes ni asistente Geo. |
| **Pantalla inicial (Landing)** | `frontend/src/pages/Landing.jsx`, `styles.css` | **Existente** (hero con ventana de vista previa, 3 principios, aviso preliminar, 3 tarjetas de capacidades, 4 pasos, 4 perfiles, FAQ `<details>`, cierre y pie). | **Ampliación visual útil (trasladada en prototipo):** adaptada a Celaya `11007` e ITER 2020 (`pages/inicio.blade.php`), sin fotografías ni afirmaciones de riesgo. |
| **Espacio de consulta y mapa** | `frontend/src/App.jsx`, `components/Analysis.jsx`, `map/TerritoryMap.jsx` | **Existente** (división 2 columnas: mapa Leaflet + panel de selección y detalle; búsqueda por nombre/CVEGEO; selección A/B). | **Requisito de propuesta (`RF-02`, `RF-03`):** trasladar estructura a Blade (`pages/consulta-estructura.blade.php`) conectando solo 20 localidades de Celaya y puntos válidos (sin hulls ni 755 localidades). |
| **Comparación A/B** | `frontend/src/components/Comparison.jsx` | **Existente** (tabla comparativa con misma matriz y sin ganador automático). | **Requisito de propuesta (`RF-04`):** adaptar a 3 indicadores ITER 2020 con periodo explícito y universos no divisibles. |
| **Ficha / Reporte** | `frontend/src/pages/Report.jsx`, `print.css` | **Existente parcial** (vista HTML de 3 páginas imprimible desde navegador vía `window.print()`, no PDF generado en servidor). | **Requisito de propuesta (`RF-05`):** aprovechar su maquetación limpia como base visual, pero generando **PDF real en servidor** (individual y comparativo). |
| **Acceso y registro** | `frontend/src/pages/Access.jsx`, `hooks/useAccount.js`, `services/firebase.mjs` | **Existente con dependencia externa** (Firebase Auth + registro público abierto + recuperación de contraseña). | **Requisito parcial (`RF-01`):** reutilizar el diseño de pantalla de acceso, pero **sin registro público** y con roles (`consulta`, `administrador`) resueltos únicamente en servidor. |
| **Panel de evidencia y carga** | `components/EvidenceDialog.jsx`, `LoadingDialog.jsx`, `GeoPulse.jsx` | **Existente** (modal de trazabilidad por factor y diálogo de progreso con cancelación). | **Ampliación opcional:** útil como apoyo de trazabilidad y accesibilidad, supeditado a los contratos reales de datos. |
| **Páginas informativas** | `pages/Information.jsx` (`Methodology`, `Sources`, `InformationStates`) | **Existente** (metodología, catálogo de fuentes con búsqueda y glosario de estados). | **Ampliación documental útil:** alinear solo con fuentes aceptadas de Celaya y los 4 estados de TOPWEB (`DISPONIBLE`, `SIN_DATO`, `RESERVADO`, `NO_APLICA`). |
| **Planes, cuotas y bloqueo** | `pages/Plans.jsx`, `components/PlanGate.jsx`, `plans.mjs` | **Prototipo / demostración** (precios referenciales Básico/Pro/MAX sin pagos reales; cambio de rol desde cliente vía Firestore). | **Excluido (ampliación de ATLAS):** contrario a la propuesta TOPWEB y a la regla de seguridad de no delegar roles al cliente. |
| **Asistente «Geo» y recorrido** | `components/Guide.jsx`, `components/Tour.jsx`, `backend/app/api/assistant.py` | **Prototipo / demostración** (mascota `@blobatar/react`, mensajes contextuales y tour guiado). | **Excluido (ampliación de ATLAS):** fuera de alcance de Consulta Territorial v1. |
| **Experimento ML (inundaciones 2014)** | `ml/`, bloque predictivo en `Analysis.jsx` | **Prototipo experimental** (declarado en ATLAS como experimento histórico sin probabilidad publicada). | **Excluido (ampliación de ATLAS):** prohibido emitir riesgo o aptitud para construir. |
| **Administración CRUD e importación CSV** | *(No existe en ATLAS)* | **No existe en ATLAS** | **Requisito de propuesta (`RF-06`, `RF-07`):** diseño y desarrollo propio para Consulta Territorial en Laravel/Blade (alta/edición/baja de catálogos/observaciones y CSV atómico de 8 columnas). |

---

## 2. Dependencias técnicas identificadas en ATLAS

### Frontend original de ATLAS (`ATLAS/frontend/package.json`)
- **UI y construcción:** `react@19.1.1`, `react-dom@19.1.1`, `vite@7.3.6`, `@vitejs/plugin-react@5.0.4`.
- **Mapa e iconografía:** `leaflet@1.9.4`, `lucide-react@0.468.0`, `@fontsource/manrope@5.2.8`.
- **Identidad y persistencia cliente:** `firebase@^12.19.0` (Auth + Firestore para perfil/plan/cuotas).
- **Mascota/guía:** `@blobatar/react@2.7.0`, `blobatar@2.7.0`.
- **Pruebas:** `@playwright/test@1.58.2`, `node --test`.

### Backend y motor originales de ATLAS (`ATLAS/backend/requirements.txt`, `engine/`, `ml/`)
- **API Python:** `fastapi==0.142.1`, `uvicorn==0.54.0`, `pydantic==2.13.5`, `jsonschema==4.26.0`.
- **Verificación de identidad:** `google-auth[requests]==2.59.0`, `cachecontrol==0.14.4`.
- **Motor territorial y datos:** módulo `engine/` con contrato `engine_result/v1` y bundle territorial de **755 localidades** de Irapuato y Celaya (no trasladable a Consulta Territorial).

### Implicación para el traslado a Laravel / Blade
- El **sistema visual de ATLAS** (paleta `--navy`/`--teal`, tipografía `Manrope`, retículas CSS, tarjetas, avisos `.notice`, encabezados, acordeones nativos `<details>` y diseño responsivo) **no depende de React, Firebase ni FastAPI**: se traslada de forma directa a plantillas **Blade + CSS estándar** con un mínimo de JavaScript progresivo para accesibilidad de menús.
- La única dependencia externa de frontend que convendrá evaluar más adelante para la vista de mapa es **Leaflet** (para puntos válidos de Celaya), manteniendo siempre degradación limpia si fallan las teselas.

---

## 3. Requisitos de la propuesta TOPWEB vs. ampliaciones de ATLAS

| Categoría | Elementos concretos | Decisión para la base Laravel / Blade |
| --- | --- | --- |
| **Requisitos de la propuesta TOPWEB (`RF-01` a `RF-08`, `RNF-01` a `RNF-05`)** | 20 localidades de Celaya (`11007`); 3 indicadores ITER 2020 (`POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`); acceso autenticado con roles `consulta` y `administrador` en servidor; catálogo con búsqueda por nombre/CVEGEO; mapa de puntos sin inventar coordenadas; detalle trazable (0 válido vs `SIN_DATO`/`RESERVADO`/`NO_APLICA`); comparación A/B (`A ≠ B`, mismo periodo, sin ganador); fichas PDF reales desde servidor; CRUD administrativo; importación CSV atómica de 8 columnas; API REST documentada; usabilidad móvil sin overflow. | **Prioridad obligatoria.** Todas las vistas Blade y rutas futuras deben responder directamente a estos requisitos. |
| **Ampliaciones reutilizables de ATLAS (bajo costo, alto valor visual)** | Pantalla de inicio estructurada (hero, principios, recorrido en 4 pasos, FAQ en `<details>`, pie con atribución), encabezado adaptable con menú móvil y desplegable accesible, vista de metodología/fuentes/estados de información, modal de trazabilidad por indicador. | **Adoptables selectivamente** siempre que respeten la marca Consulta Territorial, no inventen datos y no bloqueen los requisitos obligatorios. |
| **Ampliaciones de ATLAS fuera de alcance (excluidas)** | Cobertura de Irapuato y bundle de 755 localidades; tipos de proyecto (vivienda/edificación/vialidad); factores de riesgo o aptitud para construir; experimento ML 2014; asistente Geo (`@blobatar/react`) y tour; planes comerciales (Básico/Pro/MAX), precios y cuotas; registro público abierto; cambio de rol desde el cliente; polígonos/hulls presentados como límites oficiales. | **No trasladar.** Retirar rutas, plantillas, estilos específicos y dependencias asociadas. |

---

## 4. Ruta sugerida de integración en la base Laravel / Blade

Sin modificar la base Laravel en desarrollo ni interferir con las tareas del equipo, este prototipo entrega una capa de presentación lista para copiarse cuando la base esté acordada:

1. **Estilos e interacción accesible:** copiar `public/css/atlas-blade.css` y `public/js/atlas-blade.js` al directorio `public/` de Laravel (o integrarlos en Vite si el proyecto usa `@vite`).
2. **Layout y parciales:** copiar `resources/views/layouts/app.blade.php` y `resources/views/partials/*.blade.php` a `resources/views/`.
3. **Vistas iniciales:** copiar `resources/views/pages/inicio.blade.php` y `resources/views/pages/consulta-estructura.blade.php` y sustituir el arreglo `$routes` por llamadas a `route(...)` de Laravel.
4. **Siguientes vistas por construir sobre el mismo layout (cuando existan controladores y BD):**
   - Acceso (`login.blade.php`, sin autorregistro).
   - Catálogo, mapa Leaflet y detalle (`consulta.blade.php`, `localidad.blade.php`).
   - Comparación A/B (`comparacion.blade.php`).
   - Plantillas PDF de servidor (`pdf/localidad.blade.php`, `pdf/comparacion.blade.php`).
   - Administración CRUD e importación CSV (`admin/index.blade.php`, `admin/importar.blade.php`).
