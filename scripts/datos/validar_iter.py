#!/usr/bin/env python3
"""Contrasta el CSV TOPWEB y exporta coordenadas desde el ZIP oficial ITER."""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import zipfile
from pathlib import Path

INDICADORES = ("POBTOT", "VIVPAR_HAB", "VPH_C_ELEC")
UNIDADES = {"POBTOT": "persona", "VIVPAR_HAB": "vivienda", "VPH_C_ELEC": "vivienda"}
CODIGO_FUENTE = "INEGI_CENSO_2020"
COLUMNAS_OBSERVACIONES = {
    "clave_localidad", "nombre_localidad", "indicador", "periodo",
    "unidad", "valor", "estado", "fuente",
}


def cargar_iter(archivo_zip: Path) -> dict[str, dict[str, str]]:
    with zipfile.ZipFile(archivo_zip) as archivo:
        miembros = [
            nombre for nombre in archivo.namelist()
            if nombre.endswith("conjunto_de_datos_iter_11CSV20.csv")
        ]
        if len(miembros) != 1:
            raise ValueError("El ZIP no contiene un único CSV ITER Guanajuato esperado.")
        contenido = archivo.read(miembros[0]).decode("utf-8-sig")
    filas = csv.DictReader(io.StringIO(contenido))
    requeridas = {"ENTIDAD", "MUN", "LOC", "NOM_LOC", "LATITUD", "LONGITUD", *INDICADORES}
    if not requeridas.issubset(filas.fieldnames or []):
        raise ValueError("Al CSV ITER le faltan columnas requeridas.")
    return {
        fila["ENTIDAD"] + fila["MUN"] + fila["LOC"]: fila
        for fila in filas
        if fila["ENTIDAD"] == "11" and fila["MUN"] == "007"
        and fila["LOC"] not in ("000", "0000")
    }


def leer_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo))


def dms_a_decimal(coordenada: str) -> float:
    """Convierte la coordenada DMS publicada por ITER a grados decimales."""
    coincidencia = re.fullmatch(r"\s*(\d+)°(\d+)'([\d.]+)\"\s*([NSEOW])\s*", coordenada)
    if coincidencia is None:
        raise ValueError(f"Coordenada DMS ITER inesperada: {coordenada!r}")
    grados, minutos, segundos = coincidencia.groups()[:3]
    hemisferio = coincidencia.group(4)
    decimal = int(grados) + int(minutos) / 60 + float(segundos) / 3600
    return -decimal if hemisferio in ("S", "O", "W") else decimal


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip_iter", type=Path, help="ZIP oficial ITER Guanajuato 2020")
    parser.add_argument("--observaciones", type=Path, default=Path("docs/semana-1/catalogo-20-localidades.csv"))
    parser.add_argument("--coordenadas", type=Path, help="Escribe el catálogo de coordenadas extraído del ITER")
    args = parser.parse_args()

    oficial = cargar_iter(args.zip_iter)
    observaciones = leer_csv(args.observaciones)
    if not observaciones or not COLUMNAS_OBSERVACIONES.issubset(observaciones[0]):
        raise ValueError("El CSV de observaciones no tiene las ocho columnas acordadas.")
    localidades = {fila["clave_localidad"] for fila in observaciones}
    if len(observaciones) != 60 or len(localidades) != 20:
        raise ValueError(f"Se esperaban 60 observaciones y 20 localidades; hay {len(observaciones)} y {len(localidades)}.")
    if any(len(clave) != 9 or not clave.isdigit() or not clave.startswith("11007") for clave in localidades):
        raise ValueError("Hay CVEGEO inválida o fuera del municipio 11007.")
    claves = [(r["clave_localidad"], r["indicador"], r["periodo"]) for r in observaciones]
    if len(claves) != len(set(claves)):
        raise ValueError("Hay observaciones duplicadas por localidad, indicador y periodo.")

    errores: list[str] = []
    for fila in observaciones:
        clave = fila["clave_localidad"]
        referencia = oficial.get(clave)
        if referencia is None:
            errores.append(f"{clave}: clave no encontrada en ITER")
            continue
        if fila["periodo"] != "2020" or fila["indicador"] not in INDICADORES:
            errores.append(f"{clave}: periodo o indicador inesperado")
        elif fila["estado"] != "DISPONIBLE" or fila["valor"] != referencia[fila["indicador"]]:
            errores.append(f"{clave}/{fila['indicador']}: estado/valor no coincide ({fila['valor']} vs {referencia[fila['indicador']]})")
        if fila["indicador"] in UNIDADES and fila["unidad"] != UNIDADES[fila["indicador"]]:
            errores.append(f"{clave}/{fila['indicador']}: unidad inesperada ({fila['unidad']})")
        if fila["fuente"] != CODIGO_FUENTE:
            errores.append(f"{clave}: código de fuente inesperado ({fila['fuente']})")
        if fila["nombre_localidad"] != referencia["NOM_LOC"]:
            errores.append(f"{clave}: nombre no coincide ({fila['nombre_localidad']} vs {referencia['NOM_LOC']})")
        if not referencia["LATITUD"] or not referencia["LONGITUD"]:
            errores.append(f"{clave}: ITER no proporciona ambas coordenadas")
        else:
            try:
                latitud = dms_a_decimal(referencia["LATITUD"])
                longitud = dms_a_decimal(referencia["LONGITUD"])
                if not (-90 <= latitud <= 90 and -180 <= longitud <= 180):
                    errores.append(f"{clave}: coordenadas fuera de rango")
            except ValueError as error:
                errores.append(f"{clave}: {error}")

    if errores:
        print("\n".join(errores), file=sys.stderr)
        return 1

    if args.coordenadas:
        args.coordenadas.parent.mkdir(parents=True, exist_ok=True)
        with args.coordenadas.open("w", encoding="utf-8", newline="") as archivo:
            writer = csv.DictWriter(archivo, fieldnames=["clave_localidad", "nombre_localidad", "latitud", "longitud", "fuente"])
            writer.writeheader()
            for clave in sorted(localidades):
                fila = oficial[clave]
                writer.writerow({
                    "clave_localidad": clave,
                    "nombre_localidad": fila["NOM_LOC"],
                    "latitud": f"{dms_a_decimal(fila['LATITUD']):.7f}",
                    "longitud": f"{dms_a_decimal(fila['LONGITUD']):.7f}",
                    "fuente": "INEGI_ITER_2020_GUANAJUATO",
                })

    print(f"OK: {len(observaciones)} observaciones, {len(localidades)} localidades; valores y coordenadas coinciden con ITER 2020.")
    if args.coordenadas:
        print(f"Coordenadas exportadas a {args.coordenadas}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
