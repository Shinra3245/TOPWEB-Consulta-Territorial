# Fuentes y calidad de datos

**Responsable:** Jesus Alejandro Elguera Tovar.  
**Fecha de revisión:** 29 de octubre de 2026.  
**Actualización de validación:** 30 de octubre de 2026 (Atención a observaciones de revisión técnica y contraste directo contra ITER Guanajuato 2020).  
**Estado:** Especificación técnica de fuentes, diccionario censal y dataset oficial de 20 localidades validado al 100% contra los microdatos oficiales de INEGI.

> **Declaración de alcance y honestidad académica:** Este documento y el dataset anexo corresponden a la fase de definición, análisis y diseño de la Semana 1. El repositorio no incluye aún datos cargados en PostgreSQL, migraciones ni importador ejecutable; la carga de datos y persistencia real se implementarán en las Semanas 2 y 3 conforme al cronograma aprobado. Asimismo, la validación territorial con un profesionista del rubro continúa como un pendiente abierto del equipo.

---

## 1. Inventario de Fuentes Oficiales

| Fuente | Uso en el Sistema | Referencia | Periodo | Estado de Verificación |
| --- | --- | --- | --- | --- |
| **INEGI. Censo de Población y Vivienda 2020** | Marco metodológico general, conceptos censales y periodos oficiales. | [Portal del Programa Censo 2020](https://www.inegi.org.mx/programas/ccpv/2020/) | 2 al 27 de marzo de 2020 | Consultado y verificado. |
| **INEGI. Principales resultados por localidad (ITER 2020) Guanajuato** | Datos estadísticos de población y viviendas habitadas a nivel localidad. Archivo: `iter_11_cpv2020_csv.zip` -> `conjunto_de_datos_iter_11CSV20.csv`. | [Descarga ITER Guanajuato (CSV/Metadatos)](https://www.inegi.org.mx/contenidos/programas/ccpv/2020/datosabiertos/iter/iter_11_cpv2020_csv.zip) | 2020 | Extraído y validado directamente de microdatos oficiales (30/10/2026). |
| **INEGI. Marco Geoestadístico Nacional (Guanajuato)** | Claves oficiales únicas de 9 dígitos (`11007XXXX`) y coordenadas geográficas de referencia. | [Catálogo Único de Claves de Áreas Geoestadísticas](https://www.inegi.org.mx/) | 2020 | Claves y coordenadas de Celaya verificadas. |

> **Nota de trazabilidad:** Los datos corresponden estrictamente al ejercicio censal 2020 del INEGI. No deben presentarse como mediciones en tiempo real.

---

## 2. Definición Metodológica de Indicadores Iniciales

El INEGI utiliza códigos mnemotécnicos en sus bases de datos del ITER. Conforme al archivo oficial `diccionario_datos_iter_11CSV20.csv` (Cuarta edición), se detallan sus definiciones normativas:

| Clave INEGI | Nombre del Indicador | Unidad | Definición Oficial (Diccionario INEGI ITER 2020) |
| --- | --- | --- | --- |
| **`POBTOT`** | Población total | Persona | Total de personas que residen habitualmente en el país, la entidad federativa, el municipio o la demarcación territorial y la localidad. Incluye la estimación del número de personas en viviendas particulares sin información de ocupantes. Incluye a la población que no especificó su edad. |
| **`VIVPAR_HAB`** | Viviendas particulares habitadas | Vivienda | Viviendas particulares habitadas de cualquier clase: casa única en el terreno; casa que comparte terreno con otra(s); casa dúplex; departamento en edificio; vivienda en vecindad o cuartería; vivienda en cuarto de azotea de un edificio; local no construido para habitación, vivienda móvil; refugio y no especificado de vivienda particular. **Excluye a las viviendas particulares sin información de ocupantes.** |
| **`VPH_C_ELEC`** | Viviendas particulares habitadas que disponen de energía eléctrica | Vivienda | Viviendas particulares habitadas que tienen energía eléctrica. Comprende las viviendas particulares para las que se captaron las características de la vivienda [...]. **Incluye a las viviendas particulares sin información de ocupantes.** |

### 2.1. Advertencia Metodológica sobre Universos Censales y Cálculos Derivados

Existe una diferencia técnica crucial entre los universos censales de `VIVPAR_HAB` y `VPH_C_ELEC`:
* **`VIVPAR_HAB` excluye** a las viviendas particulares donde no se obtuvo información de sus ocupantes directos.
* **`VPH_C_ELEC` incluye** a las viviendas particulares sin información de ocupantes (cuando la disponibilidad del servicio eléctrico pudo ser verificada externamente por el encuestador censal).

**Consecuencia metodológica en los datos:**  
Debido a esta diferencia de universos censales, la cifra de viviendas con electricidad (`VPH_C_ELEC`) puede legítimamente superar a `VIVPAR_HAB`. Esto se corrobora en los propios datos oficiales del INEGI para Celaya:
* En **Celaya (Cabecera)**: `VPH_C_ELEC` es **107,992**, mientras que `VIVPAR_HAB` es **102,775**.
* En **San Juan de la Vega**: `VPH_C_ELEC` es **1,989**, mientras que `VIVPAR_HAB` es **1,975**.
* En **San Miguel Octopan**: `VPH_C_ELEC` es **3,188**, mientras que `VIVPAR_HAB` es **3,171**.

> **Regla de integridad:** **No se deben realizar divisiones directas** ($\frac{\text{VPH\_C\_ELEC}}{\text{VIVPAR\_HAB}}$) para calcular supuestos porcentajes de cobertura (lo que arrojaría valores anómalos superiores al 100%), **ni restas aritméticas directas** para calcular déficits habitacionales sin normalizar metodológicamente los universos. Cada indicador se debe presentar y comparar en el sistema como una observación censal independiente con su definición y universo oficial visible.

> **Restricción de alcance:** Estos tres indicadores describen antecedentes demográficos y de servicios básicos. **No permiten** emitir dictámenes estructurales de construcción, calcular riesgos territoriales ni declarar automáticamente a una localidad como ganadora sobre otra.

---

## 3. Criterios de Selección de las 20 Localidades de Celaya

El municipio de Celaya (clave geoestadística municipal **`11007`**) cuenta con más de 300 localidades registradas en el censo. Para la versión aprobada de la materia se fijó una muestra de **20 localidades** bajo los siguientes criterios técnicos:

1. **Representatividad Territorial:** Se incluyó la cabecera municipal metropolitana (Celaya) y los núcleos poblacionales más importantes distribuidos en los cuatro cuadrantes del municipio (Norte, Sur, Oriente y Poniente).
2. **Equilibrio Urbano-Rural:** Contraste intencional entre la zona urbana consolidada y comunidades rurales/ejidales, permitiendo evaluar la funcionalidad de las comparaciones A/B con diferentes dimensiones poblacionales y habitacionales.
3. **Integridad Geoestadística:** Localidades con clave geoestadística oficial única de 9 dígitos confirmada ante INEGI y disponibilidad de coordenadas de referencia para el mapa de puntos.
4. **Validación Exhaustiva:** En las 20 localidades seleccionadas, el INEGI publica valores censales completos (ninguna observación oficial se encuentra bajo reserva estadística en esta muestra).

---

## 4. Catálogo Oficial Seleccionado (20 Localidades de Celaya)

Datos demográficos y habitacionales extraídos directamente de la base `conjunto_de_datos_iter_11CSV20.csv` (INEGI, Censo 2020):

| # | Clave Oficial | Nombre de la Localidad | Tipo / Ámbito | POBTOT | VIVPAR_HAB | VPH_C_ELEC | Fuente | Periodo |
| --- | --- | --- | --- | ---: | ---: | ---: | --- | --- |
| 1 | `110070001` | Celaya | Cabecera / Urbano | 378,143 | 102,775 | 107,992 | INEGI ITER | 2020 |
| 2 | `110070143` | Rincón de Tamayo | Semiurbano / Rural | 11,026 | 2,918 | 2,914 | INEGI ITER | 2020 |
| 3 | `110070161` | San Juan de la Vega | Semiurbano / Rural | 10,559 | 1,975 | 1,989 | INEGI ITER | 2020 |
| 4 | `110070165` | San Miguel Octopan | Semiurbano / Rural | 14,969 | 3,171 | 3,188 | INEGI ITER | 2020 |
| 5 | `110070146` | Roque | Rural | 4,252 | 1,007 | 1,003 | INEGI ITER | 2020 |
| 6 | `110070185` | Tenería del Santuario | Rural | 5,195 | 1,228 | 1,218 | INEGI ITER | 2020 |
| 7 | `110070109` | Juan Martín | Rural | 3,086 | 815 | 818 | INEGI ITER | 2020 |
| 8 | `110070116` | La Luz | Rural | 1,667 | 441 | 442 | INEGI ITER | 2020 |
| 9 | `110070174` | Santa María del Refugio | Rural | 3,330 | 854 | 869 | INEGI ITER | 2020 |
| 10 | `110070127` | Ojo Seco | Rural | 1,607 | 410 | 405 | INEGI ITER | 2020 |
| 11 | `110070166` | San Nicolás de Esquiros | Rural | 1,120 | 250 | 248 | INEGI ITER | 2020 |
| 12 | `110070135` | Presa Blanca | Rural | 2,167 | 519 | 518 | INEGI ITER | 2020 |
| 13 | `110070153` | San Elías | Rural | 2,564 | 643 | 637 | INEGI ITER | 2020 |
| 14 | `110070132` | Plancarte | Rural | 2,413 | 589 | 598 | INEGI ITER | 2020 |
| 15 | `110070110` | La Laja | Rural | 2,342 | 539 | 547 | INEGI ITER | 2020 |
| 16 | `110070118` | Los Mancera | Rural | 1,317 | 343 | 343 | INEGI ITER | 2020 |
| 17 | `110070102` | Gasca | Rural | 2,254 | 493 | 488 | INEGI ITER | 2020 |
| 18 | `110070193` | Yustis (San José de Yustis) | Rural | 1,804 | 428 | 429 | INEGI ITER | 2020 |
| 19 | `110070156` | San Isidro de la Concepción | Rural | 2,276 | 503 | 496 | INEGI ITER | 2020 |
| 20 | `110070159` | San José de Guanajuato | Rural | 2,812 | 667 | 679 | INEGI ITER | 2020 |

### 4.1. Coordenadas Geográficas Oficiales (Para Catálogo LOCALIDAD)

Conforme a la regla del modelo de datos de Omar (`02-modelo-datos.md`), las coordenadas no se incluyen en el CSV de observaciones (`catalogo-20-localidades.csv`), sino que forman parte del catálogo base de la entidad `LOCALIDAD`. A continuación se presenta la conversión a grados decimales (`decimal(10,7)`) a partir de la cartografía y metadatos del INEGI (sistema WGS84):

| Clave Oficial | Nombre de la Localidad | Latitud (DMS) | Longitud (DMS) | Latitud (`decimal(10,7)`) | Longitud (`decimal(10,7)`) |
| --- | --- | --- | --- | ---: | ---: |
| `110070001` | Celaya | 20°31'17.486" N | 100°48'48.863" W | 20.5215239 | -100.8135731 |
| `110070143` | Rincón de Tamayo | 20°25'23.412" N | 100°45'17.822" W | 20.4231700 | -100.7549506 |
| `110070161` | San Juan de la Vega | 20°37'26.861" N | 100°45'39.637" W | 20.6241281 | -100.7610103 |
| `110070165` | San Miguel Octopan | 20°34'24.733" N | 100°44'56.494" W | 20.5735369 | -100.7490261 |
| `110070146` | Roque | 20°34'54.298" N | 100°50'17.665" W | 20.5817494 | -100.8382403 |
| `110070185` | Tenería del Santuario | 20°35'54.343" N | 100°47'47.150" W | 20.5984286 | -100.7964306 |
| `110070109` | Juan Martín | 20°28'07.559" N | 100°44'56.008" W | 20.4687664 | -100.7488911 |
| `110070116` | La Luz | 20°27'44.786" N | 100°47'24.381" W | 20.4624406 | -100.7901058 |
| `110070174` | Santa María del Refugio | 20°26'29.899" N | 100°47'58.912" W | 20.4416386 | -100.7996978 |
| `110070127` | Ojo Seco | 20°23'06.009" N | 100°47'43.960" W | 20.3850025 | -100.7955444 |
| `110070166` | San Nicolás de Esquiros | 20°40'40.750" N | 100°47'29.368" W | 20.6779861 | -100.7914911 |
| `110070135` | Presa Blanca | 20°38'32.949" N | 100°47'32.390" W | 20.6424858 | -100.7923306 |
| `110070153` | San Elías | 20°38'00.316" N | 100°50'30.471" W | 20.6334211 | -100.8417975 |
| `110070132` | Plancarte | 20°35'10.306" N | 100°47'48.113" W | 20.5861961 | -100.7966981 |
| `110070110` | La Laja | 20°31'46.522" N | 100°45'45.192" W | 20.5295894 | -100.7625533 |
| `110070118` | Los Mancera | 20°28'12.150" N | 100°48'08.419" W | 20.4700417 | -100.8023386 |
| `110070102` | Gasca | 20°36'15.901" N | 100°51'21.600" W | 20.6044169 | -100.8560000 |
| `110070193` | Yustis (San José de Yustis) | 20°34'52.716" N | 100°51'55.606" W | 20.5813100 | -100.8654461 |
| `110070156` | San Isidro de la Concepción | 20°37'42.452" N | 100°47'06.444" W | 20.6284589 | -100.7851233 |
| `110070159` | San José de Guanajuato | 20°33'24.942" N | 100°53'34.876" W | 20.5569283 | -100.8930211 |

---

## 5. Criterios de Calidad, Integridad y Tratamiento de Faltantes

Para garantizar consistencia con el modelo de datos de Omar (`02-modelo-datos.md`) y la interfaz de Andrés (`03-diseno-interfaz.md`), se establecen las siguientes reglas estrictas:

1. **Diferenciación entre Cero y Falta de Información:**
   * El valor numérico `0` es una observación legítima (ej. una localidad con 0 viviendas sin luz).
   * Cuando no se disponga de la medición o esté protegida, el valor numérico en la base de datos debe ser `NULL` y documentarse mediante su respectivo `estado`. **Jamás se sustituirá un dato faltante o nulo por el número cero.**

2. **Convenciones de Estado del Dato (`estado`):**
   * `DISPONIBLE`: Medición censal oficial registrada numéricamente (aplica a las 60 observaciones del catálogo oficial).
   * `SIN_DATO`: Localidad censada donde no se cuenta con información registrada para dicho indicador.
   * `RESERVADO`: Confidencialidad estadística. En localidades con muy pocas unidades habitadas, INEGI sustituye valores por un asterisco (`*`) para no revelar datos personales (art. 38 Ley del SNIEG). En el sistema se registrará como valor `NULL` y estado `RESERVADO`.
   * `NO_APLICA`: El indicador no es aplicable a la naturaleza de la entidad.

3. **Integridad de Claves Oficiales:**
   * La clave geoestadística de localidad debe almacenarse siempre como tipo de dato alfanumérico (`VARCHAR(9)`), preservando estrictamente los ceros a la izquierda (ej. `110070001`).

4. **Regla de Unicidad:**
   * Una tupla válida de observación se compone de `(localidad_id, indicador_id, periodo)`. No deben existir duplicados para un mismo periodo e indicador dentro de la misma localidad.

---

## 6. Contrato CSV para Carga de Datos

Estructura fija acordada con la arquitectura de backend para la importación administrativa (RF-07):

```csv
clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente
110070001,Celaya,POBTOT,2020,persona,378143,DISPONIBLE,INEGI_CENSO_2020
110070001,Celaya,VIVPAR_HAB,2020,vivienda,102775,DISPONIBLE,INEGI_CENSO_2020
110070001,Celaya,VPH_C_ELEC,2020,vivienda,107992,DISPONIBLE,INEGI_CENSO_2020
110070143,Rincón de Tamayo,POBTOT,2020,persona,11026,DISPONIBLE,INEGI_CENSO_2020
110070143,Rincón de Tamayo,VIVPAR_HAB,2020,vivienda,2918,DISPONIBLE,INEGI_CENSO_2020
110070143,Rincón de Tamayo,VPH_C_ELEC,2020,vivienda,2914,DISPONIBLE,INEGI_CENSO_2020
110070193,Yustis,POBTOT,2020,persona,1804,DISPONIBLE,INEGI_CENSO_2020
110070193,Yustis,VIVPAR_HAB,2020,vivienda,428,DISPONIBLE,INEGI_CENSO_2020
110070193,Yustis,VPH_C_ELEC,2020,vivienda,429,DISPONIBLE,INEGI_CENSO_2020
```

### 6.1. Ejemplo Ilustrativo de Caso Límite / Prueba de Faltantes
Para pruebas automatizadas de casos reservados (ej. comunidades con secreto estadístico como `110070122 San Andrés del Mezquite` donde INEGI publica `*`), el importador procesará el valor vacío como `NULL` conservando el estado:

```csv
clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente
110070122,San Andrés del Mezquite,VPH_C_ELEC,2020,vivienda,,RESERVADO,INEGI_CENSO_2020
```

> **Dataset oficial:** El archivo [`catalogo-20-localidades.csv`](catalogo-20-localidades.csv) contiene las 60 observaciones oficiales verificadas al 100% contra el ITER Guanajuato 2020.

---

## 7. Checklist Semana 1

- [x] Registrar fecha de consulta oficial (29 de octubre de 2026, actualizado al 30 de octubre) y enlaces del INEGI (Censo 2020 e ITER Guanajuato).
- [x] Confirmar las tres definiciones oficiales (`POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`), sus universos diferenciados y tratamiento metodológico de cálculos derivados.
- [x] Definir y justificar formalmente el catálogo de 20 localidades oficiales de Celaya (con claves de 9 dígitos del Marco Geoestadístico y valores censales contrastados).
- [x] Establecer reglas de integridad técnica (cero vs nulo, preservación de ceros en claves de texto y consistencia estado-valor).
- [x] Documentar con honestidad académica que el sistema se encuentra en fase de diseño documental y que la carga final en PostgreSQL se realizará en las siguientes semanas.
- [x] Atender observaciones de revisión técnica y alinear cifras entre documentación, dataset CSV y fuentes del INEGI.
