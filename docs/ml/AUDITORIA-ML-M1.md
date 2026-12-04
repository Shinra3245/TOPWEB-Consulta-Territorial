# Auditoría M1: Experimento de Machine Learning en ATLAS

- **Alcance:** Ampliación experimental de investigación ML (no forma parte de los requisitos obligatorios de la primera versión de la propuesta académica).
- **Responsable:** Jesús Elguera Tovar
- **Rama base de TOPWEB:** `origin/main` (`34b736b`, 3 de diciembre de 2026)
- **Referencia auditada (solo lectura):** `https://github.com/Shinra3245/ATLAS`
  - **Commit exacto consultado:** `9047da8dc27a5753235cb2e717cd45a8fc2182a2` (`2026-09-30 12:34:54 -0600` — *"Update historical flood experiment version and improve ML metrics reporting"*)
- **Estado del repositorio ATLAS:** No modificado. No se publican predicciones ni se habilita ML en el sistema.

---

## 1. Resumen ejecutivo

El repositorio de ATLAS incluye un experimento histórico de clasificación binaria (`historical-flood-2014-v2`) sobre daño por inundación reportado en **2014** (`riesgo_inundacion_2014`) para localidades de Celaya e Irapuato. Aunque el módulo de estado (`ml/status.py`) y la API (`engine/services/ml_info.py`) publican el estado `HISTORICAL_EXPERIMENT`, **el experimento no supera la compuerta de validación (`is_ml_enabled() == False`, `useful_for_a_decision == False`)** y no publica susceptibilidad ni probabilidad real de riesgo.

Los hallazgos críticos de esta auditoría son:

1. **Procedencia incompleta y dataset ausente en Git:** El archivo que consume el script de entrenamiento (`data/processed/v1/analysis_units.csv`) no está versionado en el commit `9047da8` de ATLAS, y la procedencia independiente de la etiqueta `riesgo_inundacion_2014` figura explícitamente como **no verificada** (`GateCheck(3, "fuente", False)`).
2. **Contradicciones documentales activas:** Coexisten documentos que declaran que no existe variable objetivo ni experimento activo (`ML_VALIDATION_GATE.md`, `ml/README.md`, `ml/experiments/README.md`, `docs/data/datasets.md`) con código y contrato API que exponen `HISTORICAL_EXPERIMENT` y `enabled: true` (`ml/status.py`, `engine/services/ml_info.py`, `docs/api/REST_CONTRACT_V1.md`).
3. **Fuga de información (data leakage) confirmada en código:** `ml/training/historical_flood.py` selecciona variables usando las etiquetas de **ambos municipios** (`agreeing_features(labeled)`) antes de separar entrenamiento y prueba por municipio. Aun con esa ventaja indebida, la precisión cae a **25.0 % en Celaya** y **5.8 % en Irapuato** (161 falsos positivos).
4. **Insuficiencia del alcance académico actual para ML:** Las 20 localidades de Celaya y los 3 conteos ITER 2020 (`POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`) de Consulta Territorial no constituyen un conjunto apto para entrenar ni validar un modelo predictivo.

---

## 2. Inventario de archivos auditados en ATLAS (`9047da8`)

| Archivo en ATLAS | Rol observado |
|---|---|
| `ml/status.py` | Declara `ML_STATUS = "HISTORICAL_EXPERIMENT"`, 13 `GATE_CHECKS` (11 `True`, 2 `False`: `fuente` y `utilidad_real`) e `is_ml_enabled() -> False`. |
| `ml/training/historical_flood.py` | Script autocontenido (biblioteca estándar) que lee `data/processed/v1/analysis_units.csv`, filtra variables por signo coincidente y entrena regresión logística L2 ponderada. |
| `docs/analytics/ML_VALIDATION_GATE.md` | Define la compuerta de 13 checks, orden de algoritmos y reglas de explicabilidad. Contiene texto desactualizado respecto a `ml/status.py`. |
| `ml/README.md` y `ml/experiments/README.md` | Reglas de reproducibilidad, dependencias y compuerta obligatoria. |
| `engine/services/ml_info.py` | Publica métricas precalculadas de `historical-flood-2014-v2` y limitaciones; no importa `ml/` en tiempo de consulta. |
| `docs/api/REST_CONTRACT_V1.md` | Contrato API (`GET /api/ml/status`, `ml_status` en metadatos y bloque `ml.experiment` en análisis). |
| `backend/app/api/metadata.py`, `backend/app/api/meta.py`, `backend/app/adapters/engine_adapter.py` | Reenvían el estado de ML del motor; usan `DISABLED_PENDING_TARGET_VALIDATION` como valor por omisión si falla el adaptador. |
| `docs/data/datasets.md`, `docs/data/data_quality.md`, `docs/data/data_dictionary.md` | Inventario, conteo de nulos y limitaciones del maestro de 755 localidades. |
| `tests/engine/test_historical_flood_training.py` | Verifica que `_FEATURES` y `_HOLDOUTS` de `ml_info.py` coincidan con `historical_flood.py` (requiere `analysis_units.csv` local). |

