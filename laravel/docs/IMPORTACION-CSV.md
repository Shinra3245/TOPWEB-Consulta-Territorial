# Importación CSV de observaciones (`POST /api/v1/admin/importaciones/observaciones`)

Equivale a `backend/app/services/importacion.py` y a la ruta del [contrato](../../docs/contratos/API-v1.md).

Código:

- `app/Datos/ImportadorObservaciones.php`: lector CSV estricto y validación del lote.
- `AdminController::importarObservaciones`: multipart, tipo y transacción.
- Límites: `docker/apache.conf`, `LimitarCuerpo` y el `php.ini` de la imagen.

**Decisión explícita: un solo error rechaza todo el lote.**

## Formato

Envío `multipart/form-data` con una parte `archivo`, de tipo `text/csv`, `application/csv` o `application/vnd.ms-excel`. El archivo va en UTF-8 (BOM tolerado), separado por comas, con comillas dobles RFC 4180. La primera línea debe ser exactamente:

`clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente`

Respuesta `201 {"insertadas": n}`. Las líneas en blanco no cuentan. `fila` es la línea del archivo donde empieza el registro; el encabezado es la línea 1.

Errores por fila (`422 VALIDATION_ERROR`, `details` = `[{fila, columna, codigo, mensaje}]`), idénticos al backend previo:

- `ENCABEZADO_INVALIDO`, `ARCHIVO_SIN_FILAS`, `DEMASIADAS_FILAS`, `CODIFICACION_INVALIDA`, `CSV_MALFORMADO`, `COLUMNAS_INCORRECTAS`
- `CLAVE_INVALIDA`, `LOCALIDAD_INEXISTENTE`, `NOMBRE_NO_COINCIDE`
- `INDICADOR_INEXISTENTE`, `UNIDAD_NO_COINCIDE`, `PERIODO_INVALIDO`
- `ESTADO_INVALIDO`, `VALOR_INVALIDO`, `ESTADO_VALOR_INCONSISTENTE`, `NOTA_REQUERIDA`
- `FUENTE_INEXISTENTE`, `DUPLICADO_EN_ARCHIVO`, `DUPLICADO_EN_BD`

## Límites provisionales (T09, pendientes de acuerdo del equipo)

- **Archivo**: 2 MiB exactos (2 097 152 bytes). Uno mayor responde 413 `FILE_TOO_LARGE` dentro de Laravel, o `PAYLOAD_TOO_LARGE` si lo corta antes Apache.
- **Solicitud completa**: 2 MiB + 16 KiB = **2 113 536 bytes**, para el archivo más la envoltura multipart (delimitadores y cabeceras de parte). La envoltura medida con `curl -F` es de **193 bytes**. Los 16 KiB toleran nombres de archivo y delimitadores largos sin permitir otro archivo.
- **Filas y errores**: 20 000 filas de datos; se reportan como máximo 100 errores, y el mensaje indica el total.
- **Valores**: `valor` solo dígitos (de 1 a 19, hasta el máximo de bigint, sin redondeo). Solo se importan observaciones `DISPONIBLE` sin nota. Los otros estados exigen nota, el CSV no la trae y responden `NOTA_REQUERIDA`; se registran con `POST /admin/observaciones`.
- **Sin sobrescribir**: una observación ya existente da `DUPLICADO_EN_BD`.

## Atomicidad e integridad

Se valida el archivo completo antes de escribir. Luego se inserta por lotes de 1 000 filas dentro de **una** transacción.

Si otra solicitud guarda la misma combinación entre la validación y el INSERT, el UNIQUE de PostgreSQL lo detecta: 409 `CONFLICT`, se revierte todo el lote y la respuesta no contiene SQL.

## Orden de control y límites de tamaño

1. **Apache** (`mod_rewrite`), antes de invocar PHP y sin leer el cuerpo:
   - `Transfer-Encoding` → 411;
   - `Content-Length` no numérico → 413;
   - en esta ruta, `Content-Length` > 2 113 536 → 413;
   - en cualquier otra ruta, > 1 048 576 → 413 (los cuerpos JSON siguen en 1 MiB).

   La ruta se compara con la línea de solicitud original (`THE_REQUEST`), porque el `.htaccess` de Laravel reescribe internamente a `/index.php` y las reglas se vuelven a evaluar. Una ruta codificada o con barra final no coincide y conserva el límite de 1 MiB, que es la dirección segura. `LimitRequestBody 2113536` queda como tope.
