# Matriz de trazabilidad RF/RNF → código, prueba, evidencia y pendientes (Laravel vigente)

Estado: 3 de diciembre de 2026 (J2), `main` `1aa5f1a`. Fuente de los requisitos: [consigna explícita del profesor](../referencia/CONSIGNA-PROFESOR.md) (ancla académica), [propuesta entregada](../referencia/propuesta-entregada.pdf) y [DEFINICIÓN §7](../DEFINICION.md).

La columna **Estado** distingue explícitamente el alcance verificado en la implementación objetivo (**Laravel/Blade + PostgreSQL**):

- **Local (simulado):** implementado en `laravel/` y probado con PHPUnit + PostgreSQL desechable y **tokens Firebase simulados**. No demuestra Firebase real ni operación hospedada.
- **Parcial:** parte comprobada en local (o en infraestructura aislada sin recorrido completo), parte pendiente.
- **Sin probar:** sin comprobación en Laravel o sin evidencia verificable.

Ningún requisito está marcado como «aceptado»: la aceptación docente y la del equipo no constan en el repositorio. Los ensayos previos sobre React/FastAPI ([VERIFICACION](VERIFICACION.md), [AUDITORIA-T12](AUDITORIA-T12.md), [ENSAYO-T13](ENSAYO-T13.md)) se citan solo como antecedente del código previo y **no acreditan por sí solos a Laravel**.

---

## Requisitos funcionales (RF)

| ID | Código Laravel (`1aa5f1a`) | Pruebas Laravel | Entorno / Evidencia | Estado | Pendiente |
|---|---|---|---|---|---|
| **RF-01** Sesión y roles verificados en servidor | `laravel/app/Auth/VerificadorTokenFirebase.php`, `ProveedorCertificadosGoogle.php`; middlewares `AutenticarFirebase.php`, `ExigirRol.php`; `AccesoController.php`, `PerfilController.php` (`/acceso`, `GET /api/v1/perfil`) | `AutenticacionTest.php`, `AccesoPerfilTest.php`, `VerificadorTokenFirebaseTest.php`, `AutorizacionTest.php`, `PerfilPostgresTest.php` | Local simulado (`laravel/docs/AUTENTICACION.md`, PHPUnit + PostgreSQL desechable) | **Parcial** (local simulado) | Inicio de sesión y token **reales** de Firebase (`consulta-territorial-topweb`) en local y hospedado; prueba real de rol `consulta` (`403` en escritura) y `administrador` en despliegue; alta/revocación de cuentas reales. |
| **RF-02** Catálogo y mapa de 20 localidades | `laravel/app/Http/Controllers/Api/ConsultaController.php` (`GET /api/v1/localidades`, `/fuentes`, `/indicadores`), `ConsultaVistaController.php` (`/consulta`); `laravel/app/Datos/CargadorDatasetT02.php` | `ApiConsultaTest.php`, `ConsultaVistaTest.php`, `CargaDatasetT02Test.php`, `DatasetT02Test.php` | Local simulado (`laravel/docs/API-LECTURA.md`, `laravel/docs/CARGA-T02.md`) | **Parcial** (local simulado) | Teselas externas del mapa en navegador real hospedado; recorrido con personas usuarias; aceptación formal del dataset por el equipo. |
| **RF-03** Detalle trazable | `ConsultaController.php` (`GET /api/v1/localidades/{cvegeo}`); vista `/consulta` | `ApiConsultaTest.php`, `ConsultaVistaTest.php` | Local simulado (`laravel/docs/API-LECTURA.md`) | **Local (simulado)** | Validación en entorno hospedado con cuenta real y revisión visual con personas usuarias. |
| **RF-04** Comparación A/B | `ConsultaController.php` (`GET /api/v1/comparaciones`); vista `/consulta` | `ApiConsultaTest.php` (A≠B, sin ganador ni porcentajes de universos distintos), `ConsultaVistaTest.php` | Local simulado (`laravel/docs/API-LECTURA.md`) | **Local (simulado)** | Advertencia por periodos distintos (solo existe periodo 2020 cargado); validación hospedada con cuenta real. |
| **RF-05** Fichas PDF individual y comparativa | `laravel/app/Fichas/GeneradorFichas.php`, `FichasController.php` (`GET /api/v1/fichas/localidades/{cvegeo}/pdf`, `/fichas/comparacion/pdf`); descarga con Bearer en `/consulta` | `GeneradorFichasTest.php`, `ApiFichasTest.php`, `ConsultaVistaTest.php` | Local simulado (`laravel/docs/FICHAS-PDF.md`) | **Local (simulado)** | Descarga y revisión visual de PDFs desde entorno hospedado con sesión real; revisión por una persona usuaria. |
| **RF-06** Administración de catálogos y observaciones | `laravel/app/Http/Controllers/Api/AdminController.php` (CRUD `/api/v1/admin/localidades`, `/indicadores`, `/fuentes`, `/observaciones`), `AdminVistaController.php` (`/administracion`) | `ApiAdminTest.php`, `AdministracionVistaTest.php`, `AutorizacionTest.php` | Local simulado (`laravel/docs/API-ADMIN.md`) | **Parcial** (local simulado) | Operación real con cuenta `administrador` en entorno hospedado; decisión abierta sobre prefijo municipal `11007` en `CVEGEO`; sin auditoría de cambios ni alta de usuarios por API. |
| **RF-07** Carga CSV atómica | `laravel/app/Datos/ImportadorObservaciones.php`, `AdminController::importarObservaciones` (`POST /api/v1/admin/importaciones/observaciones`); vista `/administracion` | `ImportacionCsvTest.php`, `AdministracionVistaTest.php` | Local simulado (`laravel/docs/IMPORTACION-CSV.md`) | **Local (simulado)** | Reglas provisionales **no aceptadas** (2 MiB, 20 000 filas, BOM, 100 errores, solo `DISPONIBLE`); decidir si el CSV incluirá `nota`; prueba en entorno hospedado con administrador real. |
| **RF-08** API REST documentada | `laravel/routes/api.php`, `laravel/docs/API-LECTURA.md`, `API-ADMIN.md`, `FICHAS-PDF.md`, `IMPORTACION-CSV.md`; contrato previo `docs/contratos/openapi-v1.yaml` | Pruebas PHPUnit por grupo (`ApiConsultaTest`, `ApiAdminTest`, `ApiFichasTest`, `ImportacionCsvTest`) | Local simulado; colección Postman previa en [docs/postman](../postman/README.md) (validada contra FastAPI, **no contra Laravel**) | **Parcial** | **Repetir/alinear validación de contrato OpenAPI y colección Postman contra Laravel** (J4); verificar `verificar_contrato.py` o equivalente frente a rutas Laravel. |

