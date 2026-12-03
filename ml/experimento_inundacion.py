"""Experimento reproducible M2: clasificación histórica de daño por inundación.

Módulo aislado para evaluación experimental (ampliación ML, fuera del alcance
obligatorio de la primera versión académica). No usa servicios externos, no
publica predicciones y no convierte scores en probabilidad real de riesgo.

Principios metodológicos (derivados de docs/ml/AUDITORIA-ML-M1.md):
1. Partición estricta por municipio (leave-one-municipality-out).
2. Cero fuga de información: selección de variables, imputación de features
   (mediana) y estandarización se ajustan EXCLUSIVAMENTE sobre el conjunto de
   entrenamiento de cada partición.
3. Nunca se imputan etiquetas objetivo faltantes (solo se usan filas con 0 o 1).
4. Comparación explícita contra línea base (clase mayoritaria).
5. Reporte completo: matriz de confusión (TP, FP, TN, FN), precisión,
   exhaustividad (recall), F1 y tamaño por clase, más SHA-256 del CSV de entrada.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VERSION_CODIGO = "m2-historical-flood-v1-noleak"


def calcular_sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


def cargar_filas_etiquetadas(
    ruta: Path,
    col_municipio: str,
    col_objetivo: str,
) -> tuple[list[dict[str, str]], dict[str, int]]:
    """Lee el CSV y separa filas etiquetadas (0/1) de faltantes sin rellenar."""
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))

    etiquetadas: list[dict[str, str]] = []
    sin_dato = 0
    for fila in filas:
        val = (fila.get(col_objetivo) or "").strip()
        mun = (fila.get(col_municipio) or "").strip()
        if not mun:
            continue
        if val in ("0", "1"):
            etiquetadas.append(fila)
        else:
            sin_dato += 1

    resumen = {
        "total_filas": len(filas),
        "etiquetadas": len(etiquetadas),
        "sin_dato_objetivo": sin_dato,
        "positivos": sum(1 for r in etiquetadas if r[col_objetivo].strip() == "1"),
        "negativos": sum(1 for r in etiquetadas if r[col_objetivo].strip() == "0"),
    }
    return etiquetadas, resumen


def _parse_float(valor: str | None) -> float | None:
    if valor is None:
        return None
    texto = valor.strip()
    if not texto:
        return None
    try:
        num = float(texto)
    except ValueError:
        return None
    return num if math.isfinite(num) else None


def _mediana(valores: list[float]) -> float:
    ordenados = sorted(valores)
    n = len(ordenados)
    mitad = n // 2
    if n % 2 == 1:
        return ordenados[mitad]
    return (ordenados[mitad - 1] + ordenados[mitad]) / 2.0


def _ajustar_preprocesamiento(
    filas_train: list[dict[str, str]],
    columnas_candidatas: list[str],
) -> tuple[list[str], dict[str, float], list[float], list[float]]:
    """Ajusta selección de columnas válidas, medianas y escalado SOLO en train."""
    seleccionadas: list[str] = []
    medianas: dict[str, float] = {}
    medias: list[float] = []
    desviaciones: list[float] = []

    for col in columnas_candidatas:
        valores = [v for r in filas_train if (v := _parse_float(r.get(col))) is not None]
        if not valores:
            continue
        med = _mediana(valores)
        imputados = [
            v if (v := _parse_float(r.get(col))) is not None else med
            for r in filas_train
        ]
        mu = sum(imputados) / len(imputados)
        var = sum((x - mu) ** 2 for x in imputados) / len(imputados)
        sigma = math.sqrt(var)
        if sigma == 0.0:
            # Descarta variables constantes en train (sin varianza)
            continue
        seleccionadas.append(col)
        medianas[col] = med
        medias.append(mu)
        desviaciones.append(sigma)

    return seleccionadas, medianas, medias, desviaciones


def _transformar(
    filas: list[dict[str, str]],
    columnas: list[str],
    medianas: dict[str, float],
    medias: list[float],
    desviaciones: list[float],
    col_objetivo: str,
) -> tuple[list[list[float]], list[int]]:
    x: list[list[float]] = []
    y: list[int] = []
    for fila in filas:
        vector = []
        for idx, col in enumerate(columnas):
            val = _parse_float(fila.get(col))
            if val is None:
                val = medianas[col]
            vector.append((val - medias[idx]) / desviaciones[idx])
        x.append(vector)
        y.append(int(fila[col_objetivo].strip()))
    return x, y


def _predecir_prob(beta: list[float], x: list[list[float]]) -> list[float]:
    probs: list[float] = []
    for fila in x:
        z = beta[0] + sum(c * v for c, v in zip(beta[1:], fila))
        z = max(-30.0, min(30.0, z))
        probs.append(1.0 / (1.0 + math.exp(-z)))
    return probs


def _resolver_sistema(matriz: list[list[float]], vector: list[float]) -> list[float]:
    n = len(vector)
    aug = [fila[:] + [vector[i]] for i, fila in enumerate(matriz)]
    for col in range(n):
        pivote = max(range(col, n), key=lambda r: abs(aug[r][col]))
        aug[col], aug[pivote] = aug[pivote], aug[col]
        divisor = aug[col][col]
        if abs(divisor) < 1e-12:
            divisor = 1e-12
        for j in range(col, n + 1):
            aug[col][j] /= divisor
        for r in range(n):
            if r == col:
                continue
            factor = aug[r][col]
            for j in range(col, n + 1):
                aug[r][j] -= factor * aug[col][j]
    return [fila[n] for fila in aug]


def _entrenar_logistica_l2(
    x: list[list[float]],
    y: list[int],
    l2: float = 1.0,
    max_iter: int = 100,
) -> list[float]:
    """Regresión logística L2 con pesos balanceados por clase (Newton-Raphson)."""
    n = len(y)
    d = len(x[0])
    pos = max(sum(y), 1)
    neg = max(n - pos, 1)
    pesos = [n / (2.0 * pos) if label == 1 else n / (2.0 * neg) for label in y]
    beta = [0.0] * (d + 1)

    for _ in range(max_iter):
        probs = _predecir_prob(beta, x)
        hess = [[0.0] * (d + 1) for _ in range(d + 1)]
        grad = [0.0] * (d + 1)
        for j in range(1, d + 1):
            hess[j][j] = l2
            grad[j] = l2 * beta[j]
        for fila, label, w, p in zip(x, y, pesos, probs):
            diseño = [1.0, *fila]
            residuo = w * (p - label)
            curv = max(w * p * (1.0 - p), 1e-8)
            for i, vi in enumerate(diseño):
                grad[i] += vi * residuo
                for j, vj in enumerate(diseño):
                    hess[i][j] += vi * curv * vj
        paso = _resolver_sistema(hess, grad)
        beta = [b - delta for b, delta in zip(beta, paso)]
        if max(abs(delta) for delta in paso) < 1e-9:
            break
    return beta


def _metricas_binarias(y_real: list[int], y_pred: list[int]) -> dict[str, Any]:
    tp = sum(1 for r, p in zip(y_real, y_pred) if r == 1 and p == 1)
    fp = sum(1 for r, p in zip(y_real, y_pred) if r == 0 and p == 1)
    tn = sum(1 for r, p in zip(y_real, y_pred) if r == 0 and p == 0)
    fn = sum(1 for r, p in zip(y_real, y_pred) if r == 1 and p == 0)
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return {
        "matriz_confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "positivos_reales": tp + fn,
        "negativos_reales": tn + fp,
    }


def ejecutar_experimento(
    ruta_csv: Path,
    col_municipio: str,
    col_objetivo: str,
    columnas_features: list[str],
    l2: float = 1.0,
) -> dict[str, Any]:
    etiquetadas, resumen = cargar_filas_etiquetadas(ruta_csv, col_municipio, col_objetivo)
    municipios = sorted({r[col_municipio].strip() for r in etiquetadas})
    if len(municipios) < 2:
        raise ValueError(
            f"Se requieren al menos 2 municipios etiquetados para validación sin fuga; encontrados: {municipios}"
        )

    resultados_fold: list[dict[str, Any]] = []
    for mun_prueba in municipios:
        train = [r for r in etiquetadas if r[col_municipio].strip() != mun_prueba]
        test = [r for r in etiquetadas if r[col_municipio].strip() == mun_prueba]

        cols_usadas, medianas, medias, desviaciones = _ajustar_preprocesamiento(
            train, columnas_features
        )
        if not cols_usadas:
            raise ValueError(f"Sin variables con varianza válida en entrenamiento para fold {mun_prueba}")

        x_train, y_train = _transformar(
            train, cols_usadas, medianas, medias, desviaciones, col_objetivo
        )
        x_test, y_test = _transformar(
            test, cols_usadas, medianas, medias, desviaciones, col_objetivo
        )

        # Baseline: clase mayoritaria observada en train
        clase_mayoritaria = 1 if sum(y_train) > (len(y_train) / 2.0) else 0
        pred_baseline = [clase_mayoritaria] * len(y_test)
        metricas_base = _metricas_binarias(y_test, pred_baseline)

        # Modelo: regresión logística L2 ponderada
        beta = _entrenar_logistica_l2(x_train, y_train, l2=l2)
        pred_modelo = [1 if p >= 0.5 else 0 for p in _predecir_prob(beta, x_test)]
        metricas_mod = _metricas_binarias(y_test, pred_modelo)

        resultados_fold.append(
            {
                "municipio_prueba": mun_prueba,
                "n_train": len(train),
                "n_test": len(test),
                "features_usadas_en_fold": cols_usadas,
                "baseline_clase_mayoritaria": metricas_base,
                "regresion_logistica_l2": metricas_mod,
            }
        )

    # Criterio conservador: se declara experimental/no apto por omisión salvo revisión explícita
    return {
        "version_codigo": VERSION_CODIGO,
        "fecha_utc": datetime.now(timezone.utc).isoformat(),
        "archivo_entrada": str(ruta_csv),
        "sha256_entrada": calcular_sha256(ruta_csv),
        "estrategia_validacion": "leave-one-municipality-out (preprocesamiento y selección estrictos en train)",
        "resumen_datos": resumen,
        "municipios_evaluados": municipios,
        "folds": resultados_fold,
        "estado_recomendado": "experimental_no_apto_para_decisiones",
        "advertencia": (
            "Experimento histórico. No representa riesgo actual ni dictamen de construcción. "
            "No convertir el score en probabilidad real de daño."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ejecuta validación leave-one-municipality-out sin fuga de información (M2)."
    )
    parser.add_argument("--csv", required=True, type=Path, help="Ruta al CSV real validado (UTF-8).")
    parser.add_argument("--col-municipio", default="cve_mun", help="Columna de municipio.")
    parser.add_argument("--col-objetivo", default="riesgo_inundacion_2014", help="Columna objetivo (0/1/vacío).")
    parser.add_argument(
        "--features",
        required=True,
        nargs="+",
        help="Lista de columnas numéricas candidatas.",
    )
    parser.add_argument("--l2", type=float, default=1.0, help="Fuerza de regularización L2.")
    parser.add_argument("--salida", type=Path, default=None, help="Archivo JSON opcional para guardar el informe.")
    args = parser.parse_args()

    informe = ejecutar_experimento(
        ruta_csv=args.csv,
        col_municipio=args.col_municipio,
        col_objetivo=args.col_objetivo,
        columnas_features=args.features,
        l2=args.l2,
    )
    texto = json.dumps(informe, ensure_ascii=False, indent=2)
    if args.salida:
        args.salida.write_text(texto + "\n", encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
