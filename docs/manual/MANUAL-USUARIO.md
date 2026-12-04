# Manual de usuario — Consulta Territorial (Laravel/Blade)

- **Base técnica revisada:** `origin/main` en `1aa5f1a` (3 de diciembre de 2026)
- **Alcance:** primera versión académica de Consulta Territorial (20 localidades del municipio de Celaya `11007`, tres indicadores ITER 2020: `POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`).
- **Nota de estado:** este manual describe el comportamiento implementado en `laravel/`. La ejecución y revisión con personas usuarias en entorno hospedado queda pendiente de coordinación con Omar (ver [GUION-PRUEBAS-HUMANAS.md](GUION-PRUEBAS-HUMANAS.md)).

---

## 1. Cómo interpretar los datos (reglas esenciales)

Antes de consultar o exportar fichas, considere estas cuatro reglas del sistema:

1. **Clave `CVEGEO`:** identificador oficial de **9 dígitos** conservado como texto (incluye ceros iniciales, p. ej. `110070001`).
2. **Cero (`0`) vs. dato faltante:**
   - **`0` es un valor numérico válido** (por ejemplo, cero viviendas con energía eléctrica).
   - **Dato faltante / no disponible** se muestra de forma explícita (nunca se convierte en `0`) y requiere nota/estado.
3. **Periodo y fuente:** cada observación indica su **periodo** (p. ej. `2020`), **unidad**, **universo** y **fuente** oficial (p. ej. `INEGI_CENSO_2020`).
4. **Sin dictámenes ni porcentajes indebidos:** Consulta Territorial **no** declara una localidad «ganadora», **no** calcula porcentajes mezclando universos distintos y **no** emite dictámenes de riesgo, inundación ni aptitud para construir.

---

## 2. Acceso y salida (`/acceso`)

1. Ingrese a la ruta `/acceso`.
2. Inicie sesión con la cuenta autorizada proporcionada por el equipo (identidad mediante **Firebase Authentication**; no existe registro público desde la pantalla).
3. El sistema verifica su token en el servidor y consulta su rol (`consulta` o `administrador`) en la tabla `usuarios` de PostgreSQL. La pantalla de acceso **no** permite elegir ni cambiar el rol.
4. **Salida (cierre de sesión):** use el botón de cerrar sesión desde la barra de navegación o `/acceso`. Al salir se limpia el estado de la vista y cualquier operación pendiente; las rutas protegidas volverán a responder `401` si no hay sesión activa.

*(Espacio reservado para captura de `/acceso` en entorno hospedado — pendiente de ejecución coordinada).*

---

## 3. Consulta territorial (`/consulta`)

Disponible para roles **`consulta`** y **`administrador`**.

### 3.1 Catálogo y mapa
- **Catálogo:** lista las localidades registradas con su `CVEGEO` (9 dígitos) y nombre. Puede filtrar usando el buscador por nombre o clave (`GET /api/v1/localidades`).
- **Mapa:** muestra únicamente las localidades que cuentan con un par de coordenadas válidas (`latitud`, `longitud`). Si una localidad no tiene coordenadas respaldadas, aparece en el catálogo sin inventar un punto en el mapa.

### 3.2 Detalle de localidad
- Seleccione una localidad del catálogo o del mapa para abrir su detalle (`GET /api/v1/localidades/{cvegeo}`).
- Se muestran los indicadores disponibles para el periodo consultado con su **valor**, **unidad**, **universo**, **estado** y **fuente**.

### 3.3 Comparación A/B
- Seleccione dos localidades **distintas** (A y B) para compararlas lado a lado (`GET /api/v1/comparaciones`).
- Si se intenta comparar la misma localidad consigo misma (`A = B`), el sistema rechaza la solicitud (`400 INVALID_COMPARISON`).
- La tabla comparativa presenta valores, unidades, periodos y fuentes sin marcar un ganador ni calcular razones entre universos incompatibles.

### 3.4 Descarga de fichas PDF
- **Ficha individual:** desde el detalle de una localidad, pulse descargar PDF (`GET /api/v1/fichas/localidades/{cvegeo}/pdf`).
- **Ficha comparativa:** desde la vista de comparación A/B, pulse descargar PDF (`GET /api/v1/fichas/comparacion/pdf`).
- La ficha incluye los mismos valores, unidades, fuentes, periodo y advertencias que la vista, más la fecha de emisión del servidor (distinta al año de los datos).

