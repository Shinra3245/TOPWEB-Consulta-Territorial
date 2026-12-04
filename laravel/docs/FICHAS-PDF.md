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
- **Sin pérdida silenciosa**:
  - Cada celda se fragmenta en filas consecutivas marcadas «(cont.)» (como reportlab en la versión previa). El ajuste de línea usa el **ancho medido de cada glifo** con las métricas de DejaVu Sans de dompdf y un máximo de 40 líneas por fragmento (~480 pt frente a ~700 pt útiles), de modo que ninguna fila supera una página. Las palabras sin espacios las parte dompdf (`word-wrap: break-word`) sin insertar caracteres.
  - Todo carácter que DejaVu Sans (normal y negrita) no dibuja —CJK, emoji, símbolos matemáticos…— y todo control, marca bidireccional o guion suave se muestra como `[U+XXXX]`. Los datos no se modifican.
- Seguridad: todo texto se escapa (el HTML de un dato se imprime como texto); controles y marcas bidireccionales se muestran como `[U+XXXX]`; dompdf sin recursos remotos, sin PHP ni JavaScript embebidos y con `chroot` al paquete. El nombre de archivo solo contiene CVEGEO validado y periodo entero.

## Evidencia (3 de diciembre de 2026)

`docker compose --profile pruebas run --rm --build pruebas`: **OK, 170 pruebas, 9583 aserciones** (la etapa de pruebas incluye `poppler-utils`). Local: 121 OK, 49 omitidas (PostgreSQL).

- Texto extraído (smalot/pdfparser) de la ficha de Celaya 2020: `378 143 (DISPONIBLE)`, coordenadas `20.5215239, -100.8135731`, unidades, `INEGI_CENSO_2020` con fecha `2026-11-23`; la fuente de coordenadas no se cita porque no respalda observaciones.
- Comparativa Celaya/Gasca sin ganador, porcentajes ni «mayor/menor que».
- Cero, fila borrada y `NO_APLICA` con nota visibles en ambas fichas.
- 401/403/token vencido; 200 para `consulta` y `administrador`; sin cookies.
- 9 entradas inválidas responden JSON (422/404/400) sin `Content-Disposition`.
- Texto hostil (`<img src=http…>`, `U+0007`, `U+202E`) escapado; 40 indicadores largos paginan con encabezado repetido.
- **Límites reales** (máximos de la administración previa: descripción, universo y nota de 10 000; enlace de 2 000; título de 255; nombre e institución de 200; edición de 100; `valor` bigint máximo), escritos en PostgreSQL y pedidos por la API: 200 en ambas fichas y conteo **exacto** de cada carácter marcador en el texto extraído (sin pérdida). Con el generador: palabras numeradas únicas de 10 000 caracteres en descripción, universo y nota, todas presentes; token de 10 000 sin espacios completo; notas largas en A y B de la comparativa.
- **Sin desbordes**: con glifos anchos (`W`, `@`, `Ж`, `Щ`, `Q`), `pdftotext -bbox` confirma que ningún texto queda bajo el margen inferior (y ≤ 792 pt) en las 27 páginas.
- Fragmentación: la concatenación de fragmentos reproduce exactamente el texto (sin contar espacios de ajuste) para varios anchos.
- Caracteres sin glifo: `中文` → `[U+4E2D][U+6587]`, `😀` → `[U+1F600]`, `𝔸` → `[U+1D538]`, guion suave → `[U+00AD]`; `e` + acento combinado se normaliza a `é`.
- **Revisión visual** de páginas relevantes (primera, continuación, fuentes con enlace de 2 000 caracteres, comparativa y su continuación): [limites-revision.png](evidencias/fichas/limites-revision.png). Filas dentro de la página, pie «Página x de y» libre, «(cont.)» visible y respaldo `[U+XXXX]` en el título.
- Memoria: la ficha extrema alcanza 62 MB de pico en la imagen de ejecución (límite 128 MB): 34 páginas la individual y 15 la comparativa. `phpunit.xml` sube el límite solo de la suite, que genera decenas de PDF en un proceso.
- Imagen de ejecución (usuario `www-data`): PDF generado y leído con `pdftotext`/`pdfinfo` (1 página, título correcto).

## Compatibilidad y límites

- Mismas rutas, parámetros, nombres de archivo, encabezados y textos que la versión FastAPI; el diseño gráfico difiere (dompdf/DejaVu frente a reportlab/Vera) y la numeración de miles usa espacio igual que antes.
- Textos extremos producen documentos largos (decenas de páginas). Cuando una fila no cabe en el espacio restante, pasa completa a la página siguiente, así que puede quedar espacio en blanco. En la ficha individual, dompdf no siempre repite el encabezado de la tabla en las páginas de continuación.
- El respaldo `[U+XXXX]` depende del mapa de caracteres de DejaVu Sans. Un glifo presente pero mal formado en la fuente no se detecta. La extracción de texto puede intercalar celdas de la misma fila, por eso las pruebas cuentan caracteres y palabras únicas en lugar de comparar cadenas completas.
- La revisión visual la hizo el agente con imágenes de las páginas, no una persona. Los PDF no se firman ni se sellan.