---

## 3. Caracterización del experimento histórico

### 3.1 Evidencia verificada en código y documentación de ATLAS

- **Objetivo histórico:** Clasificación binaria de antecedente de daño por inundación reportado en 2014 (`riesgo_inundacion_2014`). **No representa amenaza ni riesgo actual.**
- **Unidad de análisis:** Localidad (755 localidades en total: 434 de Irapuato y 321 de Celaya, según `docs/data/datasets.md:7` y `docs/data/data_quality.md:7`).
- **Cobertura temporal:** Etiqueta referida a **2014**; variables censales referidas a **2020** (`docs/data/datasets.md:89`); fecha vectorial de distancias marcada como `UNKNOWN`.
- **Definición de etiqueta (`docs/data/data_dictionary.md:30`):**
  - `1`: Con daño reportado en 2014.
  - `0`: Sin daño reportado en 2014 (*0 no demuestra seguridad*).
  - `null` / vacío: Sin información (no se rellena).
- **Distribución y clase minoritaria (`ml/status.py:43-46`, `docs/data/data_quality.md:63`, `engine/services/ml_info.py:60-63`):**
  - **755** localidades totales.
  - **610** etiquetadas (`80.8 %`) y **145** sin dato (`19.2 %`).
  - **574** sin daño (`0`) y **36** con daño (`1`, **`5.9 %`** de las etiquetadas): **18 casos positivos en Celaya** y **18 en Irapuato** (deducido de `engine/services/ml_info.py:63`: *"2 de 18"* en Celaya y *"10 de 18"* en Irapuato).
- **Variables candidatas en `ml/training/historical_flood.py:14-23` (8 variables):**
  `altitude_m`, `dist_rio_arroyo_m`, `dist_cuerpo_agua_m`, `dist_canal_m`, `dist_infra_hidrica_m`, `dist_camino_m`, `dist_carretera_m`, `pobtot`.
  - Variables retenidas tras `agreeing_features`: `altitude_m`, `dist_canal_m`, `pobtot` (`engine/services/ml_info.py:32-36`).
- **Modelo y resultados publicados (`engine/services/ml_info.py:38-55`, `ml/training/historical_flood.py:121-149`):**
  - Regresión logística con regularización L2 (`strength=1.0`, sin penalizar intercepto) y pesos inversamente proporcionales a la frecuencia de clase (`count / (2 * positives)` y `count / (2 * negatives)`).
  - Baseline de referencia: clase mayoritaria (`F1 = 0` para la clase con daño).
  - Holdout **Celaya** (entrenado en Irapuato): precisión `0.250`, recall `0.111`, F1 `0.154` (`TP = 2`, `FP = 6`, `FN = 16`).
  - Holdout **Irapuato** (entrenado en Celaya): precisión `0.058`, recall `0.556`, F1 `0.106` (`TP = 10`, `FP = 161`, `FN = 8`).

### 3.2 Afirmaciones pendientes de comprobar

- **Reproducibilidad directa del CSV:** `data/processed/v1/analysis_units.csv` no existe en el árbol versionado del commit `9047da8`; no fue posible re-ejecutar `holdout_metrics()` sobre los datos reales sin reconstruir el pipeline de datos desde `data/incoming/` (también ausente en el clon).
- **Procedencia y licencia de la etiqueta `riesgo_inundacion_2014`:** `ml/status.py:41` marca `fuente = False` (*"Procedencia de la etiqueta aún parcial"*) y `docs/data/datasets.md:111-119` señala compilación entregada por el equipo sin geometrías originales, sin script de distancias y con datum de coordenadas `CRS_UNKNOWN`.
- **Coherencia temporal (causalidad invertida):** Se usan variables de **2020** (`pobtot` y distancias vectoriales sin fecha verificada) para explicar un evento de **2014**, lo cual introduce un problema temporal que no está resuelto ni cuantificado.

---

## 4. Contraste de documentación histórica contradictoria

No se elimina el historial de ATLAS; se documentan las discrepancias exactas encontradas en `9047da8`:

