#!/usr/bin/env python3
"""Contrasta indicadores y fuentes cargados contra el diccionario y metadatos oficiales del ZIP ITER.

Uso (desde la raíz; el ZIP se descarga aparte y no se versiona):
    python3 -I scripts/datos/verificar_diccionario_iter.py /ruta/iter_11_cpv2020_csv.zip

Comprueba, con texto literal: descripción (columna «Indicador») y universo (columna «Descripción») de
POBTOT, VIVPAR_HAB y VPH_C_ELEC; título, fecha `modified` y «Cuarta edición» del ZIP; y el SHA-256
documentado. Imprime el localizador (miembro del ZIP y número de fila del diccionario). Sale con 1 si algo difiere.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "backend"))

from app.services.carga_dataset import EDICION, FUENTES, INDICADORES  # noqa: E402

SHA256_DOCUMENTADO = "d8e060db9a11d7cdf78a761bfd7732c8b7643d592b0a885919baef7a7de2179c"


def miembro(zf: zipfile.ZipFile, sufijo: str) -> str:
    candidatos = [n for n in zf.namelist() if n.endswith(sufijo)]
    if len(candidatos) != 1:
        raise ValueError(f"El ZIP no contiene un único miembro *{sufijo}.")
    return candidatos[0]


def verificar(zip_path: Path) -> tuple[list[str], list[str]]:
    errores, info = [], []
    sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    info.append(f"SHA-256 del ZIP: {sha}")
    if sha != SHA256_DOCUMENTADO:
        errores.append(f"SHA-256 distinto del documentado ({SHA256_DOCUMENTADO}); el ZIP pudo cambiar")
    with zipfile.ZipFile(zip_path) as zf:
        m_dic = miembro(zf, "diccionario_datos_iter_11CSV20.csv")
        m_meta = miembro(zf, "metadatos_iter_11_cpv2020.txt")
        dic_txt = zf.read(m_dic).decode("utf-8-sig")
        meta = zf.read(m_meta).decode("utf-8-sig")
    info.append(f"Diccionario: {m_dic}")
    info.append(f"Metadatos: {m_meta}")
    filas = list(csv.reader(io.StringIO(dic_txt)))
    if not any("Cuarta edición" in ",".join(f) for f in filas[:6]):
        errores.append("el diccionario ya no declara «Cuarta edición»")
    por_mnemonico = {f[3]: f for f in filas if len(f) > 3}
    for clave, definicion in INDICADORES.items():
        fila = por_mnemonico.get(clave)
        if fila is None:
            errores.append(f"{clave}: no está en el diccionario")
            continue
        info.append(f"{clave}: Núm. {fila[0]} del diccionario, rangos {fila[4]}, longitud {fila[5]}")
        if fila[1] != definicion["descripcion"]:
            errores.append(f"{clave}: descripción distinta de la columna «Indicador»: {fila[1]!r}")
        if fila[2] != definicion["universo"]:
            errores.append(f"{clave}: universo distinto de la columna «Descripción»: {fila[2]!r}")
    lineas = {k.strip(): v.strip() for k, _, v in (l.partition(":") for l in meta.splitlines()) if v.strip()}
    if f"modified: 2022-05-19" not in meta or lineas.get("modified") != "2022-05-19":
        errores.append("metadatos: «modified» ya no es 2022-05-19")
    if "Principales resultados por localidad (ITER) del Censo de Población y Vivienda 2020" not in lineas.get("title", ""):
        errores.append("metadatos: título inesperado")
    if "2022-05-19" not in EDICION:
        errores.append("EDICION no cita la fecha de los metadatos")
    info.append(f"Metadatos: title={lineas.get('title')!r}, modified={lineas.get('modified')}, publisher={lineas.get('publisher')}")
    if lineas.get("publisher") and "INEGI" not in FUENTES["INEGI_CENSO_2020"]["institucion"]:
        errores.append("la institución de la fuente no coincide con el publisher")
    return errores, info


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("zip_iter", type=Path)
    args = ap.parse_args()
    errores, info = verificar(args.zip_iter)
    print("\n".join(info))
    if errores:
        print("DIFERENCIAS:\n  - " + "\n  - ".join(errores), file=sys.stderr)
        return 1
    print("OK: indicadores y fuentes coinciden con el diccionario y metadatos oficiales del ZIP.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