---

## Requisitos no funcionales (RNF)

| ID | Código / Infraestructura (`1aa5f1a`) | Pruebas / ensayo | Entorno / Evidencia | Estado | Pendiente |
|---|---|---|---|---|---|
| **RNF-01** Seguridad | `AutenticarFirebase.php`, `ExigirRol.php`, `LimitarCuerpo.php`, `EncabezadosSeguridad.php`, `VerificarOrigen.php`, `ConfiguracionSegura.php`; `infra/cloudflare/worker.mjs` (HSTS y secreto de origen) | `AutenticacionTest.php`, `AutorizacionTest.php`, `VerificarOrigenTest.php`, `OrigenPublicoTest.php`, `ConfiguracionSeguraTest.php`, `infra/tests/redirecciones.test.mjs`, `laravel/tests/js/redirecciones.test.mjs` | Local simulado + entorno aislado Cloudflare→Render (`1aa5f1a`): HSTS, rechazo de acceso directo a `/salud/bd` | **Parcial** | Cifrado del tramo **pooler–PostgreSQL** (Omar); limitación de tasa (**no implementada**, ver [SEGURIDAD-OPERACION](SEGURIDAD-OPERACION.md)); repetir auditoría de seguridad (T12 se ejecutó sobre FastAPI, no sobre Laravel); validación real de permisos en despliegue. |
| **RNF-02** Rendimiento (p95 < 2 s, 20 usuarios) | Ensayo previo `tests/carga/*` (sobre FastAPI) | Sin ensayo de carga ejecutado sobre `laravel/` | Antecedente FastAPI en [ENSAYO-T13](ENSAYO-T13.md) (**no válido como evidencia de Laravel**) | **Sin probar** (en Laravel) | **Repetir ensayo de carga de 20 usuarios sobre Laravel** (o justificar alcance con el equipo/docente). |
| **RNF-03** Usabilidad (360 px, teclado, 2 usuarios) | Vistas Blade `laravel/resources/views/`, estilos y JS en `laravel/public/`; prototipos `prototipos/atlas-blade/` | `PortadaNavegacionTest.php`, `ConsultaVistaTest.php`, `AdministracionVistaTest.php` | Local (HTML/Blade); evidencia previa `dom-390.json` corresponde a React | **Parcial** | **Pruebas con al menos dos personas usuarias** (J3 + coordinación Omar); verificación de teclado/foco y móvil 360 px sobre las vistas Blade definitivas. |
| **RNF-04** Integridad | Migraciones y modelos `laravel/database/migrations/`, `laravel/app/Models/*`, `CargadorDatasetT02.php` | `MigracionesTest.php`, `RestriccionesTest.php`, `ModelosTest.php`, `CargaDatasetT02Test.php` | Local (PostgreSQL desechable, `laravel/docs/MODELO.md`) | **Local (simulado)** | Confirmación de integridad sobre base desplegada con dataset T02 cargado y aceptado por el equipo. |
| **RNF-05** Operación (health, registros, respaldo restaurado, revisión) | `SaludController.php` (`/salud`, `/salud/bd`), `ReporteErrorBaseDatos.php`; `infra/INTEGRACION.md`, `infra/PREPARACION-LARAVEL.md`, [guía operativa](OPERACION-RESPALDO-MONITOREO.md) | `ArranqueTest.php`, `ReporteErrorBaseDatosTest.php` y comprobación operativa manual del 4 dic. 2026 UTC | Render aislado→Worker: health y salud BD HTTP 200; backup `public` con 6 tablas/92 filas restaurado y comparado en PostgreSQL 17 desechable; datos iguales tras reinicio solo de aplicación. El Health Check Path de Render estaba vacío. | **Parcial** | La retención y la rutina son manuales; faltan backups programados, alertas y health check periódico. No es backup integral de Supabase ni valida todas las conexiones TLS. No restaurar en nube con esta evidencia. |

