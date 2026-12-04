# Inventario y clasificación de ATLAS para traslado a Laravel / Blade

> **Instantánea histórica:** este inventario describe el prototipo de presentación previo a la integración Laravel. Sus estados y pasos de copia ya no son vigentes. Para el contraste con el Laravel actual, consultar [A4 · Inventario visual y funcional de ATLAS frente a Laravel/Blade](../../docs/prototipos/REVISION-ATLAS-BLADE-A4.md). No copiar los archivos enumerados en la sección 4: las vistas, rutas y clientes actuales ya existen en `laravel/`.

Estudio visual y de código en modo **solo lectura** del proyecto original **ATLAS** (`https://github.com/Shinra3245/ATLAS`, revisión de procedencia `9047da8dc27a5753235cb2e717cd45a8fc2182a2`), sin modificar su directorio ni reutilizar credenciales, usuarios, secretos ni servicios productivos.

El usuario solicitó incorporar **todas las pantallas y funciones de ATLAS** y un flujo de fuentes y ML como **ampliación posterior** en el proyecto Laravel/Blade, separada de los **requisitos de la primera versión académica (v1)**. Este inventario clasifica lo que existe en ATLAS, lo que es prototipo o demostración, sus dependencias técnicas y los criterios de validación obligatorios antes de incorporar cada bloque (fuentes y procedencia, permisos y seguridad en servidor, viabilidad y límites reales, sin prometer capacidades ni predicciones).

---

## 1. Inventario de pantallas y componentes de ATLAS

