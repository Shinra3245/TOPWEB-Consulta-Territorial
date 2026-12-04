# Informe M2: Experimento reproducible y validación (inundación histórica 2014)

> **Revisión independiente:** Las cifras y hashes siguientes son los reportados por el autor original; el cruce y las métricas aún no han sido reproducidos en esta revisión. Se descargó el ZIP ITER oficial y su SHA-256 coincide con la tabla; no se comprobó el ZIP CLEU ni el CSV cruzado. Falta el código de construcción del CSV y la revisión A1 de fuentes y condiciones de uso. No se han validado conclusiones con datos oficiales.

- **Alcance:** Ampliación experimental de investigación ML (fuera de los requisitos obligatorios de la primera versión de la propuesta académica).
- **Responsable:** Jesús Elguera Tovar
- **Versión del código:** `m2-historical-flood-v1-noleak (versión original, modificada en revisión)` ([ml/experimento_inundacion.py](../../ml/experimento_inundacion.py))
- **Fecha de ejecución (UTC):** `2026-12-03T23:33:44+00:00`
- **Semilla aleatoria:** No aplica (el algoritmo de regresión logística L2 por Newton-Raphson y la partición determinista por municipio no usan aleatoriedad).
- **Veredicto:** **`experimental_no_apto_para_decisiones`** — El módulo no mejora de forma útil la línea base y no debe integrarse en decisiones ni publicarse como riesgo actual.

---

## 1. Fuentes oficiales y trazabilidad

Los archivos oficiales se descargaron localmente desde INEGI (política de Datos Abiertos / Libre Uso citando la fuente) y **no se versionan en este repositorio**:

| Fuente oficial | URL oficial | Archivo ZIP local | Tamaño (bytes) | SHA-256 | Cobertura / rol |
|---|---|---|---:|---|---|
| INEGI — Características de las Localidades y del Entorno Urbano 2014 (CLEU 2014) | https://www.inegi.org.mx/programas/cleu/2014/#microdatos | `localidades_11_csv.zip` (`resloc_11csv14.csv`) | 752 516 | `100893cc29d1c01a6132c0ef9eed2559a07dffd2fa59d4302ac4e3466ed69e88` | Etiqueta histórica `INUNDACION` (`Con daño` → `1`, `Sin daño` → `0`) y `ALTITUD` para Guanajuato (entidad `11`). |
| INEGI — Censo de Población y Vivienda 2020 (ITER Guanajuato) | https://www.inegi.org.mx/contenidos/programas/ccpv/2020/datosabiertos/iter/iter_11_cpv2020_csv.zip | `iter_11_cpv2020_csv.zip` (`conjunto_de_datos_iter_11CSV20.csv`) | 1 946 527 | `d8e060db9a11d7cdf78a761bfd7732c8b7643d592b0a885919baef7a7de2179c` | Variables `ALTITUD`, `POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC` por localidad (`CVEGEO` de 9 dígitos). |

- **Cruce realizado:** unión exacta por `CVEGEO` (9 dígitos) filtrando Celaya (`11007`) e Irapuato (`11017`), excluyendo totales municipales (`LOC = 0000`) y localidades no especificadas (`9998`, `9999`).
- **SHA-256 del CSV cruzado (`celaya_irapuato_real.csv`):** `6cdee8bed34ad9c7fce86d869dd2ec6af6681ab525f49952f3c335f567f8977d`.
- **Observaciones resultantes:** **610 localidades etiquetadas** (`0` sin dato en el cruce): **36 con daño (`5.9 %`)** —18 en Celaya y 18 en Irapuato— y **574 sin daño** —210 en Celaya y 364 en Irapuato—. Coincide exactamente con los conteos reportados en [AUDITORIA-ML-M1.md](AUDITORIA-ML-M1.md).

---

## 2. Metodología sin fuga de información

Para corregir la fuga de información detectada en ATLAS (`agreeing_features` sobre ambos municipios en [AUDITORIA-ML-M1.md](AUDITORIA-ML-M1.md)):

1. **Partición espacial por grupos (leave-one-municipality-out):** se entrena exclusivamente en un municipio (p. ej. Irapuato, `n = 382`) y se evalúa en el otro (Celaya, `n = 228`), y viceversa.
2. **Preprocesamiento encapsulado en `train`:** descarte de variables sin varianza, imputación por mediana de faltantes numéricos (vacíos en el CSV preparado; los códigos oficiales deben transformarse explícitamente antes) y estandarización (`z-score`) se calculan **únicamente sobre `train`** en cada fold. Nunca se imputan etiquetas objetivo.
3. **Línea base:** clasificador de clase mayoritaria observado en `train` (predice siempre `0`, sin daño).
4. **Modelo evaluado:** regresión logística con regularización L2 (`l2 = 1.0`) y pesos inversamente proporcionales a la frecuencia de clase (`n / (2 * pos)` y `n / (2 * neg)`). No se añadieron modelos más complejos porque las variables disponibles no muestran señal separable sin fuga.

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
- **En Irapuato:** el modelo entrenado en Celaya detecta 14 de 18 casos con daño (`TP = 14`, `FN = 4`), pero a costa de **270 falsos positivos** sobre 364 localidades sin daño (precisión de `4.93 %`, prácticamente equivalente a alertar a más del 74 % del municipio).

---

## 4. Limitaciones y conclusión

1. **Desfase temporal:** las variables censales usadas (`POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`) corresponden a ITER **2020**, mientras que la etiqueta de CLEU **2014** reporta daños ocurridos entre **2010 y 2014**.
2. **Ausencia de variables físicas validadas:** sin capas hidrográficas y topográficas oficiales validadas (pendiente/CEM, distancia a cauces/canales con geometría y CRS verificados), las variables censales y la altitud puntual no separan el fenómeno de inundación entre municipios.
3. **Desbalance severo:** solo existen 36 casos positivos en ambos municipios (18 por municipio).
4. **Conclusión operativa:** el módulo queda clasificado como **`experimental_no_apto_para_decisiones`**. No debe conectarse a la interfaz pública ni presentarse como riesgo actual, susceptibilidad o dictamen de construcción. El sistema académico de Consulta Territorial funciona por completo sin este módulo.

---

## 5. Comando de reproducción

Con un CSV local validado que siga el contrato de [AUDITORIA-ML-M1.md](AUDITORIA-ML-M1.md) (sin dependencias externas, Python ≥ 3.11):

```bash
python3 ml/experimento_inundacion.py \
  --csv /ruta/local/celaya_irapuato_real.csv \
  --col-municipio cve_mun \
  --col-objetivo riesgo_inundacion_2014 \
  --features altitud_m pobtot vivpar_hab vph_c_elec \
  --salida informe_m2.json
```

La evaluación es retrospectiva: ITER 2020 ocurre después del periodo de la etiqueta y no permite predicción prospectiva de 2014. La coincidencia de claves entre periodos no demuestra por sí sola continuidad territorial; A1 debe revisar cobertura, definición de la etiqueta, procedencia y condiciones de uso antes de aceptar el cruce. La salida usa creación exclusiva y rechaza una ruta existente, incluida la entrada.

Los [términos generales de INEGI](https://www.inegi.org.mx/inegi/terminos.html) permiten adaptar información con atribución y conservación de metadatos, y prohíben aparentar respaldo oficial; A1 debe verificar su aplicación a los archivos concretos. El [INEGI describe el levantamiento CLEU en 2014](https://www.inegi.org.mx/programas/cleu/2014/). No se localizó en esta revisión el enlace directo al ZIP CLEU mencionado por el autor; no se descargó ni se comprobó su hash.