*(Espacio reservado para capturas de `/consulta` en escritorio y móvil — pendientes de ejecución coordinada).*

---

## 4. Administración (`/administracion`)

Disponible **únicamente para el rol `administrador`**. Si una cuenta con rol `consulta` intenta ejecutar una escritura en `/api/v1/admin/*`, el servidor responde **`403` (permiso denegado)**.

### 4.1 Gestión de catálogos y observaciones
Desde `/administracion` puede crear, editar y eliminar:
- **Localidades** (`/api/v1/admin/localidades`)
- **Indicadores** (`/api/v1/admin/indicadores`)
- **Fuentes** (`/api/v1/admin/fuentes`)
- **Observaciones** (`/api/v1/admin/observaciones`)

**Restricciones importantes:**
- **Baja protegida (`409`):** no es posible eliminar una localidad, indicador o fuente que tenga observaciones referenciadas.
- **Validación de campos (`422`):** `CVEGEO` debe ser texto de 9 dígitos; las coordenadas deben enviarse como par válido o ambas vacías; una observación es única por `(localidad, indicador, periodo)`.
- **Sin alta de usuarios por interfaz:** la administración de cuentas y roles se realiza fuera de la aplicación web.

### 4.2 Importación CSV de observaciones (atómica)
Ruta de API: `POST /api/v1/admin/importaciones/observaciones` (formulario multipart en `/administracion`).

El archivo debe incluir exactamente **8 columnas**:

```text
clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente
110070001,Celaya,POBTOT,2020,persona,378143,DISPONIBLE,INEGI_CENSO_2020
```

**Reglas y errores frecuentes:**
- **Atomicidad:** el servidor valida **todo el archivo** antes de escribir. Si existe **un solo error de formato/validación (`422`) o un duplicado (`409`)**, se rechaza el lote completo y **no se guarda ninguna fila**.
- **Referencias previas:** el importador no crea localidades, indicadores ni fuentes inexistentes; deben existir previamente en los catálogos.
- **Límites provisionales vigentes** *(pendientes de acuerdo final del equipo)*: tamaño máximo **2 MiB** (`413` si se excede), máximo **20 000 filas**, tolerancia de BOM UTF-8, hasta **100 errores** reportados por fila/campo, y únicamente estado `DISPONIBLE` (el formato actual de 8 columnas no incluye columna `nota`).
- **Tipo de archivo (`415`):** solo se aceptan archivos CSV válidos.

---

## 5. Mensajes de error comunes

| Código HTTP | Qué significa para la persona usuaria | Qué hacer |
|---|---|---|
| `400` | Solicitud no válida, p. ej. comparar una localidad consigo misma (`INVALID_COMPARISON`). | Elegir dos localidades distintas. |
| `401` | Sesión ausente, vencida o token inválido. | Volver a `/acceso` e iniciar sesión nuevamente. |
| `403` | La cuenta autenticada no tiene rol `administrador`. | Usar una cuenta autorizada para administración o volver a `/consulta`. |
| `404` | La localidad, indicador, fuente u observación no existe. | Verificar la clave (`CVEGEO` de 9 dígitos) o actualizar la lista. |
| `409` | Conflicto: registro duplicado o intento de eliminar un catálogo en uso. | Revisar si la observación ya existe o retirar primero referencias dependientes. |
| `413` | Archivo o cuerpo demasiado grande (supera el límite vigente). | Reducir el tamaño del archivo CSV (máx. provisional 2 MiB). |
| `415` | Tipo de medio no soportado. | Verificar que se está enviando un archivo CSV válido. |
| `422` | Error de validación en campos o filas del CSV. | Corregir exactamente la fila y campo indicados por el servidor y reintentar. |
| `503` | Servicio de autenticación o base de datos no disponible. | Reportar incidencia al equipo técnico (ver [GUION-PRUEBAS-HUMANAS.md](GUION-PRUEBAS-HUMANAS.md)). |