| Pantalla / Componente en ATLAS | Archivos origen (solo lectura) | Clasificación en ATLAS | Encaje y etapa en Consulta Territorial (Laravel/Blade) |
| --- | --- | --- | --- |
| **Encabezado adaptable** | `frontend/src/components/Header.jsx`, `public-ui.css` | **Existente** (navegación pública, desplegable «Más», variante workspace y auth, menú móvil). | **Base de navegación (v1, prototipado aquí):** adaptado en `partials/header.blade.php`. Las entradas de módulos posteriores solo se habilitarán cuando existan y se validen. |
| **Pantalla inicial (Landing)** | `frontend/src/pages/Landing.jsx`, `styles.css` | **Existente** (hero con vista previa, 3 principios, aviso preliminar, 3 tarjetas de capacidades, 4 pasos, 4 perfiles, FAQ `<details>`, cierre y pie). | **Base visual (prototipado aquí):** adaptado en `pages/inicio.blade.php` para presentar v1 y distinguir con claridad las ampliaciones posteriores en evaluación. |
| **Espacio de consulta y mapa** | `frontend/src/App.jsx`, `components/Analysis.jsx`, `map/TerritoryMap.jsx` | **Existente** (2 columnas: mapa Leaflet + panel de selección y detalle; búsqueda por nombre/CVEGEO; selección A/B). | **Requisito de propuesta v1 (`RF-02`, `RF-03`):** en v1 cubre 20 localidades de Celaya (`11007`) y puntos válidos sin inventar coordenadas ni polígonos. Cobertura territorial adicional y factores extra pasan a ampliación posterior. |
| **Comparación A/B** | `frontend/src/components/Comparison.jsx` | **Existente** (tabla comparativa con misma matriz y sin ganador automático). | **Requisito de propuesta v1 (`RF-04`):** en v1 contrasta los 3 conteos ITER 2020 con periodo explícito y universos no divisibles. |
| **Ficha / Reporte** | `frontend/src/pages/Report.jsx`, `print.css` | **Existente parcial** (vista HTML de 3 páginas imprimible desde navegador vía `window.print()`, no PDF generado en servidor). | **Requisito de propuesta v1 (`RF-05`):** reutilizar su estructura visual generando **PDF real en servidor** (individual y comparativo). |
| **Acceso y registro** | `frontend/src/pages/Access.jsx`, `hooks/useAccount.js`, `services/firebase.mjs` | **Existente con dependencia externa** (Firebase Auth + registro público abierto + recuperación de contraseña). | **v1 (`RF-01`):** acceso con cuentas provisionadas y roles (`consulta`, `administrador`) resueltos solo en servidor. **Ampliación posterior:** evaluar flujo de registro solo si se define una política de alta segura sin autoasignación de roles. |
| **Panel de evidencia y carga** | `components/EvidenceDialog.jsx`, `LoadingDialog.jsx`, `GeoPulse.jsx` | **Existente** (modal de trazabilidad por factor y diálogo de progreso con cancelación). | **Ampliación solicitada posterior:** útil para trazabilidad detallada por variable, sujeta a contratos reales de fuentes y metadatos. |
| **Páginas informativas** | `pages/Information.jsx` (`Methodology`, `Sources`, `InformationStates`) | **Existente** (metodología, catálogo de fuentes con búsqueda y glosario de estados). | **Ampliación solicitada posterior (alineable con v1):** requiere poblarse exclusivamente con fuentes verificadas y estados aceptados (`DISPONIBLE`, `SIN_DATO`, `RESERVADO`, `NO_APLICA`). |
| **Planes, cuotas y bloqueo** | `pages/Plans.jsx`, `components/PlanGate.jsx`, `plans.mjs` | **Prototipo / demostración** (precios referenciales Básico/Pro/MAX sin cobros reales; cambio de rol desde cliente vía Firestore). | **Ampliación solicitada posterior (no implementada):** fuera de la v1 académica. Si se traslada en una etapa posterior, **no** se reutilizará el cambio de rol desde cliente ni Firestore como autorización; requiere diseño de permisos y cuotas controlado en servidor y validación de alcance/viabilidad. |
| **Asistente «Geo» y recorrido** | `components/Guide.jsx`, `components/Tour.jsx`, `backend/app/api/assistant.py` | **Prototipo / demostración** (mascota `@blobatar/react`, mensajes contextuales y recorrido guiado). | **Ampliación solicitada posterior (no implementada):** fuera de la v1 académica. Requiere validar utilidad, accesibilidad, costos/dependencias y que no emita conclusiones no respaldadas por datos. |
| **Experimento ML y flujo de fuentes/ML** | `ml/`, bloque predictivo en `Analysis.jsx` | **Prototipo experimental** (experimento histórico 2014 sin probabilidad publicada; declarado explícitamente sin utilidad predictiva). | **Ampliación solicitada posterior (no implementada):** fuera de la v1 académica. Cualquier componente futuro de fuentes y ML requiere validación de procedencia de datos, calidad, viabilidad técnica y presentación estricta como análisis exploratorio con límites explícitos — sin prometer predicciones ni dictámenes de riesgo o aptitud para construir. |
| **Cobertura territorial extendida (Irapuato y 755 localidades) y factores del motor** | `engine/`, bundle territorial de 755 localidades, tipos de proyecto | **Existente en ATLAS con procedencia parcial** (`CRS_UNKNOWN`, fuentes pendientes de cotejo). | **Ampliación solicitada posterior (no implementada):** fuera de la v1 académica. El bundle de 755 localidades y los factores adicionales solo podrían incorporarse en la ampliación tras cotejo documental, procedencia aceptada, verificación de CRS/licencias y viabilidad técnica, sin depender de servicios productivos de ATLAS. |
| **Administración CRUD e importación CSV** | *(No existe en ATLAS)* | **No existe en ATLAS** | **Requisito de propuesta v1 (`RF-06`, `RF-07`):** desarrollo propio en Laravel/Blade (alta/edición/baja de catálogos y observaciones + importación CSV atómica de 8 columnas). |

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
- **Motor territorial y datos:** módulo `engine/` con contrato `engine_result/v1`, experimentos en `ml/` y bundle territorial de **755 localidades** de Irapuato y Celaya.

