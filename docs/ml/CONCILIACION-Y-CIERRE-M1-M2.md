# Conciliación M1/M2 y propuesta de cierre (J1)

- **Alcance:** Ampliación experimental de investigación ML (fuera de los requisitos obligatorios de la primera versión académica).
- **Responsable:** Jesús Elguera Tovar
- **Base verificada:** `origin/main` en `1aa5f1a` (3 de diciembre de 2026)
- **Estado de decisión:** Propuesta documental para revisión y confirmación de Omar. La decisión formal de cierre de M2 y el cierre del PR #35 permanecen pendientes hasta su confirmación.

---

## 1. Conciliación de ramas, PR #35 y contenido integrado en `main`

Se compararon las ramas `research/ml-auditoria` (`9e92693`), `research/ml-experimento` (`2aa24a6`, origen del Draft PR #35) y el estado actual de `origin/main` (`1aa5f1a`).

### 1.1 Qué ya está incorporado en `main`

| Commit en `main` | Contenido incorporado | Estado |
|---|---|---|
| `9e92693` | `docs/ml/AUDITORIA-ML-M1.md` (entregable M1 original de `research/ml-auditoria`). | Integrado y vigente (con ajuste menor en `e7f8acc`). |
| `1ffdb17` | `ml/experimento_inundacion.py`, `tests/ml/test_experimento_inundacion.py`, `docs/ml/INFORME-EXPERIMENTO-M2.md` (entregable M2 original). | Integrado y posteriormente reforzado. |
| `e7f8acc` | Validación más estricta de entradas en `experimento_inundacion.py` y acotación de afirmaciones en auditoría. | Supera la versión inicial de `research/ml-experimento`. |
| `e9b5d8a` | `ml/cruce_cleu_iter.py`, `tests/ml/test_cruce_cleu_iter.py` y reproducción independiente del cruce CLEU/ITER en `INFORME-EXPERIMENTO-M2.md`. | Supera el cruce manual local previo. |
| `9edb2a1` | `scripts/contrastar_optimizador_ml.py` y validación numérica adicional (cota absoluta `10¹²`, contraste con `scikit-learn`). | Vigente en `main`. |

### 1.2 Diferencias entre `research/ml-experimento` (`2aa24a6`, PR #35) y `origin/main` (`1aa5f1a`)

Al ejecutar `git diff --stat origin/research/ml-experimento origin/main -- docs/ml/ ml/ tests/ml/`:
- **`docs/ml/AUDITORIA-ML-M1.md`:** 1 ajuste editorial ya en `main`.
- **`ml/experimento_inundacion.py` y `tests/ml/test_experimento_inundacion.py`:** `main` contiene todas las mejoras de validación de entradas, rechazo de sistemas singulares/no convergentes y pruebas adicionales (`+63/-13` y `+30` líneas).
- **`ml/cruce_cleu_iter.py` y `tests/ml/test_cruce_cleu_iter.py`:** existen únicamente en `main` (reproducen el cruce oficial de forma trazable).
- **`docs/ml/INFORME-EXPERIMENTO-M2.md`:** `main` incorpora la revisión independiente del 4 de diciembre de 2026 UTC, las contabilidades completas de cruce y la sección de auditoría adicional.

**Conclusión de conciliación:** **no existe contenido útil en `research/ml-experimento` (PR #35) que falte en `main`**. Volver a fusionar `research/ml-experimento` o el PR #35 sobreescribiría o entraría en conflicto con las mejoras ya integradas (`e7f8acc`, `e9b5d8a`, `9edb2a1`).

---

## 2. Veredicto vigente, métricas y límites

Se mantiene sin cambios el veredicto documentado en [INFORME-EXPERIMENTO-M2.md](INFORME-EXPERIMENTO-M2.md): **`experimental_no_apto_para_decisiones`**.

- **Línea base (clase mayoritaria ajustada solo en `train`):** predice siempre `0` (sin daño) → `TP = 0`, `F1 = 0.0000` en ambos municipios.
- **Regresión logística L2 ponderada (leave-one-municipality-out, sin fuga de información):**
  - **Celaya (`n_test = 228`, 18 positivos reales):** `TP = 0`, `FP = 4`, `TN = 206`, `FN = 18` → Precisión `0.0000`, Recall `0.0000`, F1 `0.0000`. No detecta ningún caso positivo y añade 4 falsos positivos.
  - **Irapuato (`n_test = 382`, 18 positivos reales):** `TP = 14`, `FP = 270`, `TN = 94`, `FN = 4` → Precisión `0.0493`, Recall `0.7778`, F1 `0.0927`. Marca el `74.35 %` de las localidades evaluadas (`284/382`) para capturar 14 positivos.
- **Límite operativo:** el modelo no mejora de forma útil la línea base y no debe publicarse como riesgo actual, susceptibilidad ni dictamen de construcción.

---

## 3. Trazabilidad de archivos, continuidad territorial y desfase temporal

### 3.1 Distinción entre CSV reproducido y archivo original ausente
- El CSV de cruce reproducido por `ml/cruce_cleu_iter.py` (ordenado por clave, UTF-8, LF) tiene SHA-256 `fcbcfcf4d1e394e03f1df3b9af489d79b10be890bd1dfda85dcc21891ddfe5e8`.
- El CSV temporal reportado en la ejecución inicial tenía SHA-256 `6cdee8bed34ad9c7fce86d869dd2ec6af6681ab525f49952f3c335f567f8977d` y no se conserva en el repositorio.
- **Regla de rigor:** un hash distinto **no demuestra por sí mismo equivalencia ni error de contenido** (puede deberse a orden de filas, codificación o formato); por tanto, la única referencia reproducible y verificada es el flujo oficial de `ml/cruce_cleu_iter.py` sobre el CSV directo de SCITEL (`resloc_11csv14.csv`, SHA-256 `24fcec7b2491de21b388114135a0cc2d0648f1fb9d54462f848f9b3be0684eb1`) y el ZIP ITER 2020 (`d8e060db9a11d7cdf78a761bfd7732c8b7643d592b0a885919baef7a7de2179c`). El ZIP `localidades_11_csv.zip` (`100893cc...`) no se verificó independientemente en SCITEL y no se toma como referencia única.

### 3.2 Incertidumbre de continuidad territorial (2014–2020)
- En el cruce exacto por clave de 9 dígitos se conservaron **610 localidades**, quedando sin contraparte **153 registros en CLEU** (de 763 en Celaya/Irapuato) y **145 en ITER** (de 755).
- Al comparar los nombres de localidad de las 610 claves coincidentes (ignorando mayúsculas y espacios extremos), se observaron **38 diferencias de nombre**.
- **Regla de rigor:** ni las 38 diferencias de nombre ni los registros sin contraparte **demuestran por sí mismos cambios territoriales** (pueden responder a variaciones ortográficas, renombres o diferencias de cobertura entre levantamientos), ni la coincidencia de clave en las 572 restantes garantiza continuidad territorial sin revisión histórica en A1.

### 3.3 Desfase temporal (2020 posterior a 2014)
- Las cuatro variables explicativas (`altitud_m`, `pobtot`, `vivpar_hab`, `vph_c_elec`) provienen de **ITER 2020**, mientras que `INUNDACION` en **CLEU 2014** recoge daños declarados en los **cuatro años previos a 2014**.
- Por ser variables posteriores al evento, el ejercicio es estrictamente **retrospectivo** y no admite interpretación como pronóstico prospectivo ni como amenaza actual.

---

## 4. Propuesta de cierre de M2, estado de M3 y recomendación sobre el PR #35

1. **Propuesta de cierre de M2:** dar por cerrado M2 con el veredicto **`experimental_no_apto_para_decisiones`**, sin buscar nuevas capas hidrográficas o topográficas como requisito de esta entrega académica.
2. **Estado propuesto para M3:** **no avanzar a integración de predicciones en Laravel ni en la interfaz pública**. La primera versión académica funciona por completo sin ML. Si Omar decidiera posteriormente mostrar un aviso informativo en Laravel, se limitaría a exponer el estado explícito `experimental_no_apto_para_decisiones` sin puntuaciones.
3. **Recomendación sobre el PR #35 (`research/ml-experimento`):** **cerrar el PR #35 sin fusionar**, dejando constancia de que su contenido fue integrado y superado en `main` mediante `1ffdb17`, `e7f8acc`, `e9b5d8a` y `9edb2a1`. *(Nota: no se cierra por iniciativa propia; queda a decisión y ejecución de Omar tras revisar este PR).*
