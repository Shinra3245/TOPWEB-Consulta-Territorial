# Prototipo independiente de interfaz Blade / CSS (derivado de ATLAS)

Prototipo aislado de estructura visual, navegación y pantalla inicial para **Consulta Territorial** (primera versión académica: 20 localidades de Celaya `11007` y tres conteos ITER 2020: `POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`), construido en plantillas **Laravel Blade** y **CSS** basadas fielmente en el sistema visual del proyecto original **ATLAS**.

Este directorio convive sin interferir con la base Laravel (`laravel/`) ni con las ramas o tareas de Andrés y Jesús, y puede revisarse de forma aislada sin exigir Firebase, Supabase ni instalación de Laravel.

---

## 1. Contenido del directorio

- [INVENTARIO-ATLAS.md](INVENTARIO-ATLAS.md): estudio visual y de código de ATLAS en modo solo lectura; clasifica funciones existentes, prototipos/demostraciones y dependencias técnicas, y separa los **requisitos de la primera versión académica** frente a la **ampliación ATLAS solicitada posterior** (todas las demás pantallas y funciones de ATLAS y un flujo de fuentes y ML, sujetas a validación de fuentes, permisos, seguridad, viabilidad y procedencia, sin prometer capacidades ni predicciones).
- `resources/views/layouts/app.blade.php`: plantilla maestra HTML5 (`lang="es"`), enlace `skip-link`, favicon SVG embebido, encabezado, pie y carga de CSS/JS.
- `resources/views/partials/`:
  - `brand.blade.php`: identidad visual **Consulta Territorial · Celaya · ITER 2020** (SVG propio inspirado en el lenguaje geométrico de ATLAS, sin copiar logotipos ni fotografías).
  - `header.blade.php`: barra de navegación adaptable (contexto `landing` con enlaces de sección y desplegable accesible «Vistas», y contexto `workspace`; menú móvil hamburguesa; indicador explícito de acceso inactivo en el prototipo).
  - `footer.blade.php`: pie de página con cobertura v1 y atribución explícita de procedencia de ATLAS.
  - `notice.blade.php`: componente de aviso informativo o de advertencia.
- `resources/views/pages/`:
  - `inicio.blade.php`: pantalla inicial derivada fielmente de `Landing.jsx` de ATLAS, con lenguaje orientado a producto (sin exponer IDs internos `RF-*` ni nombres de stack como texto de producto), sin datos inventados y distinguiendo v1 de las ampliaciones posteriores en evaluación.
  - `consulta-estructura.blade.php`: maqueta de la vista en dos columnas (contenedor de mapa + panel de consulta e indicadores ITER 2020) con todos los controles no implementados explícitamente deshabilitados (`disabled` y `aria-disabled="true"`).
- `public/css/atlas-blade.css`: sistema de tokens, componentes y reglas responsivas (`1440 px` y `390 px`, foco visible y `prefers-reduced-motion`).
- `public/js/atlas-blade.js`: JavaScript mínimo progresivo exclusivamente para accesibilidad del menú móvil y del desplegable «Vistas» (tecla `Escape`, clic exterior y `aria-expanded`).
- `preview/`: utilidades de revisión aislada con PHP CLI (`blade_render.php`, `server.php`, `validar.php`), sin requerir Composer ni Laravel instalado.
- `evidencias/`: capturas reales obtenidas en navegador (Google Chrome headless vía Playwright) a `1440 px` y `390 px`.

---

## 2. Cómo revisarlo de forma aislada (sin Laravel, Firebase ni Supabase)

Requisitos: únicamente `php` (probado con PHP 8.5.13). Desde la raíz del repositorio:

```bash
php -S 127.0.0.1:8088 prototipos/atlas-blade/preview/server.php
```

Rutas disponibles en el servidor de previsualización:
- `http://127.0.0.1:8088/` — Pantalla inicial (`pages/inicio.blade.php`).
- `http://127.0.0.1:8088/consulta` — Maqueta estructural del espacio de consulta (`pages/consulta-estructura.blade.php`).

---

## 3. Validaciones ejecutadas y evidencia visual

### Sintaxis, compilación Blade y accesibilidad básica

```bash
php prototipos/atlas-blade/preview/validar.php
node --check prototipos/atlas-blade/public/js/atlas-blade.js
```

