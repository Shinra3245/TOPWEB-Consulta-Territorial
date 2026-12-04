# Informe M2: Experimento reproducible y validación (inundación histórica 2014)

> **Revisión independiente:** El 4 de diciembre de 2026 (UTC) se descargó CLEU desde SCITEL e ITER desde INEGI, se generó un cruce reproducible y se reprodujeron los conteos y las matrices de este informe. El CSV generado tiene un SHA distinto del reportado originalmente; no se dispone del CSV original para comparar sus bytes. La revisión humana A1 de pertinencia, continuidad de claves y condiciones de uso sigue pendiente.

- **Alcance:** Ampliación experimental de investigación ML (fuera de los requisitos obligatorios de la primera versión de la propuesta académica).
- **Responsable:** Jesús Elguera Tovar
- **Versión del código:** `m2-historical-flood-v1-noleak (versión original, modificada en revisión)` ([ml/experimento_inundacion.py](../../ml/experimento_inundacion.py))
- **Fecha de ejecución (UTC):** `2026-12-03T23:33:44+00:00`
- **Semilla aleatoria:** No aplica (el algoritmo de regresión logística L2 por Newton-Raphson y la partición determinista por municipio no usan aleatoriedad).
- **Veredicto:** **`experimental_no_apto_para_decisiones`** — El módulo no mejora de forma útil la línea base y no debe integrarse en decisiones ni publicarse como riesgo actual.

---

## 1. Fuentes oficiales y trazabilidad

Los archivos oficiales se consultaron sin incluirlos en el repositorio:

| Fuente | Recurso y miembro | SHA-256 verificado | Rol |
|---|---|---|---|
| INEGI CLEU 2014, [SCITEL evento 8](https://www.inegi.org.mx/app/scitel/Default?ev=8) | [CSV Guanajuato](https://www.inegi.org.mx/contenidos/programas/ccpv/iter/zip/resloc2014/resloc_11csv14.csv), 11 683 422 bytes, codificación Windows-1252 | `24fcec7b2491de21b388114135a0cc2d0648f1fb9d54462f848f9b3be0684eb1` | Etiqueta `INUNDACION` |
| INEGI ITER 2020 | [ZIP Guanajuato](https://www.inegi.org.mx/contenidos/programas/ccpv/2020/datosabiertos/iter/iter_11_cpv2020_csv.zip), miembro `iter_11_cpv2020/conjunto_de_datos/conjunto_de_datos_iter_11CSV20.csv`, UTF-8 con o sin BOM | `d8e060db9a11d7cdf78a761bfd7732c8b7643d592b0a885919baef7a7de2179c` | Altitud y tres conteos |

El SHA-256 del miembro CSV ITER extraído es `083193a3b0b680fbfc596ee2b86a5e1225d39bb5e864dd9dc0c93e8fd9d60342`.

El ZIP CLEU `localidades_11_csv.zip`, su supuesto miembro y hash `100893cc29d1c01a6132c0ef9eed2559a07dffd2fa59d4302ac4e3466ed69e88` fueron reportados originalmente por Jesús, pero no se encontró ese ZIP en SCITEL ni se verificó su hash. El recurso directo oficial sí fue comprobado; no se afirma que ambos archivos sean idénticos.

Según el [descriptor oficial CLEU](https://www.inegi.org.mx/contenidos/programas/cleu/2014/doc/fd_resloc_2014.pdf), `INUNDACION` refiere afectaciones en la localidad por lluvias o desbordamiento de ríos en los últimos cuatro años; es información histórica declarada, no riesgo futuro ni afectación predial. El archivo observado contiene `Con daño` y `Sin daño`; se transforman respectivamente a `1` y `0`, el vacío queda vacío y cualquier otro valor se rechaza. El universo CLEU de localidades no representa todas las localidades de ITER: ver [cobertura y diseño del INEGI](https://www.inegi.org.mx/programas/cleu/2014/).

**Cruce verificado:** se concatenan las columnas oficiales de entidad (2), municipio (3) y localidad (4), conservando ceros; en CLEU además se contrasta con `CVEGEO`. Se filtran Celaya `11007` e Irapuato `11017`, se excluyen `0000`, `9998`, `9999`, se rechazan duplicados y se aplica intersección exacta. La igualdad de clave no demuestra continuidad territorial 2014–2020. Valores `*`, `N/D` o vacío de ITER se normalizan a vacío; números enteros no negativos y cero se conservan, el resto se rechaza. Las cuatro variables, **incluida altitud**, proceden de ITER 2020; en 25 coincidencias la altitud CLEU difiere de ITER, por lo que no son intercambiables.

| Contabilidad | CLEU | ITER |
|---|---:|---:|
| Filas totales | 9091 | 8945 |
| Fuera de municipios | 8328 | 8184 |
| Totales o localidades no especificadas excluidas | 0 | 6 |
| Localidades seleccionadas | 763 | 755 |
| Sin contraparte | 153 | 145 |

El cruce contiene 610 filas: Celaya 18 positivas y 210 negativas; Irapuato 18 positivas y 364 negativas; sin etiquetas vacías. Hay 232 valores suprimidos en cada variable de vivienda, y ninguno faltante en las otras dos columnas del cruce. El CSV reproducido ordenado por clave, UTF-8 y salto LF tiene SHA-256 `fcbcfcf4d1e394e03f1df3b9af489d79b10be890bd1dfda85dcc21891ddfe5e8`; difiere del hash original `6cdee8bed34ad9c7fce86d869dd2ec6af6681ab525f49952f3c335f567f8977d`, cuyas diferencias no se pueden atribuir sin el archivo original.

---

## 2. Partición y preprocesamiento por municipio

Para corregir la fuga de información detectada en ATLAS (`agreeing_features` sobre ambos municipios en [AUDITORIA-ML-M1.md](AUDITORIA-ML-M1.md)):

1. **Partición espacial por grupos (leave-one-municipality-out):** se entrena exclusivamente en un municipio (p. ej. Irapuato, `n = 382`) y se evalúa en el otro (Celaya, `n = 228`), y viceversa.
2. **Preprocesamiento encapsulado en `train`:** descarte de variables sin varianza, imputación por mediana de faltantes numéricos (vacíos en el CSV preparado; los códigos oficiales deben transformarse explícitamente antes) y estandarización (`z-score`) se calculan **únicamente sobre `train`** en cada fold. Nunca se imputan etiquetas objetivo.
3. **Línea base:** clasificador de clase mayoritaria observado en `train` (predice siempre `0`, sin daño).
4. **Modelo evaluado:** regresión logística con regularización L2 (`l2 = 1.0`) y pesos inversamente proporcionales a la frecuencia de clase (`n / (2 * pos)` y `n / (2 * neg)`). No se añadieron modelos más complejos porque las variables disponibles no justifican añadir complejidad con esta evaluación.

---

## 3. Resultados obtenidos

Variables evaluadas: `altitud_m`, `pobtot`, `vivpar_hab`, `vph_c_elec`.

| Municipio de prueba (holdout) | Modelo | Positivos reales | Negativos reales | TP | FP | TN | FN | Precisión | Exhaustividad (Recall) | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Celaya** (`n_test = 228`, `n_train = 382`) | Baseline (clase mayoritaria) | 18 | 210 | 0 | 0 | 210 | 18 | 0.0000 | 0.0000 | 0.0000 |
| **Celaya** (`n_test = 228`, `n_train = 382`) | Regresión logística L2 | 18 | 210 | 0 | 4 | 206 | 18 | **0.0000** | **0.0000** | **0.0000** |
| **Irapuato** (`n_test = 382`, `n_train = 228`) | Baseline (clase mayoritaria) | 18 | 364 | 0 | 0 | 364 | 18 | 0.0000 | 0.0000 | 0.0000 |
| **Irapuato** (`n_test = 382`, `n_train = 228`) | Regresión logística L2 | 18 | 364 | 14 | 270 | 94 | 4 | **0.0493** | **0.7778** | **0.0927** |

### Lectura de falsos positivos y falsos negativos

- **En Celaya:** el modelo entrenado en Irapuato falla en detectar cualquiera de los 18 casos con daño (`FN = 18`, `TP = 0`) y además marca 4 localidades sin daño (`FP = 4`). No aporta ninguna mejora sobre el baseline.
- **En Irapuato:** el modelo entrenado en Celaya detecta 14 de 18 casos con daño (`TP = 14`, `FN = 4`), pero a costa de **270 falsos positivos** sobre 364 localidades sin daño (precisión de `4.93 %`, 270/364 = 74.18 % de los negativos observados; se marcaron 284/382 = 74.35 % de las localidades evaluadas de ese municipio).

---

## 4. Limitaciones y conclusión

1. **Desfase temporal:** las variables censales usadas (`POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`) corresponden a ITER **2020**, mientras que la etiqueta de CLEU **2014** se refiere a los **cuatro años previos** al levantamiento de 2014.
2. **Ausencia de variables físicas validadas:** sin capas hidrográficas y topográficas oficiales validadas (pendiente/CEM, distancia a cauces/canales con geometría y CRS verificados), las variables censales y la altitud puntual no separan el fenómeno de inundación entre municipios.
3. **Desbalance severo:** solo existen 36 casos positivos en ambos municipios (18 por municipio).
4. **Conclusión operativa:** el módulo queda clasificado como **`experimental_no_apto_para_decisiones`**. No debe conectarse a la interfaz pública ni presentarse como riesgo actual, susceptibilidad o dictamen de construcción. La primera versión académica no requiere este módulo.

---

## 5. Comando de reproducción

Se requieren Python ≥ 3.11 y los dos recursos descargados arriba, fuera del repositorio. La salida se crea exclusivamente: un archivo existente, un enlace simbólico existente o la entrada no se sobrescriben.

```bash
python3 ml/cruce_cleu_iter.py --cleu /ruta/resloc_11csv14.csv --iter /ruta/iter_11_cpv2020_csv.zip --salida /ruta/cruce.csv
python3 ml/experimento_inundacion.py --csv /ruta/cruce.csv --features altitud_m pobtot vivpar_hab vph_c_elec --salida /ruta/informe.json
python3 -m unittest discover -s tests/ml -v
```

El primer comando imprime las contabilidades y hashes en JSON. La imputación, selección de variables y escalado se ajustan exclusivamente con los datos de entrenamiento de cada municipio; el clasificador mayoritario también se ajusta solo con train. Las métricas sin denominador se expresan como cero por convención, no indican que exista precisión medible. La regresión rechaza un sistema singular o no convergente; el contraste independiente descrito abajo cubre únicamente este conjunto y estos parámetros. Las pruebas usan fixtures, mientras que las cifras de la tabla se ejecutaron con los archivos oficiales cuyos hashes se indican arriba.

La evaluación es retrospectiva: ITER 2020 ocurre después del periodo de la etiqueta y no permite predicción prospectiva de 2014. Los [términos generales de INEGI](https://www.inegi.org.mx/inegi/terminos.html) permiten adaptar información con atribución y conservación de metadatos, y prohíben aparentar respaldo oficial; A1 debe revisar su aplicación y la pertinencia de los archivos y del cruce. El experimento es una ampliación adicional, no requisito docente ni funcionalidad Laravel.


## 6. Auditoría independiente adicional

El 4 de diciembre de 2026 UTC se descargaron nuevamente ambos recursos indicados arriba y se verificaron sus hashes, las 610 filas, los faltantes y las matrices de confusión indicadas. La búsqueda local por nombres relacionados no encontró el CSV original; por tanto no es posible determinar si la diferencia de SHA se debe a orden, formato o contenido, ni afirmar equivalencia con el original. El miembro CSV de ITER se verificó dentro del ZIP; las entradas no se incorporan al repositorio.

Como comprobación adicional de continuidad, se compararon los nombres de localidad de las 610 claves coincidentes, ignorando solo mayúsculas y espacios extremos: 38 nombres no son idénticos. Esto no demuestra que 38 claves hayan cambiado de localidad: pueden existir variaciones ortográficas, renombres u otras causas. Tampoco valida las 572 restantes; se requiere revisar fuentes históricas y cambios territoriales por localidad, además de los 153 y 145 registros sin contraparte. La aprobación A1 sigue pendiente.

El script `scripts/contrastar_optimizador_ml.py` compara los dos folds contra `sklearn.linear_model.LogisticRegression` con `C=1`, pesos balanceados, intercepto sin penalizar y `lbfgs`; en un entorno aislado con scikit-learn 1.9.1 se observó, respectivamente para Celaya e Irapuato, diferencia máxima de coeficientes de 4.35e-7 y 4.74e-9, y de scores de 5.49e-8 y 9.18e-10, sin diferencias de clasificación al umbral 0.5. La tolerancia de referencia para repetir la comparación es 1e-5 en coeficientes y scores y cero diferencias de clasificación; no prueba convergencia o equivalencia en todos los datos. Ejecución desde la raíz: `python scripts/contrastar_optimizador_ml.py /ruta/cruce.csv`, en un entorno separado con scikit-learn instalado.

La separación por municipio y el ajuste en train evitan esas fugas concretas, pero no impiden que quien invoca el programa incluya como variable una copia o derivado del objetivo; la selección y procedencia de todas las variables necesitan revisión humana. El desfase de 2020 posterior a la etiqueta impide interpretar las métricas como pronóstico prospectivo. Dos municipios, la selección por intersección, la falta de independencia espacial garantizada y la ausencia de validación externa limitan la generalización. La cota numérica absoluta de 10¹² rechaza valores extremos para evitar desbordamiento en cálculos; es una defensa técnica, no validación sustantiva.
