# Índice de entrega — Consulta Territorial (TOPWEB)

- **Base verificada:** `origin/main` en `d0a6631` (3 de diciembre de 2026); el cierre operativo se registra en [VERIFICACION.md](base/VERIFICACION.md).
- **Estado de la entrega:** **En preparación (no cerrada).** Este índice consolida la documentación técnica, pruebas y límites vigentes; la entrega final no se declara lista hasta incorporar los resultados de validación real en nube y pruebas humanas a cargo de Omar.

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
- **Colección Postman y compatibilidad Laravel:** [docs/postman/README.md](postman/README.md) (tokens vacíos, lecturas separadas de escrituras destructivas; Laravel expone 21 rutas `/api/v1/*`; la colección cubre 20 (7 de lectura + 13 administrativas), no cubre `GET /perfil` y sus sondas `/health`/`/ready` no existen en Laravel; **compatibilidad por contraste estático, sin ejecución Postman/Newman contra Laravel**).
- **Antecedentes y ensayos del código previo (React/FastAPI):** [VERIFICACION.md](base/VERIFICACION.md), [AUDITORIA-T12.md](base/AUDITORIA-T12.md), [ENSAYO-T13.md](base/ENSAYO-T13.md), [GUIA-REPRODUCIBLE.md](base/GUIA-REPRODUCIBLE.md).

---

## 4. Ampliación experimental de Machine Learning (fuera del alcance obligatorio)

- [Auditoría M1 de ATLAS](ml/AUDITORIA-ML-M1.md)
- [Informe del experimento M2 sin fuga](ml/INFORME-EXPERIMENTO-M2.md) — veredicto **`experimental_no_apto_para_decisiones`**.
- Conciliación y propuesta de cierre J1 (`docs/ml/CONCILIACION-Y-CIERRE-M1-M2.md`, en PR `docs/ml-conciliacion-j1`; decisión formal pendiente de Omar).

---

## 5. Límites y pendientes antes del cierre final

1. **Cierre de nube (Omar):** el servicio Laravel aislado conservó sus conteos tras reinicio de aplicación; el respaldo de `public` se restauró y comparó solo en PostgreSQL desechable. Siguen pendientes el recorrido con Firebase real y roles humanos, automatizar backups/monitoreo y acreditar cifrado para todas las conexiones; no se restauró sobre nube.
2. **Pruebas humanas (J3 + Omar):** ejecución de recorridos en escritorio y móvil con al menos dos personas usuarias.
3. **Ensayos sobre Laravel:** ejecución de colección Postman/Newman contra Laravel local, y repetir o justificar ensayos de carga (20 usuarios) y seguridad que solo se ejecutaron sobre FastAPI.
4. **Decisiones abiertas del equipo:** límites provisionales de CSV (2 MiB, 20 000 filas, solo `DISPONIBLE`), prefijo `11007` en `CVEGEO` y cierre formal de M2/M3.
