# A4 · Inventario visual y funcional de ATLAS frente a Laravel/Blade

Fecha: 3 de diciembre de 2026  
Base revisada: `main` `56e9062d9f1dfcb50aa84c67e782fb1a85fcf848`  
Inventario de origen: [INVENTARIO-ATLAS.md](../../prototipos/atlas-blade/INVENTARIO-ATLAS.md), que registra ATLAS `9047da8dc27a5753235cb2e717cd45a8fc2182a2`.

Esta revisión contrasta ese inventario con rutas, vistas, JavaScript, pruebas y capturas ya versionadas de Laravel. No modifica la aplicación, no ejecuta sesiones o servicios y no incorpora código React. El checkout local `ATLAS-referencias-Andres` no es el repositorio original ATLAS, así que no se usó como fuente del producto. Las observaciones sobre ATLAS se limitan a lo documentado en el inventario de procedencia.

## Resultado

La base Laravel ya contiene las pantallas académicas principales y conecta sus vistas con la API: acceso, consulta con catálogo/mapa/detalle/comparación, PDF y administración con CRUD e importación CSV. El documento de inventario anterior todavía describe esos bloques como prototipos y propone copiarlos a Laravel; esas instrucciones son históricas y ya no representan el estado actual.

La existencia de vistas y pruebas no demuestra por sí sola que una sesión Firebase real, los permisos hospedados, los mosaicos del mapa o el recorrido desplegado funcionen ahora. La implementación conserva estados explícitos para falta de configuración y errores; las capturas son evidencia visual de una revisión anterior, no una prueba de esos servicios.

## Cobertura actual

| Pantalla o función en ATLAS | Estado observado en `main` Laravel/Blade | Relación con la propuesta académica | Brecha o límite comprobable |
|---|---|---|---|
| Encabezado adaptable y navegación | Implementado en `layouts/base.blade.php` y `partials/header.blade.php`; rutas a inicio, consulta, administración y acceso. | Navegación de v1. | Las capturas muestran escritorio y menú móvil; esta revisión no ejecutó navegación en navegador. |
| Portada / landing | Implementada como página informativa; incluye una maqueta ilustrativa del workspace. | Presenta el objetivo y el alcance de v1. | La maqueta indica “Mapa de puntos (pendiente)” y controles inactivos aunque `/consulta` ya tiene integración. El texto de los botones “Ver estructura…” y “Revisar recorrido previsto” también suena a prototipo. |
| Consulta, catálogo y mapa | Vista Blade conectada por `public/js/consulta.js` a endpoints de lectura; mapa Leaflet usa coordenadas recibidas, muestra estados de autenticación/error y degradación ante fallo de teselas. | RF-02 y parte de RF-03. | La captura móvil muestra el fondo cartográfico gris y un aviso de teselas; la lista visible contiene solo el estado de esa captura. No demuestra disponibilidad de mosaicos ni 20 registros en un servicio actual. |
| Detalle trazable | La misma vista muestra indicador, unidad/universo, periodo, valor/estado, fuente y coordenadas cuando existen. | RF-03. | El detalle requiere respuesta válida de la API; no se probó una cuenta real en esta revisión. |
| Comparación A/B | Integrada en la consulta; endpoint `/api/v1/comparaciones`; la interfaz evita comparar una localidad consigo misma y no declara ganador. | RF-04. | Capturas y pruebas no equivalen a aceptación de recorrido con usuarios. |
| Fichas PDF | Botones y cliente PDF individual/comparativo conectados a endpoints Laravel; los controles permanecen inactivos hasta que hay sesión y selección válida. | RF-05. | Esta revisión no descargó ni abrió PDFs. |
| Acceso | Vista y cliente Firebase modular; no hay autorregistro; consulta y rol se muestran desde el perfil del servidor. | RF-01. | Captura de acceso enseña el estado “Acceso no configurado”; no constituye evidencia de inicio de sesión real. |
| Administración y CSV | Vista Blade y `administracion.js` conectados a rutas `/api/v1/admin/*`; incluye observaciones, localidades, indicadores, fuentes, confirmación de baja e importación. | RF-06 y RF-07. | El rol se debe verificar en servidor. La captura con el rótulo “Admin E2” es una imagen de interfaz, no prueba de una cuenta o autorización real. |
| Metodología, fuentes y estados como páginas independientes | No se identifican rutas/páginas Blade equivalentes. Las fuentes aparecen como metadatos de consulta y respuestas API. | Trazabilidad requerida en datos y pantallas, pero páginas informativas completas son ampliación. | No hay un catálogo editorial independiente de fuentes ni páginas de metodología/estados comparables al módulo ATLAS descrito. |
| Planes, cuotas, pagos, asistente Geo y tour | No implementados en Laravel actual. | Ampliaciones de ATLAS; fuera de la primera versión. | No añadirlos para cerrar la propuesta académica. |
| Cobertura extendida, factores territoriales y pantallas predictivas | No implementados como producto público de Laravel. | Ampliaciones posteriores. El informe ML integrado mantiene `experimental_no_apto_para_decisiones`. | No reutilizar el bundle de 755 localidades, factores o predicciones sin una decisión posterior de alcance y una revisión de procedencia. |