### Implicación para el traslado a Laravel / Blade
- El **sistema visual de ATLAS** (paleta `--navy`/`--teal`, tipografía `Manrope`, retículas CSS, tarjetas, avisos `.notice`, encabezados, acordeones nativos `<details>` y diseño responsivo) **no depende de React, Firebase ni FastAPI**: se traslada directamente a plantillas **Blade + CSS estándar** con JavaScript progresivo mínimo para menús accesibles.
- Para el mapa de puntos en v1 se prevé integrar **Leaflet** con degradación limpia si fallan las teselas.
- Las dependencias ligadas a ampliaciones posteriores (motor territorial, flujo ML, asistente, planes) no se instalan ni acoplan a la base hasta validar su diseño y viabilidad en esa etapa.

---

## 3. Requisitos de la propuesta académica (v1) vs. ampliación ATLAS solicitada posterior

| Etapa / Categoría | Elementos concretos | Criterio de validación y estado |
| --- | --- | --- |
| **Primera versión académica (requisitos de la propuesta v1: `RF-01` a `RF-08`, `RNF-01` a `RNF-05`)** | 20 localidades de Celaya (`11007`); 3 indicadores ITER 2020 (`POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`); acceso autenticado con roles `consulta` y `administrador` en servidor; catálogo con búsqueda por nombre/CVEGEO; mapa de puntos sin inventar coordenadas; detalle trazable (0 válido vs `SIN_DATO`/`RESERVADO`/`NO_APLICA`); comparación A/B (`A ≠ B`, mismo periodo, sin ganador); fichas PDF reales desde servidor; CRUD administrativo; importación CSV atómica de 8 columnas; API REST documentada; usabilidad móvil sin overflow. | **Alcance obligatorio para acreditar v1.** No incluye ML, calificación de riesgos ni suscripciones/pagos. En este prototipo solo se entrega la capa visual/estructural Blade/CSS (sin lógica conectada). |
| **Ampliación ATLAS solicitada posterior (todas las demás pantallas y funciones de ATLAS + flujo de fuentes y ML)** | Cobertura adicional (Irapuato y bundle de 755 localidades), tipos de proyecto y factores territoriales, panel de evidencia extendida, páginas de metodología/fuentes/estados, experimento y flujo de fuentes/ML, asistente «Geo» y tour, pantallas de planes/cuotas y registro. | **Alcance adicional posterior, no implementado.** Cada bloque exige validación previa de: **(1) fuentes y procedencia documentada**, **(2) permisos y seguridad en servidor** (nunca roles en cliente ni Firestore como autorización, nunca credenciales/servicios de ATLAS), **(3) viabilidad técnica y de tiempo** y **(4) límites explícitos** (sin prometer predicciones ni emitir dictámenes de riesgo o aptitud para construir). |

---

## 4. Ruta sugerida de integración en la base Laravel / Blade (histórica; no ejecutar)

Sin modificar la base Laravel en `laravel/` ni interferir con el trabajo del equipo, este prototipo entrega una capa de presentación integrable cuando se acuerde su incorporación:

1. **Estilos e interacción accesible:** copiar `public/css/atlas-blade.css` y `public/js/atlas-blade.js` al directorio `public/` de Laravel (o integrarlos en Vite).
2. **Layout y parciales:** copiar `resources/views/layouts/app.blade.php` y `resources/views/partials/*.blade.php` a `resources/views/`.
3. **Vistas iniciales:** copiar `resources/views/pages/inicio.blade.php` y `resources/views/pages/consulta-estructura.blade.php`, sustituyendo el arreglo `$routes` por `route(...)` de Laravel.
4. **Siguientes vistas por construir por etapas:**
   - **Etapa v1 académica:** acceso (`login.blade.php`), catálogo/mapa/detalle, comparación A/B, plantillas PDF de servidor y administración CRUD + importación CSV.
   - **Etapa de ampliación ATLAS posterior (tras validar fuentes, permisos, seguridad y viabilidad):** metodología/fuentes/estados, evidencia extendida, pantallas adicionales de ATLAS y flujo exploratorio de fuentes/ML con límites explícitos.
