# Guion de pruebas humanas y formato de incidencias (J3)

- **Base técnica revisada:** `origin/main` en `1aa5f1a` (3 de diciembre de 2026)
- **Estado de ejecución:** **Pendiente de coordinación con Omar** (no se han ejecutado recorridos con personas usuarias en entorno hospedado; no se incluye evidencia inventada).
- **Regla de privacidad:** no registrar contraseñas, tokens, correos personales reales ni capturas con datos privados en este repositorio.

---

## 1. Condiciones previas

- Entorno objetivo identificado (URL o entorno local + SHA desplegado).
- Al menos **dos personas usuarias** (requisito RNF-03) probando en escritorio y en pantalla móvil (~360–390 px de ancho).
- Cuentas de prueba temporales controladas por Omar: una con rol **`consulta`** y una con rol **`administrador`**.

---

## 2. Guion de pruebas — Rol `consulta` (escritorio y móvil)

| Caso | Dispositivo | Pasos | Resultado esperado | Estado |
|---|---|---|---|---|
| **C-01** Acceso sin sesión | Escritorio | Abrir `/consulta` o intentar consultar sin iniciar sesión. | La aplicación solicita acceso / API responde `401` sin exponer datos. | Pendiente |
| **C-02** Inicio de sesión `consulta` | Escritorio | Ir a `/acceso` e iniciar sesión con cuenta `consulta`. | Acceso concedido; el perfil refleja rol `consulta` resuelto por servidor. | Pendiente |
| **C-03** Catálogo y búsqueda | Escritorio y móvil (360 px) | Abrir `/consulta`, buscar por nombre (ej. `Celaya`) y por `CVEGEO` (`110070001`). | Filtra correctamente sin desborde horizontal en móvil; `CVEGEO` conserva 9 dígitos. | Pendiente |
| **C-04** Mapa y detalle | Escritorio y móvil (360 px) | Seleccionar una localidad en catálogo/mapa y revisar su ficha de detalle. | Muestra los 3 indicadores con valor, unidad, universo, periodo y fuente; distingue `0` de dato faltante; sin dictamen de riesgo ni ganador. | Pendiente |
| **C-05** Comparación A/B | Escritorio y móvil (360 px) | Seleccionar dos localidades distintas (A y B); intentar también A = B. | Con A ≠ B muestra tabla comparativa sin ganador ni porcentajes de universos distintos; con A = B el servidor rechaza con `400 INVALID_COMPARISON`. | Pendiente |
| **C-06** Descarga de PDFs | Escritorio | Descargar ficha PDF individual y ficha PDF comparativa. | Ambos PDFs se abren correctamente, coinciden con la vista e incluyen fuente, periodo y fecha de emisión del servidor. | Pendiente |
| **C-07** Bloqueo de permisos (`403`) | Escritorio | Con sesión `consulta`, intentar acceder a `/administracion` o enviar una escritura a `/api/v1/admin/*`. | El servidor rechaza la operación con **`403`** y no modifica datos. | Pendiente |
| **C-08** Cierre de sesión | Escritorio | Cerrar sesión desde la interfaz y recargar `/consulta`. | Se limpia el estado local y el acceso vuelve a requerir autenticación (`401`). | Pendiente |

---

## 3. Guion de pruebas — Rol `administrador`

| Caso | Dispositivo | Pasos | Resultado esperado | Estado |
|---|---|---|---|---|
| **A-01** Acceso `administrador` | Escritorio | Iniciar sesión en `/acceso` con cuenta `administrador` y entrar a `/administracion`. | Carga catálogos y formularios de administración. | Pendiente |
| **A-02** CRUD de catálogo/observación | Escritorio | Crear un registro de prueba, editarlo y eliminarlo (dejando la base limpia). | Alta (`201`), edición (`200`) y baja (`204`, sin cuerpo) exitosas; cambios reflejados al recargar. | Pendiente |
| **A-03** Integridad referencial (`409`) | Escritorio | Intentar eliminar una localidad o fuente con observaciones asociadas. | El servidor rechaza con **`409`** y conserva el registro intacto. | Pendiente |
| **A-04** Validación (`422`) | Escritorio | Intentar guardar `CVEGEO` inválido (≠ 9 dígitos) o solo una coordenada (latitud sin longitud). | El servidor rechaza con **`422`** indicando el campo con error. | Pendiente |
| **A-05** Importación CSV con error (atomicidad) | Escritorio | Subir un CSV donde una fila es válida y otra tiene error o duplicado. | El servidor rechaza **todo el lote** (`422`/`409`) e informa fila y campo; **0 filas guardadas**. | Pendiente |
| **A-06** Importación CSV válida | Escritorio | Subir un CSV válido de prueba (8 columnas, estado `DISPONIBLE`, referencias existentes) y luego limpiar registro de prueba. | Lote aceptado y reflejado en consulta; al eliminar el registro de prueba la base queda intacta. | Pendiente |

---

## 4. Formato de registro de incidencias

Registrar cada fallo detectado durante las pruebas en una fila nueva (sin incluir credenciales ni datos privados):

| ID | Fecha (YYYY-MM-DD) | Revisión (SHA) | Entorno (local / hospedado, navegador, ancho px) | Pasos para reproducir | Resultado esperado | Resultado observado | Severidad (Alta / Media / Baja) | Estado (Abierta / En revisión / Resuelta) |
|---|---|---|---|---|---|---|---|---|
| *INC-001* | *(pendiente)* | *(SHA)* | *(ej. hospedado, Chrome móvil 360 px)* | *(pasos numerados)* | *(esperado)* | *(observado)* | *(severidad)* | *(estado)* |

---

## 5. Registro de sesiones ejecutadas (pendiente)

| Sesión | Fecha | Persona (rol anónimo, ej. Usuario 1) | Dispositivo / ancho | Casos ejecutados | Resultado general |
|---|---|---|---|---|---|
| 1 | Pendiente | Usuario 1 (`consulta`) | Pendiente | C-01 a C-08 | Pendiente de coordinación con Omar |
| 2 | Pendiente | Usuario 2 (`consulta` / `administrador`) | Pendiente | C-01 a C-08, A-01 a A-06 | Pendiente de coordinación con Omar |
