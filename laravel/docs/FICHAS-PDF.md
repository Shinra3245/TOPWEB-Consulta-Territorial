# Fichas PDF en Laravel

Estado: **implementadas y probadas con PDF reales y extracción de texto, en PostgreSQL 17 desechable con el dataset T02 y tokens Firebase simulados**. Sin Firebase real ni despliegue.

| Ruta (`firebase` + `rol:consulta,administrador`) | Archivo |
| --- | --- |
| `GET /api/v1/fichas/localidades/{cvegeo}/pdf?periodo=` | `ficha-{cvegeo}-{periodo}.pdf` |
| `GET /api/v1/fichas/comparacion/pdf?localidad_a=&localidad_b=&periodo=` | `ficha-comparacion-{a}-{b}-{periodo}.pdf` |

Respuesta `application/pdf`, `Content-Disposition: attachment`, `Cache-Control: no-store`. Los errores son siempre JSON `{error, message, details?}`.

## Diseño

- Los datos salen de los mismos métodos que la API de lectura (`ConsultaController::datosDetalle` / `datosComparacion`): idénticas validaciones (CVEGEO `^[0-9]{9}$`, periodo entero 1900–2100 obligatorio), errores (401/403/404 `NOT_FOUND`/`PERIODO_NOT_FOUND`, 400 `INVALID_COMPARISON`, 422) y contenido; el PDF no consulta nada distinto ni calcula derivados.
- `App\Fichas\GeneradorFichas` (dompdf 3.1, fuente DejaVu Sans incluida) replica `backend/app/services/fichas.py`: título, periodo frente a fecha de emisión, CVEGEO/municipio/coordenadas («sin dato» si faltan), aviso de lectura, tabla de indicadores (unidad, universo, `valor (estado)`, fuente, nota), «Sin observación registrada» para filas ausentes, `0 (DISPONIBLE)` para cero, `— (ESTADO)` para no disponibles, tabla de fuentes citadas y «Página x de y». Comparativa: A y B lado a lado, sin ordenar ni elegir.
- Seguridad: todo texto se escapa (el HTML de un dato se imprime como texto); controles y marcas bidireccionales se muestran como `[U+XXXX]`; dompdf sin recursos remotos, sin PHP ni JavaScript embebidos y con `chroot` al paquete. El nombre de archivo solo contiene CVEGEO validado y periodo entero.

## Evidencia (3 de diciembre de 2026)

`docker compose --profile pruebas run --rm --build pruebas`: **OK, 164 pruebas, 825 aserciones**. Local: 116 OK, 48 omitidas (PostgreSQL).

- Texto extraído (smalot/pdfparser) de la ficha de Celaya 2020: `378 143 (DISPONIBLE)`, coordenadas `20.5215239, -100.8135731`, unidades, `INEGI_CENSO_2020` con fecha `2026-11-23`; la fuente de coordenadas no se cita porque no respalda observaciones.
- Comparativa Celaya/Gasca sin ganador, porcentajes ni «mayor/menor que».
- Cero, fila borrada y `NO_APLICA` con nota visibles en ambas fichas.
- 401/403/token vencido; 200 para `consulta` y `administrador`; sin cookies.
- 9 entradas inválidas responden JSON (422/404/400) sin `Content-Disposition`.
- Texto hostil (`<img src=http…>`, `U+0007`, `U+202E`) escapado; 40 indicadores largos paginan con encabezado repetido.
- Imagen de ejecución (usuario `www-data`): PDF generado y leído con `pdftotext`/`pdfinfo` (1 página, título correcto).

## Compatibilidad y límites

- Mismas rutas, parámetros, nombres de archivo, encabezados y textos que la versión FastAPI; el diseño gráfico difiere (dompdf/DejaVu frente a reportlab/Vera) y la numeración de miles usa espacio igual que antes.
- dompdf no fragmenta una sola celda más alta que una página (reportlab sí, con «(cont.)»): con los datos actuales no ocurre; un texto extremo podría recortarse. Caracteres sin glifo en DejaVu Sans no se marcan como `[U+XXXX]` (solo controles y bidireccionales).
- Sin revisión visual humana de páginas ni firma/sellado del PDF.