2. **PHP**: `upload_max_filesize = 2M`, `post_max_size = 2113536`, `max_file_uploads = 1`. mod_php procesa el multipart **antes** de Laravel, es decir **antes de la autenticación**, y escribe la parte en un temporal. Está acotado por (1): como máximo 2 113 536 bytes por solicitud. PHP elimina el temporal al terminar, y el controlador también lo elimina en `finally`.
3. **Laravel**: `LimitarCuerpo` aplica el mismo límite por ruta. Después vienen `firebase` (401) y `rol:administrador` (403).
4. **Controlador**:
   - sin `multipart/form-data` o sin la parte `archivo` → 415;
   - tipo de parte no CSV → 415;
   - archivo > 2 MiB → 413;
   - contenido ZIP/XLSX (`PK\x03\x04`, `PK\x05\x06`), gzip o con NUL → 415, sin interpretarlo.

   La lectura del temporal está acotada a 2 MiB + 1 y el descriptor se cierra siempre.

**CORS**: la aplicación se sirve en el mismo origen y Laravel no publica configuración CORS. Los 411/413 de Apache no llevan cabeceras CORS; un cliente de otro origen los vería como error de red.

## Amenazas consideradas

| Amenaza | Medida |
|---|---|
| Cuerpo enorme, `Content-Length` falso o chunked | Rechazo en Apache antes de PHP (0 bytes leídos en la prueba) |
| Subida anónima que llena el disco | Como máximo 2 113 536 bytes por solicitud en un temporal que se borra; sin cuota por cliente (ver límites) |
| ZIP/XLSX, gzip o binario renombrado | Firma o NUL → 415; nunca se descomprime |
| CSV con comillas malformadas o saltos dentro de campos | Lector estricto: `CSV_MALFORMADO`; la línea reportada es la de inicio del registro |
| Valores gigantes o con separadores | Regex de 1 a 19 dígitos y comparación como texto con el máximo de bigint |
| Eco de celdas enormes en errores | Los valores repetidos en mensajes se cortan a 60 caracteres |
| Escritura parcial o colisión concurrente | Validación total y una transacción; UNIQUE → 409 y rollback |
| Rol falsificado | Rol leído de PostgreSQL; 401/403 sin escrituras |
| Inyección de fórmulas al reabrir en Excel | No aplica: el sistema no exporta el CSV |

## Evidencia

- `docker compose --profile pruebas run --rm --build pruebas`: **OK, 208 pruebas, 10 272 aserciones**. Incluye `tests/Postgres/ImportacionCsvTest.php`:
  - 401/403/411/413 sin escrituras;
  - lote válido con BOM, CRLF, cero y máximo de bigint, visible en la lectura y en la ficha PDF;
  - un error rechaza todo; todos los códigos de error;
  - comillas y saltos dentro de campos;
  - 100 de 150 errores; 20 001 filas;
  - 2 MiB exactos aceptado y 2 MiB + 1 → 413;
  - ZIP, gzip, NUL, tipo de parte y campo erróneos → 415;
  - colisión concurrente → 409 con rollback completo.
- Imagen real Apache + mod_php: `sh docker/probar-limite-cuerpo.sh`.
  - Multipart con archivo de 2 MiB exactos (2 097 345 bytes en total) llega a Laravel (401 sin token).
  - Responden 413 con 0 bytes subidos: 2 MiB + 16 KiB + 1 y 50 MB multipart, y JSON de 2 MiB en otra ruta.
  - Multipart chunked → 411.
  - `php.ini` aplicado y sin temporales residuales.

## Límites de esta implementación

- **La ruta autenticada completa no se probó sobre Apache real**, porque exigiría Firebase real o meter el verificador simulado en la imagen de producción. La importación autenticada se prueba en PHPUnit con PostgreSQL y tokens simulados; sobre Apache se prueban los límites y el rechazo previo a PHP.
- El multipart se procesa antes de la autenticación (comportamiento de mod_php). El costo está acotado por solicitud, pero no hay limitación de frecuencia ni cuota por cliente.
- Se rechaza todo chunked. HTTP/2 no está habilitado en la imagen; si se habilita, hay que revisar estas reglas.
- Los valores de 2 MiB, 20 000 filas y 100 errores son provisionales.
