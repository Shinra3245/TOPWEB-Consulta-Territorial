"""El verificador contra diccionario oficial detecta discrepancias (ZIP sintético; el real se verifica a mano)."""

import importlib.util
import io
import zipfile
from pathlib import Path

from app.services.carga_dataset import EDICION, INDICADORES

RAIZ = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("ver_dic", RAIZ / "scripts/datos/verificar_diccionario_iter.py")
ver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ver)


def zip_sintetico(tmp_path, universos=None, modified="2022-05-19"):
    import csv

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["CENSO DE POBLACIÓN Y VIVIENDA 2020"]); w.writerow(["Relación de indicadores"]); w.writerow(["", "", "Cuarta edición"])
    w.writerow(["Núm.", "Indicador", "Descripción", "Mnemónico", "Rangos", "Longitud"])
    for n, (k, v) in enumerate(INDICADORES.items(), start=1):
        w.writerow([n, v["descripcion"], (universos or {}).get(k, v["universo"]), k, "0...999999999", 9])
    p = tmp_path / "iter.zip"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("iter_11_cpv2020/diccionario_datos/diccionario_datos_iter_11CSV20.csv", "﻿" + buf.getvalue())
        z.writestr("iter_11_cpv2020/metadatos/metadatos_iter_11_cpv2020.txt",
                   f"﻿title: Principales resultados por localidad (ITER) del Censo de Población y Vivienda 2020. Datos oportunos\r\n\r\nmodified: {modified}\r\npublisher: Instituto Nacional de Estadística y Geografía, INEGI\r\n")
    return p


def test_coincidente_solo_difiere_el_sha(tmp_path):
    errores, info = ver.verificar(zip_sintetico(tmp_path))
    assert len(errores) == 1 and errores[0].startswith("SHA-256 distinto")
    assert any("Núm. 2" in i for i in info)


def test_detecta_universo_alterado(tmp_path):
    errores, _ = ver.verificar(zip_sintetico(tmp_path, universos={"VPH_C_ELEC": "otro universo"}))
    assert any("VPH_C_ELEC: universo distinto" in e for e in errores)


def test_detecta_fecha_de_metadatos_distinta(tmp_path):
    errores, _ = ver.verificar(zip_sintetico(tmp_path, modified="2030-01-01"))
    assert any("modified" in e for e in errores)


def test_universos_vivpar_y_vph_distintos_y_sin_texto_pendiente():
    assert INDICADORES["VIVPAR_HAB"]["universo"] != INDICADORES["VPH_C_ELEC"]["universo"]
    assert "Excluye a las viviendas particulares sin información de ocupantes" in INDICADORES["VIVPAR_HAB"]["universo"]
    assert "Incluye a las viviendas particulares sin información de ocupantes" in INDICADORES["VPH_C_ELEC"]["universo"]
    assert all("pendiente" not in v["universo"].lower() for v in INDICADORES.values())
    assert "2022-05-19" in EDICION