| Tema | Versión A (estado anterior no actualizado) | Versión B (código/contrato más reciente) |
|---|---|---|
| **Existencia de variable objetivo** | `docs/analytics/ML_VALIDATION_GATE.md:12`: *"El dataset maestro declara que no existe variable objetivo de ML creada."*<br>`docs/data/datasets.md:119`: *"sin variable objetivo ML."* | `ml/status.py:39`: `GateCheck(1, "variable_objetivo", True, "riesgo_inundacion_2014, solo como daño histórico.")`<br>`docs/data/data_dictionary.md:30`: documenta `riesgo_inundacion_2014`. |
| **Estado del checklist (13 checks)** | `docs/analytics/ML_VALIDATION_GATE.md:18-32`: marca los **13 checks con `✗`**. | `ml/status.py:38-52`: marca **11 checks en `True`** y solo **2 en `False`** (`fuente` y `utilidad_real`). |
| **Estado del experimento** | `docs/analytics/ML_VALIDATION_GATE.md:34` y `ml/experiments/README.md:8`: *"Experimento candidato (no activo)"*.<br>`ml/README.md:18`: *"PENDIENTE DE DECISIÓN DEL EQUIPO"*. | `docs/analytics/ML_VALIDATION_GATE.md:3`, `ml/status.py:17`, `docs/api/REST_CONTRACT_V1.md:54`: estado `HISTORICAL_EXPERIMENT` visible en el análisis. |
| **Bandera `enabled`** | `ml/status.py:55-58`: `is_ml_enabled()` devuelve `False` porque exige todos los checks en `True`. | `engine/services/ml_info.py:94` y `docs/api/REST_CONTRACT_V1.md:54,310`: devuelve `enabled: true` cuando la localidad está dentro del área soportada (aunque `useful_for_a_decision` sea `false`). |
| **Algoritmo usado vs. planificado** | `docs/analytics/ML_VALIDATION_GATE.md:42` y `ml/experiments/README.md:35-37`: baseline simple → Random Forest → XGBoost. | `ml/training/historical_flood.py:121`: implementa únicamente regresión logística L2 ponderada (sin Random Forest ni XGBoost). |

**Conclusión sobre la contradicción:** El código evolucionó hacia `HISTORICAL_EXPERIMENT` (`historical-flood-2014-v2`), pero varios documentos base quedaron congelados en la fase previa (`DISABLED_PENDING_TARGET_VALIDATION`). Además, el campo `enabled: true` en `ml_info.py` puede malinterpretarse como "modelo aprobado", cuando en realidad `is_ml_enabled()` es `False` y `useful_for_a_decision` es `False`.

---

## 5. Análisis de fuga de información (Data Leakage) y propuesta metodológica

### 5.1 Fuga identificada en `ml/training/historical_flood.py`

En `ml/training/historical_flood.py:57-62`:

```python
labeled = rows if rows is not None else load_labeled()
features = agreeing_features(labeled)          # <-- USA AMBOS MUNICIPIOS (incluye held_out)
for held_out in MUNICIPALITIES:
    train = [row for row in labeled if row["municipality"] != held_out]
    test = [row for row in labeled if row["municipality"] == held_out]
```

`agreeing_features(labeled)` (líneas 39–51) calcula la diferencia de medias entre localidades con daño (`1`) y sin daño (`0`) **tanto en Celaya como en Irapuato** y retiene solo las variables cuyo signo coincide en ambos municipios.

- **Por qué es fuga de información:** El conjunto de prueba (`held_out`) participa con sus etiquetas reales `y_test` en la selección de variables antes de la partición. El propio `engine/services/ml_info.py:62` reconoce esta limitación (*"Esa selección miró la etiqueta de los dos municipios, así que la prueba no es ciega respecto de qué variables entran"*).
- **Impacto:** La selección deja de ser ciega y sesga la evaluación; la dirección y magnitud del sesgo de las métricas no están demostradas. En Celaya, 2/8 es precisión y 2/18 es exhaustividad; tienen denominadores distintos. Que aun con esta fuga la precisión sea `25.0 %` (Celaya) y `5.8 %` (Irapuato) refuerza que las variables disponibles no separan adecuadamente la clase minoritaria.
- **Aspecto correcto a conservar:** La estandarización `_standardize(x_train, x_test)` (líneas 104–118) sí calcula media y desviación estándar únicamente sobre `train` y las aplica a `test`, y la exclusión de otras etiquetas de 2014 (`riesgo_sequia_2014`, `riesgo_helada_2014`, etc.) evita fuga directa entre etiquetas del mismo levantamiento.

### 5.2 Corrección metodológica propuesta para M2

1. **Partición antes de cualquier inspección de etiquetas:** Separar primero por municipio o por bloques espaciales/grupos (`GroupKFold` / leave-one-municipality-out).
2. **Pipeline encapsulado por partición:** Toda selección de variables, imputación (si aplica, nunca rellenando la etiqueta objetivo), escalado y ajuste de hiperparámetros debe ejecutarse **exclusivamente sobre `train`** en cada fold.
3. **Respeto temporal:** No usar variables posteriores al evento objetivo (p. ej. censo 2020 para explicar daño 2014) salvo que se documente explícitamente como análisis descriptivo retrospectivo y no como predicción.
4. **Evaluación honesta ante desbalance (36 positivos):** Reportar matriz de confusión completa (`TP`, `FP`, `TN`, `FN`), precisión, recall, F1, PR-AUC y tamaño por clase, comparando siempre contra una línea base simple (clase mayoritaria y/o regla de distancia única).

