> Antecedente documental de octubre de 2026. Para stack, autenticación, alcance y reglas vigentes prevalece [DEFINICION.md](../DEFINICION.md). Este archivo no acredita implementación ni aceptación del dataset.

# Fuentes y calidad de datos

**Responsable:** Jesus Alejandro Elguera Tovar.

**Fecha de revisión:** 29 de octubre de 2026.

**Estado:** Revisión técnica de fuentes, diccionario censal y selección oficial de 20 localidades completada para Semana 1.

**Alcance:** Este documento y el dataset anexo corresponden a la fase de definición, análisis y diseño de la Semana 1. El estado actual de la implementación se describe en la definición vigente y la verificación técnica. Para respaldar la pertinencia sectorial, el equipo elaboró un expediente documental; buscó contactar a un profesionista, pero no logró establecer contacto, por lo que la entrega no incluye entrevista ni encuesta. Este archivo no acredita validación de uso por profesionales ni sustituye la revisión independiente del dataset.

---

## 1. Inventario de Fuentes Oficiales

| Fuente | Uso en el Sistema | Referencia | Periodo | Estado de Verificación |
| --- | --- | --- | --- | --- |
| **INEGI. Censo de Población y Vivienda 2020** | Marco metodológico general, conceptos censales y periodos oficiales. | [Portal del Programa Censo 2020](https://www.inegi.org.mx/programas/ccpv/2020/) | 2 al 27 de marzo | Consultado y verificado (29/10/2026). |
| **INEGI. Principales resultados por localidad (ITER 2020) Guanajuato** | Datos estadísticos de población y viviendas habitadas a nivel localidad. | [Descarga ITER Guanajuato (CSV/Metadatos)](https://www.inegi.org.mx/contenidos/programas/ccpv/2020/datosabiertos/iter/iter_11_cpv2020_csv.zip) | 2020 | Consultado y verificado (29/10/2026). Diccionario revisado. |
| **INEGI. Marco Geoestadístico Nacional** | Referencia para la estructura de claves geoestadísticas. | [Marco Geoestadístico](https://www.inegi.org.mx/temas/mg/) | 2020 | Claves contrastadas también con `ENTIDAD`, `MUN` y `LOC` del ITER. |

> **Nota:** Los datos corresponden estrictamente al ejercicio censal 2020 del INEGI.

---

## 2. Definición Metodológica de Indicadores Iniciales

El INEGI utiliza códigos mnemotécnicos en sus bases de datos del ITER. Para facilitar la comprensión en el sistema, en los reportes y en las fichas comparativas, a continuación se desglosa **qué significa cada acrónimo**, su definición en lenguaje claro y su utilidad práctica:

| Clave INEGI | Significado del Acrónimo | Nombre en Pantalla | Unidad | ¿Qué mide en la localidad? | Utilidad |
| --- | --- | --- | --- | --- | --- |
| **`POBTOT`** | **POB**lación **TOT**al | Población Total | Persona | Total de personas que residen habitualmente en la localidad. | Permite dimensionar la escala demográfica de la localidad frente a otras (volumen de habitantes). |
| **`VIVPAR_HAB`** | **VIV**iendas **PAR**ticulares **HAB**itadas | Viviendas Particulares Habitadas | Vivienda | Número de casas, departamentos o cuartos particulares que tienen habitantes fijos. | Mide el parque habitacional activo. Al contrastarlo con `POBTOT`, revela la densidad de ocupantes por vivienda. |
| **`VPH_C_ELEC`** | **V**iviendas **P**articulares **H**abitadas **C**on energía **ELÉC**trica | Viviendas con Electricidad | Vivienda | Cantidad de viviendas particulares habitadas que cuentan con servicio de luz eléctrica. | Mide el grado de cobertura y rezago de infraestructura básica de energía. |


> **Restricción de alcance:** Estos tres indicadores describen antecedentes demográficos y de servicios básicos. **No permiten** por sí solos emitir dictámenes estructurales de construcción, calcular riesgos hidrometeorológicos ni declarar una localidad como apta o ganadora sobre otra.

---

## 3. Criterios de Selección de las 20 Localidades de Celaya

El municipio de Celaya (clave geoestadística municipal **`11007`**) cuenta con más de 300 localidades registradas en el censo. Para la versión aprobada de la materia se fijó una muestra de **20 localidades** bajo los siguientes criterios técnicos:

1. **Representatividad Territorial:** Se incluyó la cabecera municipal metropolitana (Celaya) y los núcleos poblacionales más importantes distribuidos en los cuatro cuadrantes del municipio (Norte, Sur, Oriente y Poniente).
2. **Equilibrio Urbano-Rural:** Contraste intencional entre la zona urbana consolidada y comunidades rurales/ejidales, permitiendo evaluar la funcionalidad de las comparaciones A/B con diferentes niveles de electrificación y densidad.
3. **Integridad Geoestadística:** Localidades con clave geoestadística oficial única de 9 dígitos confirmada ante INEGI y disponibilidad de coordenadas de referencia para el mapa de puntos.

---

## 4. Catálogo Oficial

| # | Clave Oficial (INEGI) | Nombre de la Localidad | Tipo / Ámbito | Municipio | Estado | Fuente | Periodo |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `110070001` | Celaya | Cabecera / Urbano | Celaya | Guanajuato | INEGI ITER | 2020 |
| 2 | `110070143` | Rincón de Tamayo | Semiurbano / Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 3 | `110070161` | San Juan de la Vega | Semiurbano / Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 4 | `110070165` | San Miguel Octopan | Semiurbano / Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 5 | `110070146` | Roque | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 6 | `110070185` | Tenería del Santuario | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 7 | `110070109` | Juan Martín | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 8 | `110070116` | La Luz | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 9 | `110070174` | Santa María del Refugio | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 10 | `110070127` | Ojo Seco | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 11 | `110070166` | San Nicolás de Esquiros | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 12 | `110070135` | Presa Blanca | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 13 | `110070153` | San Elías | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 14 | `110070132` | Plancarte | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 15 | `110070110` | La Laja | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 16 | `110070118` | Los Mancera | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 17 | `110070102` | Gasca | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 18 | `110070193` | Yustis (San José de Yustis) | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 19 | `110070156` | San Isidro de la Concepción | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |
| 20 | `110070159` | San José de Guanajuato | Rural | Celaya | Guanajuato | INEGI ITER | 2020 |

---

## 5. Criterios de Calidad, Integridad y Tratamiento de Faltantes

Para garantizar consistencia con el modelo de datos (`02-modelo-datos.md`) y la interfaz (`03-diseno-interfaz.md`), se establecen las siguientes reglas estrictas:

1. **Diferenciación entre Cero y Falta de Información:**
   * El valor numérico `0` es una observación legítima (ej. una localidad con 0 viviendas sin luz).
   * Cuando no se disponga de la medición o esté protegida, el valor numérico en la base de datos debe ser `NULL` y documentarse mediante su respectivo `estado`. **Jamás se sustituirá un dato faltante o nulo por el número cero.**

2. **Convenciones de Estado del Dato (`estado`):**
   * `DISPONIBLE`: Medición censal oficial registrada numéricamente.
   * `SIN_DATO`: Localidad censada donde no se cuenta con información registrada para dicho indicador.
   * `RESERVADO`: Confidencialidad estadística. En localidades con muy pocas unidades habitadas, INEGI sustituye valores por un asterisco (`*`) para no revelar datos personales. En el sistema se registrará como valor `NULL` y estado `RESERVADO`.
   * `NO_APLICA`: El indicador no es aplicable a la naturaleza de la entidad.

3. **Integridad de Claves Oficiales:**
   * La clave geoestadística de localidad debe almacenarse siempre como tipo de dato alfanumérico, preservando estrictamente los ceros a la izquierda.

4. **Regla de Unicidad:**
   * Una tupla válida de observación se compone de `(localidad_id, indicador_id, periodo)`. No deben existir duplicados para un mismo periodo e indicador dentro de la misma localidad.

---

## 6. Contrato CSV para Carga de Datos

Estructura fija acordada con la arquitectura de backend para la importación administrativa:

```csv
clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente
110070001,Celaya,POBTOT,2020,persona,378143,DISPONIBLE,INEGI_CENSO_2020
110070001,Celaya,VIVPAR_HAB,2020,vivienda,102775,DISPONIBLE,INEGI_CENSO_2020
110070001,Celaya,VPH_C_ELEC,2020,vivienda,107992,DISPONIBLE,INEGI_CENSO_2020
110070143,Rincón de Tamayo,POBTOT,2020,persona,11026,DISPONIBLE,INEGI_CENSO_2020
110070143,Rincón de Tamayo,VIVPAR_HAB,2020,vivienda,2918,DISPONIBLE,INEGI_CENSO_2020
110070143,Rincón de Tamayo,VPH_C_ELEC,2020,vivienda,2914,DISPONIBLE,INEGI_CENSO_2020
110070193,Yustis (San José de Yustis),POBTOT,2020,persona,1804,DISPONIBLE,INEGI_CENSO_2020
110070193,Yustis (San José de Yustis),VIVPAR_HAB,2020,vivienda,428,DISPONIBLE,INEGI_CENSO_2020
110070193,Yustis (San José de Yustis),VPH_C_ELEC,2020,vivienda,429,DISPONIBLE,INEGI_CENSO_2020
```


> **Dataset:** El archivo [`catalogo-20-localidades.csv`](catalogo-20-localidades.csv) contiene las 60 observaciones de las 20 localidades seleccionadas. En esta selección, las 60 observaciones se publican como disponibles; el ejemplo de Yustis arriba no es un caso reservado.

## 7. Revalidación reproducible del dataset

El 23 de noviembre de 2026 se descargó el [ZIP oficial ITER Guanajuato](https://www.inegi.org.mx/contenidos/programas/ccpv/2020/datosabiertos/iter/iter_11_cpv2020_csv.zip). Su SHA-256 es `d8e060db9a11d7cdf78a761bfd7732c8b7643d592b0a885919baef7a7de2179c`. Se contrastó el miembro `iter_11_cpv2020/conjunto_de_datos/conjunto_de_datos_iter_11CSV20.csv`; el ZIP descargado se mantiene fuera del repositorio.

Con Python 3 y la biblioteca estándar, se puede repetir el contraste de datos y regenerar el catálogo de coordenadas:

```bash
python3 scripts/datos/validar_iter.py /ruta/al/iter_11_cpv2020_csv.zip \
  --coordenadas docs/semana-1/coordenadas-20-localidades.csv
```

Resultado observado: `OK: 60 observaciones, 20 localidades; valores y coordenadas coinciden con ITER 2020.` El script comprueba claves, duplicados, nombre oficial, periodo, indicador, unidad, valor, estado y código de fuente. Convierte los campos oficiales `LATITUD` y `LONGITUD` de grados, minutos y segundos a grados decimales. El archivo separado [`coordenadas-20-localidades.csv`](coordenadas-20-localidades.csv) conserva CVEGEO como texto y coordenadas como par.

---

## 8. Verificación contra el diccionario y metadatos oficiales (2 de diciembre de 2026)

Se volvió a descargar el ZIP oficial (misma URL de §7) y su SHA-256 resultó **idéntico** al registrado el 23 de noviembre (`d8e060db9a11d7cdf78a761bfd7732c8b7643d592b0a885919baef7a7de2179c`); `validar_iter.py` confirmó de nuevo las 60 observaciones y reprodujo `coordenadas-20-localidades.csv` sin diferencias. Por tanto no se corrigió ningún valor.

**Localizador.** `iter_11_cpv2020/diccionario_datos/diccionario_datos_iter_11CSV20.csv` («CENSO DE POBLACIÓN Y VIVIENDA 2020 · Relación de indicadores · Cuarta edición»), columnas «Indicador», «Descripción» y «Mnemónico»; metadatos en `iter_11_cpv2020/metadatos/metadatos_iter_11_cpv2020.txt` (`title`: «Principales resultados por localidad (ITER) del Censo de Población y Vivienda 2020. Datos oportunos», `publisher`: INEGI, `modified: 2022-05-19`, `temporal: 2020-03-15`).

| Núm. | Mnemónico | Indicador (diccionario) | Descripción / universo (texto literal del diccionario) |
| --- | --- | --- | --- |
| 1 | `POBTOT` | Población total | Total de personas que residen habitualmente en el país, la entidad federativa, el municipio o la demarcación territorial y la localidad. Incluye la estimación del número de personas en viviendas particulares sin información de ocupantes. Incluye a la población que no especificó su edad. |
| 227 | `VIVPAR_HAB` | Viviendas particulares habitadas | Viviendas particulares habitadas de cualquier clase: casa única en el terreno; casa que comparte terreno con otra(s); casa dúplex; departamento en edificio; vivienda en vecindad o cuartería; vivienda en cuarto de azotea de un edificio; local no construido para habitación, vivienda móvil; refugio y no especificado de vivienda particular. Excluye a las viviendas particulares sin información de ocupantes. |
| 242 | `VPH_C_ELEC` | Viviendas particulares habitadas que disponen de energía eléctrica | Viviendas particulares habitadas que tienen energía eléctrica. Comprende las viviendas particulares para las que se captaron las características de la vivienda, clasificadas como: casa única en el terreno; casa que comparte terreno con otra(s); casa dúplex; departamento en edificio; vivienda en vecindad o cuartería; vivienda en cuarto de azotea de un edificio y no especificado de vivienda particular. Incluye a las viviendas particulares sin información de ocupantes. |

**Universos distintos (confirmado por el diccionario).** `VIVPAR_HAB` **excluye** las viviendas particulares sin información de ocupantes; `VPH_C_ELEC` las **incluye** y se clasifica con un conjunto de tipos de vivienda distinto (no menciona «local no construido para habitación», «vivienda móvil» ni «refugio»). `POBTOT` incluye una estimación de personas en viviendas sin información de ocupantes. Por eso no se divide un indicador entre otro ni se impone `VPH_C_ELEC <= VIVPAR_HAB` (en Celaya, `VPH_C_ELEC` 107 992 > `VIVPAR_HAB` 102 775). La unidad `persona`/`vivienda` no figura en el diccionario: la fijó el equipo según el tipo de conteo.

**`fecha_consulta`.** Las fuentes cargadas llevan `2026-11-23`, la fecha de la descarga y contraste del ZIP registrada en §7 (respaldada por el SHA-256 anotado entonces y reverificado el 2026-12-02). La fila de §1 («Consultado y verificado (29/10/2026)») se refiere a la consulta previa de la página y el diccionario, no a los datos cargados. No se usa la fecha de esta reverificación ni se atribuye ninguna otra. La cita de edición es «Datos oportunos; diccionario cuarta edición; metadatos modificados el 2022-05-19», tomada de los propios archivos.

Comprobación reproducible: `python3 -I scripts/datos/verificar_diccionario_iter.py /ruta/iter_11_cpv2020_csv.zip` (compara literalmente descripción y universo con `backend/app/services/carga_dataset.py`; el ZIP no se versiona).
