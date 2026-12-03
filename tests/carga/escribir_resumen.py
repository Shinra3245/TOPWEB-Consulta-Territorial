"""Escribe respaldo.json a partir de argumentos clave=valor (sin interpolar código; admite cualquier ruta o carácter).

Uso: python escribir_resumen.py <salida.json> <filas.csv> clave=valor ...
Los valores numéricos y booleanos (true/false) se convierten; el resto queda como texto.
"""
import json
import sys


def convertir(v: str):
    if v in ("true", "false"):
        return v == "true"
    for tipo in (int, float):
        try:
            return tipo(v)
        except ValueError:
            pass
    return v


def main(argv):
    salida, filas, *pares = argv
    datos = {}
    for p in pares:
        k, sep, v = p.partition("=")
        if not sep or not k:
            raise SystemExit("argumento inválido: se esperaba clave=valor")
        datos[k] = convertir(v)
    with open(filas, encoding="utf-8") as f:
        datos["filas"] = [linea.split(",") for linea in f.read().split()]
    with open(salida, "x", encoding="utf-8") as f:  # "x": nunca sobrescribe un archivo existente
        json.dump(datos, f, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1:])
