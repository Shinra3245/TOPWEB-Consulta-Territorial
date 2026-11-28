# Verificación de la base integrada

Revisión local del 18 de noviembre de2026. Rama `base/adaptacion-atlas`; cambios todavía sin commit/push. Esta evidencia cubre el scaffold, no la aceptación del producto final.

| Comprobación ejecutada | Resultado |
|---|---|
| `npm ci` en frontend | Instalación reproducible;0 vulnerabilidades reportadas |
| `npm test` |17 pruebas aprobadas |
| `npm run build` |Build correcto, Vite7.3.8 |
| `PYTHONDONTWRITEBYTECODE=1 /tmp/topweb-venv/bin/python -m pytest -p no:cacheprovider tests/backend` |38 pruebas aprobadas;1 aviso de deprecación Starlette/httpx |
| Backend en127.0.0.1:8018 y proxy Vite5188 |Health200; ready/localidades/fuentes503 NOT_CONFIGURED; ruta desconocida404, JSON en ambos puertos |
| Navegador real Orca, API apagada |Error recuperable visible, sin datos inventados |
| Navegador real, API encendida |API Disponible y recursos No configurado, sin error de conexión |
| Pantalla Estado a360×800 y1366×900 |Header legible y navegación corregida;360px sin overflow horizontal (scrollWidth=innerWidth=360) |
| Origen ATLAS |Árbol Git limpio; HEAD9047da8dc27a5753235cb2e717cd45a8fc2182a2 |

El entorno Python temporal fue aislado en `/tmp/topweb-venv`; README explica cómo crear uno propio en `.venv` ignorado por Git. No es dependencia de una ruta del autor para instalar el proyecto.

Cobertura: respuestas del scaffold, errores, coordenadas, CVEGEO, estado/valor, cliente HTTP y utilidades. Los fixtures se restringen a tests. La función provisional de autenticación rechaza todos los tokens; no acredita login real. El503 evita exponer datos mientras se implementa persistencia/identidad.

No verificado aún: datos oficiales integrados, mapa con20 puntos reales, PostgreSQL, permisos reales por rol, comparación, CSV, PDF, E2E completo, carga, despliegue y restauración. El respaldo sectorial documental está en `docs/justificacion/`; no se obtuvo contacto profesional y la entrega no incluye entrevista ni encuesta. El alcance técnico está descrito en [DEFINICION.md](../DEFINICION.md); la planificación se distribuye por separado. El aviso de deprecación de TestClient queda registrado para revisar al actualizar herramientas, sin fallos de prueba.

Las capturas de revisión se conservan como evidencia de la base; no contienen datos personales ni credenciales. La base no se ha publicado en GitHub ni desplegado como parte de este trabajo.

Capturas: [móvil](evidencias/estado-movil-api-desconectada.png), [escritorio](evidencias/estado-escritorio-api-desconectada.png), [mapa conectado sin datos](evidencias/mapa-base-sin-datos.png). El mapa conserva la atribución y muestra el catálogo pendiente sin marcadores ficticios.