## Verificación por código

- Vistas web: `laravel/routes/web.php` enruta `/`, `/consulta`, `/administracion` y `/acceso` a `inicio.blade.php`, `consulta.blade.php`, `administracion.blade.php` y `acceso.blade.php`.
- API: `laravel/routes/api.php` registra perfil, localidades, detalle, fuentes, indicadores, comparación, PDF y operaciones administrativas. Las rutas administrativas llevan middleware de Firebase y rol administrador.
- Clientes: `laravel/public/js/firebase-sesion.js` centraliza la sesión y el envío Bearer; `consulta.js` gestiona catálogo, mapa, detalle, comparación y PDFs; `administracion.js` gestiona formularios y CSV.
- Pruebas existentes: `laravel/tests/Feature/{AccesoPerfilTest,AdministracionVistaTest,ConsultaVistaTest,PortadaNavegacionTest}.php` y pruebas PostgreSQL/API en `laravel/tests/Postgres/`. Sus fixtures de identidad son simulados cuando así lo indica el test; no deben presentarse como cuentas reales.

## Capturas visuales disponibles

Las siguientes imágenes ya estaban versionadas. El propio registro de verificación del repositorio las identifica como capturas sin datos personales ni credenciales. Aquí se enlazan como evidencia de composición y adaptación visual; no prueban servicios, sesión real ni el estado actual de un despliegue.

| Vista | Escritorio | Móvil |
|---|---|---|
| Portada | [1440 × 3870](../../laravel/docs/evidencias/laravel-inicio-1440.png) | [390 × 7676](../../laravel/docs/evidencias/laravel-inicio-390.png) |
| Acceso | [1440 × 900](../../laravel/docs/evidencias/laravel-acceso-1440.png) | [390 × 1510](../../laravel/docs/evidencias/laravel-acceso-390.png) |
| Consulta | [1440 × 1728](../../laravel/docs/evidencias/laravel-consulta-1440.png) | [390 × 2680](../../laravel/docs/evidencias/laravel-consulta-390.png) |
| Administración | [1440 × 900](../../laravel/docs/evidencias/laravel-administracion-1440.png) | [390 × 1667](../../laravel/docs/evidencias/laravel-administracion-390.png) |

Las capturas cubren 390 px; no acreditan el requisito móvil de 360 px. La portada móvil mide 7676 px de alto, por lo que conviene reducir secciones repetidas y subir la acción principal en el siguiente trabajo de diseño. Las vistas de consulta y administración apilan columnas en móvil; el mapa precede al panel de consulta.

## Revisión del PR #27

La referencia Git de solo lectura `refs/pull/27/head` está disponible localmente en `57470b31f4f1b2245d39bd7f2af478f66a765f13`, rama `shinra3245/topweb-t21-diseno-atlas`, sobre la base antigua `34b736b1d3fb40d554c651259ddd49c60a9ede01`. El diff contra el `main` revisado contiene 13 archivos y se limita a React/Vite y documentación del frontend; no modifica Laravel/Blade. Estado consultado con `gh pr view 27` el 4 de diciembre de 2026 (UTC): **OPEN**, sin fusionar, cabeza `57470b31f4f1b2245d39bd7f2af478f66a765f13` (última actualización 2026-12-03T20:33:57Z). Esta revisión no lo cierra ni lo integra.

Material visual que sí puede orientar el siguiente ajuste de Blade: jerarquía del encabezado, variables de color y espaciado, retícula adaptable, foco visible, iconos SVG decorativos con `aria-hidden`, y el orden de contenido en móvil. No conviene copiar el árbol React, `atlas.css` completo, SDKs o lógica de Firebase del PR: sus selectores y ciclo de vida no pertenecen a las plantillas Laravel actuales y podrían duplicar estilos o proveedores.

## Próximas acciones recomendadas

1. Corregir el texto de portada para dirigir a la consulta que ya existe y etiquetar la previsualización como maqueta, sin describir como pendiente una función conectada.
2. Simplificar la portada móvil y comprobar 360 px y escritorio; mantener el contenido de ampliaciones separado del recorrido académico.
3. Volver a capturar consulta y administración solo con fixtures o cuentas sintéticas identificadas, sin correos, tokens ni datos personales.
4. Omar verifica por separado el acceso Firebase real, autorización administrativa hospedada, mosaicos del mapa y descarga de PDFs en el entorno configurado.
5. Consultar a Omar el estado de PR #27 antes de cerrarlo o integrar algo. La revisión de esta rama no altera el PR ni propone fusionar React en Laravel.

## Límite de esta revisión

**Verificado:** lectura estática de rutas, vistas, scripts, pruebas, inventario previo y revisión visual de capturas PNG; diff Git local de PR #27 y su estado (OPEN) vía GitHub el 4 de diciembre de 2026.  
**No verificado:** comportamiento en navegador durante esta revisión, prueba a 360 px, Firebase real, permisos hospedados, teselas, PDFs descargados, revisión directa del repositorio ATLAS en el commit documentado.