Resultados comprobados:
- **12/12 comprobaciones superadas:** `php -l` en scripts de `preview/`, compilación y `php -l` en las 7 plantillas `.blade.php`, y verificación de HTML renderizado (`lang="es"`, `.skip-link`, `<main id="main-content">`, exactamente un `<h1>` por vista, `<nav aria-label=...>`, sin directivas Blade sin compilar).
- **JavaScript:** sintaxis válida con `node --check`.

### Presentación en navegador real (`1440 px` y `390 px`)

Comprobado con Playwright + Google Chrome headless contra `php -S 127.0.0.1:18088 prototipos/atlas-blade/preview/server.php`:
- HTTP `200` en `/` y `/consulta`, `0` errores de consola, `0` errores de página y `0` peticiones fallidas.
- **Sin desbordamiento horizontal** (sin ocultar con `overflow-x: clip`):
  - `/` a `1440 × 900`: `scrollWidth = 1440 <= innerWidth = 1440` — [inicio-1440.png](evidencias/inicio-1440.png)
  - `/` a `390 × 844`: `scrollWidth = 390 <= innerWidth = 390` — [inicio-390.png](evidencias/inicio-390.png)
  - `/consulta` a `1440 × 900`: `scrollWidth = 1440 <= innerWidth = 1440` — [consulta-1440.png](evidencias/consulta-1440.png)
  - `/consulta` a `390 × 844`: `scrollWidth = 390 <= innerWidth = 390` — [consulta-390.png](evidencias/consulta-390.png)
- Interacciones verificadas: apertura y cierre por `Escape` del desplegable «Vistas» en `1440 px`, apertura y cierre del menú móvil en `390 px`, despliegue de preguntas frecuentes (`<details>`), y verificación de que todos los controles de formulario en `/consulta` permanecen deshabilitados (`enabledMainControls = 0`).

---

## 4. Límites y funciones no implementadas (declaración explícita)

Este prototipo cubre **únicamente estructura visual, navegación y plantillas Blade/CSS**. **No implementa**:

1. **Autenticación ni autorización (`RF-01`):** no hay inicio de sesión, sesiones ni resolución de roles (`consulta` / `administrador`) en servidor; nunca se introduce selección de rol en cliente.
2. **Base de datos ni catálogo real (`RF-02`, `RF-03`):** no consulta PostgreSQL ni carga las 20 localidades de Celaya ni sus conteos ITER 2020; no se muestran cifras ficticias.
3. **Mapa interactivo:** el contenedor de mapa es estructural y no carga teselas ni inventa coordenadas o polígonos.
4. **Comparación A/B operativa (`RF-04`):** los selectores A/B y botones de comparación están deshabilitados.
5. **Generación de fichas PDF (`RF-05`):** no genera ni descarga archivos PDF.
6. **Administración CRUD ni importación CSV (`RF-06`, `RF-07`):** no existen formularios de alta/edición/baja ni carga de CSV en este prototipo.
7. **Ampliación ATLAS posterior:** las pantallas y funciones adicionales de ATLAS (cobertura extendida, factores territoriales, evidencia extendida, metodología/fuentes/estados, flujo de fuentes/ML, asistente, planes/cuotas y registro) están inventariadas como alcance posterior solicitado, **no implementadas**, y sujetas a validación de fuentes, permisos, seguridad, viabilidad y procedencia.
8. **Pruebas con usuarios humanos ni auditoría WCAG completa:** se validaron hitos básicos de accesibilidad estructural (landmarks, foco, teclado en menús, contraste visual y `390 px` sin overflow), lo cual no sustituye pruebas de usabilidad con personas (`RNF-03`).

---

## 5. Atribución y procedencia

La estructura visual, paleta, jerarquía tipográfica y composición derivan selectivamente del proyecto **ATLAS** (`https://github.com/Shinra3245/ATLAS`, revisión `9047da8dc27a5753235cb2e717cd45a8fc2182a2`), reutilizado con autorización académica documentada en [docs/DEFINICION.md](../../docs/DEFINICION.md) y [docs/base/PROCEDENCIA.md](../../docs/base/PROCEDENCIA.md). No se copiaron credenciales, usuarios, secretos, servicios, fotografías ni datos de ATLAS.
