# Índice de entrega — Consulta Territorial (TOPWEB)

- **Base verificada:** `origin/main` en `6ee1f54` (4 de diciembre de 2026); incluye el registro de correo verificado del PR #66. El cierre operativo se registra en [VERIFICACION.md](base/VERIFICACION.md).
- **Estado de la entrega:** **En preparación (no cerrada).** Los recorridos hospedados y las pruebas Newman están documentados; permanecen pendientes la aceptación mediante pruebas humanas y las decisiones operativas propuestas.

---

## 1. Propuesta académica, alcance y definición

- **Ancla académica:** [consigna explícita del profesor](referencia/CONSIGNA-PROFESOR.md), [propuesta entregada](referencia/propuesta-entregada.pdf) y [contraste de cumplimiento](referencia/CONTRASTE-CUMPLIMIENTO.md).
- [README del repositorio](../README.md): panorama general y estado de la implementación.
- [Definición técnica vigente](DEFINICION.md): alcance académico (20 localidades de Celaya `11007`, 3 indicadores ITER 2020), arquitectura objetivo (**Laravel/Blade + PostgreSQL + Firebase Authentication**) y ampliaciones posteriores.
- [Expediente de justificación sectorial](justificacion/README.md) y [respaldo profesional documental](semana-1/05-respaldo-profesional.md): sustento normativo y de planeación oficial (sin entrevista ni encuesta).
- [Fuentes y calidad del dataset T02](semana-1/04-fuentes-calidad.md): catálogo de 20 localidades, coordenadas y validación contra ITER 2020.

---

## 2. Implementación objetivo (Laravel/Blade) e infraestructura

- [Guía de Laravel](../laravel/README.md) y documentación modular:
  - [Modelo relacional PostgreSQL](../laravel/docs/MODELO.md)
  - [Autenticación Firebase y roles](../laravel/docs/AUTENTICACION.md)
  - [Cargador del dataset T02](../laravel/docs/CARGA-T02.md)
  - [API de lectura `/api/v1`](../laravel/docs/API-LECTURA.md)
  - [Fichas PDF](../laravel/docs/FICHAS-PDF.md)
  - [API de administración](../laravel/docs/API-ADMIN.md)
  - [Importación CSV atómica](../laravel/docs/IMPORTACION-CSV.md)
- Infraestructura: [infra/README.md](../infra/README.md), [infra/PREPARACION-LARAVEL.md](../infra/PREPARACION-LARAVEL.md), [infra/INTEGRACION.md](../infra/INTEGRACION.md).
- Operación manual de respaldo `public`, restauración PostgreSQL desechable, retención y monitoreo: [guía operativa](base/OPERACION-RESPALDO-MONITOREO.md).

---

## 3. Matriz de requisitos, manual, pruebas y Postman

- **Matriz RF/RNF vigente:** [docs/base/MATRIZ-RF-RNF.md](base/MATRIZ-RF-RNF.md) *(actualizada en J2 contra `laravel/` en `1aa5f1a`)*.
- **Manual de usuario y guion de pruebas humanas:** entregables de J3 (`docs/manual/MANUAL-USUARIO.md` y `docs/manual/GUION-PRUEBAS-HUMANAS.md`, en PR `docs/manual-pruebas-j3`).
- **Colección Postman y Newman:** [docs/postman/README.md](postman/README.md) documenta cobertura sincronizada con las rutas Laravel (22 rutas `/api/v1`, además de `/salud` y `/salud/bd`) y Newman 6.2.3 contra Laravel con PostgreSQL desechable y Firebase simulado ([PR #65](https://github.com/Shinra3245/TOPWEB-Consulta-Territorial/pull/65)); no se ejecutó contra el entorno hospedado ni en la GUI de Postman. El OpenAPI FastAPI histórico es una comprobación secundaria, no el generador de rutas.
- **Recorridos hospedados:** [rol consulta](base/RECORRIDO-HOSPEDADO-CONSULTA.md) y [administración, observaciones y CSV](base/RECORRIDO-HOSPEDADO-ADMINISTRADOR.md), evidencias de los PR [#63](https://github.com/Shinra3245/TOPWEB-Consulta-Territorial/pull/63) y [#64](https://github.com/Shinra3245/TOPWEB-Consulta-Territorial/pull/64). Corresponden a recorridos con sesión y llamadas del cliente real; no equivalen a pruebas humanas completas de formularios ni a pruebas de registro/correo real.
- **Antecedentes y ensayos del código previo (React/FastAPI):** [VERIFICACION.md](base/VERIFICACION.md), [AUDITORIA-T12.md](base/AUDITORIA-T12.md), [ENSAYO-T13.md](base/ENSAYO-T13.md), [GUIA-REPRODUCIBLE.md](base/GUIA-REPRODUCIBLE.md).

---

## 4. Ampliación experimental de Machine Learning (fuera del alcance obligatorio)

- [Auditoría M1 de ATLAS](ml/AUDITORIA-ML-M1.md)
- [Informe del experimento M2 sin fuga](ml/INFORME-EXPERIMENTO-M2.md) — veredicto **`experimental_no_apto_para_decisiones`**.
- Conciliación y propuesta de cierre J1 (`docs/ml/CONCILIACION-Y-CIERRE-M1-M2.md`, en PR `docs/ml-conciliacion-j1`; decisión formal pendiente de Omar).

---

## 5. Límites y pendientes antes del cierre final

1. **Operación de nube:** la persistencia tras reinicio de aplicación está comprobada; el respaldo `public` se restauró y comparó solo en PostgreSQL desechable. El panel Render aislado muestra `verify-full` con CA y `/salud/bd` completó `select 1`. Una verificación previa separada, registrada el 4 de diciembre de 2026 a las 04:37 UTC, confirmó SSL enforcement activo en Supabase y `pg_stat_ssl.ssl=true`/TLS 1.3 en una conexión nueva por pooler. Estas evidencias corresponden a comprobaciones concretas y no acreditan TLS en cada conexión concurrente. Respaldos y monitoreo productivos siguen manuales; no se restauró sobre nube.
2. **Registro y correo:** el PR #66 integra la exigencia de `email_verified` y el alta idempotente restringida al proveedor password. La cobertura automatizada usa tokens y Firebase simulados; **no se envió correo real ni se creó una cuenta real de Firebase**.
3. **Pruebas humanas (J3 + Omar):** siguen pendientes recorridos evaluados en escritorio y móvil con al menos dos personas; los PR #63/#64 son evidencia de validación hospedada, no sustituyen esa aceptación ni evalúan todos los formularios o escenarios de dato faltante.
4. **Rendimiento:** siguen pendientes repetir o justificar en Laravel los ensayos de carga (20 usuarios) y seguridad que se ejecutaron sobre FastAPI; Newman no cubre rendimiento.
5. **Decisiones abiertas del equipo:** retención manual y objetivos RPO/RTO de la [guía operativa](base/OPERACION-RESPALDO-MONITOREO.md) son propuestas no aceptadas. También siguen pendientes los límites provisionales CSV (2 MiB, 20 000 filas, solo `DISPONIBLE`), prefijo `11007` en `CVEGEO` y cierre formal de M2/M3.