---

## 6. Fuentes, campos necesarios y contrato de datos (coordinación con Andrés)

### 6.1 Por qué el alcance académico actual no basta para ML

El alcance académico vigente de Consulta Territorial (dataset T02 en `docs/semana-1/`) contiene **20 localidades de Celaya** y **3 indicadores ITER 2020** (`POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`). Con 20 observaciones, un solo municipio y ninguna variable objetivo oficial de inundación ni variables hidrográficas/topográficas validadas, **no es posible entrenar ni validar un modelo de ML**.

### 6.2 Fuentes y campos requeridos para evaluar M2

| Grupo | Qué se necesita | Estado actual | Acción requerida (coordinación con A1/A2) |
|---|---|---|---|
| **Etiqueta objetivo** | Registro oficial de afectaciones/inundaciones con definición clara, año, unidad territorial (`CVEGEO` 9 dígitos) y licencia comprobable. | **Pendiente** (`riesgo_inundacion_2014` en ATLAS tiene procedencia parcial y sin URL/licencia verificada). | Confirmar en A1 si existe fuente oficial descargable (p. ej. CENAPRED / Atlas Nacional de Riesgos / INEGI) o marcar como no disponible. |
| **Cobertura geográfica y clave** | Catálogo oficial de localidades con `CVEGEO` (texto 9 dígitos), municipio y coordenadas con CRS documentado. | **Parcial** (T02 cubre 20 localidades de Celaya; para ML se requiere cobertura multimunicipal o suficientes localidades etiquetadas). | Acordar con Andrés el universo de localidades y conservar `CVEGEO` como texto de 9 dígitos. |
| **Variables topográficas e hidrográficas** | Elevación/pendiente (DEM con resolución y datum), distancia a ríos/arroyos/canales/cuerpos de agua con geometría y fecha verificables. | **Pendiente** (en ATLAS: `dem`, `slope`, `roughness`, `modern_flood_surface` están en `PENDING`; distancias sin script original). | Definir en A1 qué capas oficiales (p. ej. CEM de INEGI, Red Hidrográfica INEGI) tienen fuente y licencia verificables. |
| **Variables censales/contexto** | Conteos poblacionales/vivienda (ITER) con periodo coherente con la etiqueta. | **Parcial** (ITER 2020 disponible, pero posterior a una etiqueta 2014). | Documentar desfase temporal si se usa ITER 2020 o buscar ITER 2010 para eventos de 2014. |

### 6.3 Contrato mínimo de intercambio propuesto (A1/A2 → M2)

Para que M2 consuma un lote preparado por A1/A2 sin acoplarse a infraestructura en la nube:

- **Manifiesto del lote (`metadata.json`):** identificador de fuente, URL oficial, fecha de obtención, SHA-256, periodo, licencia/condiciones, versión y CRS declarado.
- **Tabla tabular (`CSV` UTF-8):** clave `cvegeo` (texto de 9 dígitos con ceros iniciales), `cve_mun` (texto de 5 dígitos), variables numéricas con unidades explícitas y faltantes como vacío (nunca `0`), y columna objetivo con valores `0`/`1`/vacío claramente definidos.
- **Regla de no invención:** ningún registro, coordenada o etiqueta faltante se rellena artificialmente.

---

## 7. Criterios para continuar o detener el experimento (Go / No-Go para M2)

El experimento **debe detenerse en fase de diagnóstico (sin entrenar modelo de producción y sin avanzar a M3)** si ocurre cualquiera de las siguientes condiciones:

1. **Sin etiqueta verificable:** No se localiza una fuente oficial y con licencia clara para la variable objetivo (o persiste procedencia desconocida como en `riesgo_inundacion_2014`).
2. **Insuficiencia muestral:** El conjunto verificable no reúne suficientes casos positivos y al menos dos grupos/municipios comparables para validación sin fuga.
3. **Fuga inevitable o incoherencia temporal grave:** No es posible separar entrenamiento y prueba sin fuga espacial/temporal, o las variables disponibles carecen de relación temporal válida con el evento.
4. **Sin mejora demostrable sobre baseline:** En validación estricta sin fuga, el modelo no supera de forma clara y estable a la línea base simple o mantiene tasas de falsos positivos inaceptables (como el `5.8 %` de precisión observado en Irapuato).

En cualquiera de esos escenarios, **dejar el módulo como `experimental / no apto para decisiones` y documentar la carencia es un resultado válido y suficiente para M2**, manteniendo el sistema académico completamente operativo sin ML.
