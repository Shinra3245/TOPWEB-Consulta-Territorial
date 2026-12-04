# Fichas PDF: antes y después (rediseño legible, PR #70)

Hay **dos conjuntos de evidencia**. No hay que confundirlos:

## 1. `t02-real-*`: dataset T02 real (sin cambios de datos)
Se generaron con la API real (`/api/v1/fichas/...`) sobre PostgreSQL desechable, cargando el dataset T02
versionado (`docs/semana-1`) en la etapa Docker `pruebas`, con la fecha de emisión fijada en 2026-12-03.
`antes` usa el generador de `main` (e190415); `despues` usa el de este PR.
Al comparar el texto extraído (`pdftotext`), los valores y estados de A/B (378 143, 102 775, 107 992 / 2 254, 493, 488 DISPONIBLE)
son iguales en los dos, igual que el periodo, la fecha de emisión y el enlace completo de la fuente; solo cambian las etiquetas y la maquetación.

| PDF T02 | Antes | Después |
|---|---|---|
| individual 110070001 | 27 458 B · 2 págs | 31 119 B · 2 págs |
| comparación 110070001/110070102 | 28 197 B · 2 págs | 32 304 B · 2 págs |

## 2. `*-fixture-demostrativo-*`: FIXTURE DEMOSTRATIVO, no son datos reales
Se generan con `laravel/tests/fichas-muestra.php`. Sus valores están **alterados a propósito** (0, RESERVADO,
sin observación, nota «ficticio») para mostrar todos los estados, y el nombre de la localidad lleva la etiqueta visible
«[FIXTURE DEMOSTRATIVO…]» dentro del propio PDF. **No representan el dataset T02.** `limite-*` usa textos de ~10 000 caracteres.

| Fixture | Antes | Después |
|---|---|---|
| individual | 29 435 B · 2 págs | 31 754 B · 2 págs |
| comparación | 30 383 B · 2 págs | 39 575 B · 2 págs |
| límite 10 000 caracteres | 58 896 B · 24 págs | 71 150 B · 26 págs |

## Diseño
Banda azul/teal; el periodo de los datos y la fecha de emisión van separados; tarjeta A teal y tarjeta B azul con el mismo peso (sin ganador);
valor destacado con el estado como etiqueta; «—» y «Sin observación registrada» atenuados, mientras que 0 aparece como número; filas alternas;
la unidad aparece junto al indicador y el universo íntegro va en «Definiciones», referenciado desde cada fila. Además, se corrige que Dompdf ignorara `<col>`.

## Limitación residual
En las filas extremas multipágina, el primer fragmento se acorta a 18 líneas para que empiece en la página 1 (antes la página 1 quedaba
solo con el encabezado). Si la página 1 tiene muy poco espacio libre, por ejemplo con nombres de 200 caracteres en las tarjetas, la fila
todavía puede pasar entera a la página 2.
