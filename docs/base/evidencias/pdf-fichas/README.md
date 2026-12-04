# Fichas PDF: antes y después (rediseño legible)

PDFs generados con `GeneradorFichas` real (Dompdf, DejaVu embebida) usando `laravel/tests/fichas-muestra.php`:
valores del dataset público ITER 2020 (Celaya 110070001, Gasca 110070102), una nota marcada «ficticio», sin identidad humana.
`despues-limite-*`: indicador extremo (universo y nota de ~10 000 caracteres, token de 10 000 «Ж»).

| PDF | Antes | Después |
|---|---|---|
| individual | 27 441 B · 2 págs | 31 069 B · 2 págs |
| comparación | 28 254 B · 2 págs | 39 052 B · 2 págs |
| límite (comparación extrema) | 61 562 B · 23 págs | 65 768 B · 28 págs |

Cambios: banda de cabecera azul/teal; periodo de los datos vs. fecha de emisión en bloques separados; tarjeta por localidad
(A teal, B azul, mismo peso, sin ganador); valor destacado con estado como etiqueta; «—» y «Sin observación registrada»
atenuados (0 se muestra como número); filas alternas; universo íntegro y unidad en la sección «Definiciones» referenciada
desde cada indicador; fuentes con enlace completo. Corrige además que Dompdf ignoraba `<col>` y repartía columnas por igual.
