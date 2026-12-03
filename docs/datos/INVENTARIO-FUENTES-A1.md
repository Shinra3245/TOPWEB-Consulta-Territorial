# Inventario de fuentes y contrato de entrega de datos (A1)

**Estado:** propuesta para revisión de Omar; no autoriza importar ni publicar datos nuevos.

**Base TOPWEB revisada:** `origin/main` en `34b736b1d3fb40d554c651259ddd49c60a9ede01` (3 de diciembre de 2026).

**ATLAS revisado en solo lectura:** `9047da8dc27a5753235cb2e717cd45a8fc2182a2` (`main`, 3 de diciembre de 2026).

Este inventario separa las fuentes de la primera versión académica, los materiales adicionales encontrados en ATLAS y una candidata experimental de ML. La presencia de un archivo, una URL o una etiqueta en una rama no equivale a que la fuente, licencia o contenido estén aceptados.

## 1. Fuente para la primera versión académica

| Fuente / uso | Publicador y localizador | Periodo, cobertura y formato | Campos que se necesitan | Versión, fecha y hash registrados | Licencia / condiciones | Estado |
|---|---|---|---|---|---|---|
| Principales resultados por localidad (ITER), Censo de Población y Vivienda 2020. Insumo de las 60 observaciones y la lista de localidades del alcance. | INEGI. [Ficha de descarga masiva](https://www.inegi.org.mx/app/descarga/ficha.html?ag=0&f=csv&tit=326108); archivo estatal registrado: [`iter_11_cpv2020_csv.zip`](https://www.inegi.org.mx/contenidos/programas/ccpv/2020/datosabiertos/iter/iter_11_cpv2020_csv.zip). La descripción metodológica se conserva en el [documento de diseño del ITER](https://www.inegi.org.mx/contenidos/programas/ccpv/2020/doc/fd_iter_cpv2020.pdf). | Censo 2020; Guanajuato; localidades. ZIP con CSV, diccionario y metadatos. Miembro revisado: `iter_11_cpv2020/conjunto_de_datos/conjunto_de_datos_iter_11CSV20.csv`. | Claves ENT/MUN/LOC y CVEGEO construida con ancho fijo; nombre de localidad; `POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`; LATITUD/LONGITUD en el formato declarado por la fuente. El diccionario define el universo y la descripción; `unidad` persona/vivienda es una clasificación de TOPWEB, no una columna del diccionario. | El registro del proyecto indica edición “Datos oportunos”, diccionario cuarta edición, metadatos modificados el 2022-05-19 y periodo 2020-03-15. Descarga/contraste anotados el 2026-11-23 y SHA-256 `d8e060db9a11d7cdf78a761bfd7732c8b7643d592b0a885919baef7a7de2179c`, reverificado el 2026-12-02. ZIP fuera del repositorio. | El ZIP y sus metadatos registrados no bastan para acreditar las condiciones de redistribución. Revisar el aviso/licencia aplicable en la ficha o dentro del paquete antes de versionar el archivo original. Conservar atribución INEGI y el enlace de origen. | Fuente oficial identificada y cotejo de T02 documentado. El inventario no vuelve a validar el archivo ni sustituye la aceptación de T02. |
| Marco Geoestadístico / Catálogo Único de Claves. Referencia para estructura y consulta de claves; no es una segunda fuente de coordenadas para el CSV actual. | INEGI. [Marco Geoestadístico Censo 2020](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=889463807469); [Catálogo Único de Claves](https://www.inegi.org.mx/app/ageeml/); [guía oficial de servicios vectoriales](https://www.inegi.org.mx/servicios/descargas/Consulta_info_vectorial.pdf). | Edición del Marco Geoestadístico 2020 o corte del catálogo seleccionado al consultar; cobertura nacional y consulta por entidad/municipio/localidad. El marco incluye cartografía y tablas; el catálogo ofrece descarga/consulta tabular. | Claves geoestadísticas de entidad, municipio y localidad; nombre oficial; geometría solo si un trabajo futuro necesita límites y su fuente, edición y sistema de coordenadas quedan identificados. | La página bibliográfica identifica la edición 2020. La actualización del Catálogo Único es continua; cada extracción futura debe registrar su fecha de corte. No se descargó ni incorporó un archivo durante A1. | Verificar aviso y condiciones de la edición concreta antes de redistribuir archivos. El uso de sus claves como referencia no autoriza copiar geometrías sin revisar los términos. | Referencia útil; no necesaria para reproducir las coordenadas T02, que se extrajeron del ITER y se contrastaron por separado. No tratar límites geoestadísticos como límites político-administrativos con validez legal. |

### Correspondencia con el contrato vigente

El CSV de observaciones acordado conserva exactamente estas ocho columnas:

```text
clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente
```

La salida derivada debe preservar CVEGEO como texto de nueve dígitos, incluso ante ceros iniciales. `0` es un valor válido; un faltante no se convierte en cero. Las coordenadas van en el archivo separado vigente y son un par completo o ambas nulas. El diccionario y la fuente deben seguir disponibles para interpretar universo, definición y periodo. No agregar una columna `nota`, cambiar estados, unidades, límites CSV ni el contrato API como parte de A1; la ausencia de una nota para estados faltantes queda como decisión pendiente del equipo.

Las referencias de código y dataset de TOPWEB son [fuentes y calidad de Semana 1](../semana-1/04-fuentes-calidad.md), [`catalogo-20-localidades.csv`](../semana-1/catalogo-20-localidades.csv), [`coordenadas-20-localidades.csv`](../semana-1/coordenadas-20-localidades.csv), [validador ITER](../../scripts/datos/validar_iter.py) y [verificador del diccionario](../../scripts/datos/verificar_diccionario_iter.py). Estos archivos fijan el mapeo actual y no se modifican en A1.

## 2. Ampliaciones de ATLAS fuera del alcance académico

Se revisaron `data/sources.md` y `data/metadata/source_manifest.csv` en el commit ATLAS indicado arriba. El manifiesto deja URL, fecha de descarga o licencia como `UNKNOWN`/`PENDING` cuando no hay evidencia. Los grupos siguientes son **candidatos de investigación**, no datos autorizados para TOPWEB:

| IDs / archivos del manifiesto ATLAS | Procedencia declarada allí | Periodo, cobertura, formato y campos | Pendiente comprobable / decisión |
|---|---|---|---|
| `climate_celaya` — `Clima_Celaya_2024_2026.xlsx`; `climate_irapuato` — `Clima_Irapuato_2024_2026.xlsx` | “CSV aportados por usuario”; institución y URL desconocidas. | Registros mensuales declarados de 2024-01 a 2026-01; una estación por municipio; precipitación; XLSX. | Conseguir página/archivo oficial original, estación, unidad, fecha real de observación/descarga, licencia y método. Marzo de 2025 está duplicado con archivos de origen distintos; no asumir superficie municipal ni usar para el alcance de Celaya sin resolverlo. |
| `core_exact_duplicate` y `core_geospatial` — `irapuato_celaya_dataset_ml_geoespacial (1)/(2).xlsx` | INEGI declarado dentro del libro; URLs de descarga desconocidas. | 755 localidades; campos 2020/2014; tablas con coordenadas sin CRS identificado y distancias declaradas EPSG:6372. XLSX; el primero es duplicado exacto del segundo según el manifiesto. | Identificar fuentes originales, edición, CRS y método de cálculo; comprobar campos, periodos y licencias. No tratar `INEGI` escrito en la planilla como procedencia suficiente. |
| `subbasins_state` — `subcuencas_Guanajuato_RNA(1).xlsx`; `subbasins_national` — `subcuencas_hidrograficas_RNA(2).xlsx` | El libro declara INEGI/CONABIO y menciona `redsub84gw.zip`; URL y fecha de descarga desconocidas. | 23 subcuencas reportadas para Guanajuato y cobertura nacional; XLSX tabular, sin polígonos completos. | Localizar publicación y archivo originales, versión, licencia y CRS. Los puntos representativos/BBOX no permiten asignar una subcuenca con precisión a localidad o predio. |
| `landuse_series_iv` — `uso_suelo_vegetacion_serie_IV_F14_7_F14_8.xlsx`; `landuse_series_i` — `uso_suelo_vegetacion_serie_I_historico_F14_7_F14_8.xlsx` | INEGI declarado en README interno; URL original desconocida. | Series I histórica y IV; cartas F14-7/F14-8; XLSX tabular con categorías de vegetación/cobertura/agricultura. Año exacto, fecha de descarga y CRS no identificados. | Ubicar los productos y metadatos oficiales exactos (serie, edición, fechas, proyección, geometrías), aviso/licencia y método de transformación. No asignar categorías a localidades desde puntos sueltos. |
| `riesgos_naturales_localidades`, `vulnerabilidad_resiliencia_localidades`, `riesgos_ambientales_localidades`, `exposicion_riesgos_localidades` — archivos XLSX numerados 01–04 | Compilaciones municipales entregadas por el equipo; fuente original desconocida. | 755 filas y valores descritos como constantes por municipio. Fechas de los campos no verificadas. | Obtener publicación/entidad, método, unidad espacial, periodo, diccionario, licencia y fuente de cada variable. No llamarlas observaciones locales, mediciones prediales ni condición actual. |
| `statewide_census` — `guanajuato_dataset_ml_limpio.xlsx` | INEGI declarado; se citan fuentes censales dentro del libro; localizadores originales incompletos. | Guanajuato; campos 2014/2015/2020; XLSX. El manifiesto advierte tres campos EIC2015 siempre cero y geometría/CRS faltantes. | Identificar cada publicación, tabla, campo, cobertura, versión y términos; verificar ceros antes de atribuirlos al INEGI. No sustituye ITER ni se combina hasta acordar correspondencia. |
| `terrain_candidate` — `02_terreno_DEM_Irapuato_Celaya.xlsx` | Tabla derivada entregada por el equipo; fuente original desconocida. | 755 puntos; altitud/pendiente; no incluye el ráster DEM original. | Identificar DEM, resolución, datum vertical, fecha, CRS, algoritmo de pendiente, código de procesamiento, licencia y hashes de insumo/salida. El manifiesto la excluye del análisis V1. |
| `rail_national` — `datos_ferroviarios_para_RNA(2).xlsx` | Institución y URL desconocidas. | Cobertura nacional declarada; XLSX; CRS EPSG:6372 original y EPSG:4326 derivado según el manifiesto. Fecha `2025-07-18` sin aclarar si es edición u observación. | Identificar proveedor, servicio/archivo oficial, edición, condición de uso y proceso de transformación. Sin líneas completas y límites compatibles no filtrar por localidad. |

La documentación primaria localizable de INEGI, CONABIO u otra institución debe adjuntarse al PR que proponga cualquiera de estas fuentes; el manifiesto ATLAS solo identifica afirmaciones a comprobar. Por ahora ninguna de estas ampliaciones se clasifica como necesaria para cumplir el alcance académico de las 20 localidades de Celaya y los tres indicadores ITER 2020.

## 3. Candidata de datos para la investigación de ML

La candidata de ATLAS se llama `RIESGO_INUNDACION_2014` y se refiere a daño histórico, no a riesgo actual. La revisión de solo lectura identificó una contradicción que el responsable de M1 debe resolver antes de usar una etiqueta:

- `ml/status.py` describe `HISTORICAL_EXPERIMENT`, 610 observaciones etiquetadas de 755 (574 sin daño y 36 con daño; 145 sin dato) y marca la procedencia de la etiqueta como parcial y la utilidad como no demostrada.
- `docs/analytics/ML_VALIDATION_GATE.md` dice que el dataset maestro no contiene una variable objetivo creada y muestra la lista de verificaciones como no cumplidas.
- `ml/training/historical_flood.py` nombra la variable objetivo y ocho campos candidatos; sus nombres/código no identifican por sí solos la fuente, el significado validado o la licencia de esos valores.
- El manifiesto de fuentes atribuye procedencia pendiente a las planillas base. La documentación consultada no permite reconstruir con certeza el origen, método, fecha de descarga ni permisos de la etiqueta.

Así, la variable se registra como **candidata histórica no aceptada**. Para cotejar el contrato que Jesús necesita, la fuente futura debe permitir comprobar: unidad de observación y CVEGEO/clave espacial; año y cobertura; definición de la etiqueta y cómo se obtuvo; diccionario, unidad y faltantes de cada predictor; URL/entidad original; fecha, edición, licencia, hash y transformación. La etiqueta debe tener una procedencia independiente de los predictores. Las 20 localidades y tres conteos ITER de Celaya no bastan, por sí solos, para entrenar o validar un modelo.

La propuesta académica excluye ML. Ninguna predicción o score forma parte de la primera versión ni debe presentarse como riesgo actual, dictamen o garantía de seguridad. La auditoría del código y la decisión de continuar corresponden a M1/M2 de Jesús, no se cierran con este inventario.

## 4. Contrato propuesto para un lote revisable

Este es un **manifiesto de entrega separado de la infraestructura**. Es una propuesta para que Omar revise antes de A2; no cambia OpenAPI, el esquema de PostgreSQL ni el CSV de ocho columnas.

| Campo | Requisito |
|---|---|
| `source_id` | Identificador estable que coincide con el inventario. |
| `publisher` / `official_url` | Entidad responsable y URL de la página o endpoint institucional del que se obtuvo exactamente el insumo. Si no se conoce, registrar pendiente y bloquear publicación. |
| `retrieved_at` | Fecha/hora real de obtención, ISO 8601 con zona horaria; no copiar la fecha del dataset. |
| `source_file` / `media_type` | Nombre, formato y archivo miembro cuando sea un contenedor como ZIP. |
| `source_period` / `edition` | Periodo observado y edición/versión publicados, separados de la fecha de descarga. |
| `geographic_coverage` / `analysis_unit` | Cobertura y unidad espacial realmente medidas; especificar claves y CRS si aplican. |
| `license_or_terms` | URL y texto de la licencia/condiciones del producto exacto; usar `UNKNOWN` y no redistribuir si no se comprobó. |
| `source_sha256` | SHA-256 del archivo original descargado. |
| `methodology` / `dictionary` | Método de transformación versionado y referencia a definiciones/universos/códigos faltantes. |
| `outputs[]` | Nombre, esquema y SHA-256 de cada salida derivada; incluir el commit/script que la produjo. |

Cada registro de localidad conserva `clave_localidad` como cadena de nueve dígitos, nombre publicado, claves geográficas y referencia a la fuente de ese nombre/clave. Las coordenadas son dos números válidos o ambos nulos, con método, CRS y `source_id`. Cada observación contiene la clave de localidad, indicador, periodo, unidad del contrato vigente, valor o null, estado y código de fuente; su definición y universo se resuelven contra el diccionario del producto.

### Aceptación antes de A2

1. Omar revisa este inventario, la definición de `source_id` y el manifiesto propuesto antes de codificar el descargador.
2. A2 implementa la descarga para una URL fija revisada desde la documentación oficial; no acepta una URL arbitraria ingresada por una persona usuaria.
3. El original se guarda en una ruta elegida por quien ejecuta, sin sobreescribir; el proceso registra fecha real, URL y hashes, limita y valida la extracción del ZIP y aborta ante estructura/hashes inesperados.
4. Las salidas se preparan en una carpeta temporal; la importación a PostgreSQL/Supabase, la publicación o la sustitución de datos existentes quedan fuera del comando y requieren revisión posterior.
5. Una inconsistencia invalida el lote completo. Los fixtures de pruebas son pequeños, ficticios y aislados de este inventario oficial.

## 5. Registro de revisión

- **Comprobado para A1:** base TOPWEB y revisión ATLAS exactas; localizador oficial del ITER; miembro CSV, variables, periodo y hash documentados por el proyecto; inventario fuente ATLAS con procedencias ausentes; contradicción entre los dos documentos de estado ML.
- **Pendiente:** confirmación de Omar al contrato/manifiesto; texto de licencia/condiciones aplicable al archivo ITER exacto; recuperación de procedencia de cada fuente ATLAS que se proponga reutilizar; aclaración de la etiqueta ML por Jesús.
- **No ejecutado:** descarga real del ZIP, validadores sobre un nuevo ZIP, importación, escritura en base o servicio de nube. A1 no incluye estas acciones.
