"""Pruebas automáticas con fixtures ficticios para el experimento M2.

Verifican el comportamiento del código en una máquina limpia sin requerir
descargar los archivos oficiales de INEGI. Los resultados reales del
experimento se documentan por separado en docs/ml/INFORME-EXPERIMENTO-M2.md.
"""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from ml.experimento_inundacion import (
    cargar_filas_etiquetadas,
    ejecutar_experimento,
)


def _escribir_csv(ruta: Path, filas: list[dict[str, str]]) -> Path:
    with ruta.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    return ruta


def _fixture_dos_municipios() -> list[dict[str, str]]:
    """Dataset ficticio pequeño (2 municipios, con faltantes y clase minoritaria)."""
    return [
        {"cvegeo": "110070001", "cve_mun": "11007", "altitud_m": "1750", "pobtot": "100", "riesgo_inundacion_2014": "1"},
        {"cvegeo": "110070002", "cve_mun": "11007", "altitud_m": "1755", "pobtot": "120", "riesgo_inundacion_2014": "1"},
        {"cvegeo": "110070003", "cve_mun": "11007", "altitud_m": "1820", "pobtot": "300", "riesgo_inundacion_2014": "0"},
        {"cvegeo": "110070004", "cve_mun": "11007", "altitud_m": "1830", "pobtot": "", "riesgo_inundacion_2014": "0"},
        {"cvegeo": "110070005", "cve_mun": "11007", "altitud_m": "1840", "pobtot": "400", "riesgo_inundacion_2014": "0"},
        {"cvegeo": "110070006", "cve_mun": "11007", "altitud_m": "1810", "pobtot": "250", "riesgo_inundacion_2014": ""},
        {"cvegeo": "110170001", "cve_mun": "11017", "altitud_m": "1730", "pobtot": "90", "riesgo_inundacion_2014": "1"},
        {"cvegeo": "110170002", "cve_mun": "11017", "altitud_m": "1735", "pobtot": "110", "riesgo_inundacion_2014": "1"},
        {"cvegeo": "110170003", "cve_mun": "11017", "altitud_m": "1800", "pobtot": "350", "riesgo_inundacion_2014": "0"},
        {"cvegeo": "110170004", "cve_mun": "11017", "altitud_m": "1815", "pobtot": "380", "riesgo_inundacion_2014": "0"},
        {"cvegeo": "110170005", "cve_mun": "11017", "altitud_m": "1825", "pobtot": "420", "riesgo_inundacion_2014": "0"},
    ]


class TestExperimentoInundacionM2(unittest.TestCase):
    def test_no_rellena_etiquetas_faltantes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = _escribir_csv(Path(tmp) / "datos.csv", _fixture_dos_municipios())
            etiquetadas, resumen = cargar_filas_etiquetadas(
                csv_path, "cve_mun", "riesgo_inundacion_2014"
            )
            self.assertEqual(resumen["total_filas"], 11)
            self.assertEqual(resumen["etiquetadas"], 10)
            self.assertEqual(resumen["sin_dato_objetivo"], 1)
            self.assertEqual(resumen["positivos"], 4)
            self.assertEqual(resumen["negativos"], 6)
            self.assertEqual(len(etiquetadas), 10)

    def test_rechaza_menos_de_dos_municipios(self) -> None:
        solo_uno = [r for r in _fixture_dos_municipios() if r["cve_mun"] == "11007"]
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = _escribir_csv(Path(tmp) / "uno.csv", solo_uno)
            with self.assertRaises(ValueError):
                ejecutar_experimento(
                    csv_path, "cve_mun", "riesgo_inundacion_2014", ["altitud_m", "pobtot"]
                )

    def test_validacion_por_municipio_y_matriz_confusion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = _escribir_csv(Path(tmp) / "datos.csv", _fixture_dos_municipios())
            informe = ejecutar_experimento(
                csv_path, "cve_mun", "riesgo_inundacion_2014", ["altitud_m", "pobtot"]
            )
            self.assertEqual(informe["municipios_evaluados"], ["11007", "11017"])
            self.assertEqual(informe["estado_recomendado"], "experimental_no_apto_para_decisiones")
            self.assertEqual(len(informe["sha256_entrada"]), 64)
            self.assertEqual(len(informe["folds"]), 2)

            for fold in informe["folds"]:
                self.assertEqual(fold["n_train"], 5)
                self.assertEqual(fold["n_test"], 5)
                cm_base = fold["baseline_clase_mayoritaria"]["matriz_confusion"]
                self.assertEqual(cm_base["tp"] + cm_base["fp"] + cm_base["tn"] + cm_base["fn"], 5)
                cm_mod = fold["regresion_logistica_l2"]["matriz_confusion"]
                self.assertEqual(cm_mod["tp"] + cm_mod["fp"] + cm_mod["tn"] + cm_mod["fn"], 5)

    def test_sin_fuga_en_seleccion_de_variables_constantes(self) -> None:
        """Una columna constante en train debe descartarse aunque varíe en test."""
        filas = _fixture_dos_municipios()
        for r in filas:
            # Constante en 11007, variable en 11017
            r["solo_varia_en_11017"] = "5" if r["cve_mun"] == "11007" else r["altitud_m"]
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = _escribir_csv(Path(tmp) / "fuga.csv", filas)
            informe = ejecutar_experimento(
                csv_path,
                "cve_mun",
                "riesgo_inundacion_2014",
                ["altitud_m", "solo_varia_en_11017"],
            )
            fold_11017 = next(f for f in informe["folds"] if f["municipio_prueba"] == "11017")
            # Cuando 11017 es prueba, train es 11007 donde la columna es constante -> debe excluirse
            self.assertNotIn("solo_varia_en_11017", fold_11017["features_usadas_en_fold"])


    def test_rechaza_entradas_adversas(self) -> None:
        for campo, valor in [("cvegeo", "11007000x"), ("cve_mun", "11017"), ("riesgo_inundacion_2014", "2"), ("altitud_m", "NaN"), ("altitud_m", "texto"), ("altitud_m", "1e308")]:
            with self.subTest(campo=campo, valor=valor), tempfile.TemporaryDirectory() as tmp:
                filas = _fixture_dos_municipios()
                filas[0][campo] = valor
                ruta = _escribir_csv(Path(tmp) / "entrada.csv", filas)
                with self.assertRaises(ValueError):
                    ejecutar_experimento(ruta, "cve_mun", "riesgo_inundacion_2014", ["altitud_m"])

    def test_rechaza_clave_duplicada_y_columna_ausente(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            filas = _fixture_dos_municipios()
            filas.append(filas[0].copy())
            ruta = _escribir_csv(Path(tmp) / "entrada.csv", filas)
            with self.assertRaises(ValueError):
                ejecutar_experimento(ruta, "cve_mun", "riesgo_inundacion_2014", ["altitud_m"])
            with self.assertRaises(ValueError):
                ejecutar_experimento(ruta, "cve_mun", "riesgo_inundacion_2014", ["no_existe"])

    def test_no_sobrescribe_entrada_ni_salida_existente(self) -> None:
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            ruta = _escribir_csv(Path(tmp) / "entrada.csv", _fixture_dos_municipios())
            original = ruta.read_bytes()
            resultado = subprocess.run([sys.executable, "ml/experimento_inundacion.py", "--csv", str(ruta), "--features", "altitud_m", "--salida", str(ruta)], capture_output=True)
            self.assertNotEqual(resultado.returncode, 0)
            self.assertEqual(ruta.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