---

## Requisitos de la propuesta no cubiertos por RF/RNF y estado

| Elemento | Estado (`1aa5f1a`) |
|---|---|
| Despliegue independiente y publicación accesible | **Parcial:** entorno aislado responde por Cloudflare → Render (`1aa5f1a`) con HSTS y salud verificados; falta recorrido autenticado completo, cifrado pooler–PostgreSQL y cierre operativo (Omar). |
| Manual de usuario final y pruebas humanas | **Pendiente (J3):** sin manual de usuario final ni ejecución con personas usuarias. |
| Colección Postman contra Laravel | **Pendiente (J4):** la colección en [docs/postman](../postman/README.md) se validó contra FastAPI (T15), falta alinearla y probarla contra Laravel. |
| Respaldo profesional o sectorial | **Sin entrevista ni encuesta.** Existe expediente documental de fuentes oficiales ([docs/justificacion](../justificacion/README.md), [05-respaldo-profesional](../semana-1/05-respaldo-profesional.md)); no prueba demanda profesional. |
| Ampliaciones posteriores (ATLAS / ML) | **Fuera de la primera versión académica.** Inventario visual ATLAS pendiente (A4); ML auditado y evaluado en M1/M2 con veredicto `experimental_no_apto_para_decisiones` (cierre formal pendiente de Omar). |

---

## Lista concreta de pruebas y validaciones faltantes para Omar

1. **Firebase real y roles en entorno hospedado:** login/logout real (`consulta-territorial-topweb`), usuario `consulta` con `403` en ruta administrativa real, usuario `administrador` con operación autorizada, y token ausente/vencido (`401`).
2. **Cifrado y operación en nube:** cifrado del tramo pooler–PostgreSQL, ventana de reinicio/reconexión, revisión de logs sin datos sensibles y política/prueba de **respaldo y restauración operativos**.
3. **Ensayos del código previo por repetir o justificar en Laravel:** rendimiento con 20 usuarios (RNF-02, T13 fue sobre FastAPI), auditoría de seguridad sobre rutas Laravel (T12 fue sobre FastAPI) y ejecución coordinada de pruebas con personas usuarias (J3).
4. **Decisiones abiertas:** cierre formal de M2/M3 y PR #35 (J1), y acuerdo de equipo sobre límites CSV provisionales y prefijo `11007`.

---

## Cómo se mantiene esta matriz

Cada fila cita rutas verificables en `1aa5f1a` (`scripts/verificar_enlaces_docs.py` valida los enlaces locales). Ningún requisito cambia de estado solo por existir código o por haber pasado pruebas en la implementación anterior (React/FastAPI).
