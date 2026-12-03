"""Valida docs/contratos/openapi-v1.yaml y lo concilia con el backend real.

Uso, desde la raíz del repositorio (ver docs/base/VERIFICACION.md):
    python -m pip install -r backend/requirements-dev.txt
    python -I scripts/verificar_contrato.py

Comprueba que el YAML sea OpenAPI válido y que cada operación marcada `implementada` o
`scaffold` coincida con `app.openapi()` en: existencia y método, parámetros, códigos de
respuesta y propiedades del esquema de cada respuesta. También exige que ninguna ruta real quede
sin documentar, que las rutas `propuesta` no existan en el backend y que los esquemas de
localidad y fuente tengan las mismas propiedades que los modelos Pydantic (las adiciones
declaradas en `x-adiciones-propuestas` se aceptan y se informan). No certifica lo propuesto.
"""
import sys
from pathlib import Path

import yaml
from openapi_spec_validator import validate

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))

from app.main import app  # noqa: E402
from app.schemas import FuenteRead, LocalidadRead, ObservacionRead  # noqa: E402

PREFIJO = "/api/v1"
METODOS = {"get", "post", "put", "patch", "delete"}
ESTADOS = {"implementada", "scaffold", "propuesta"}
errores: list[str] = []

spec = yaml.safe_load((RAIZ / "docs/contratos/openapi-v1.yaml").read_text(encoding="utf-8"))
validate(spec)
real = app.openapi()


def resolver(doc: dict, nodo: dict) -> dict:
    while "$ref" in nodo:
        destino = doc
        for parte in nodo["$ref"].lstrip("#/").split("/"):
            destino = destino[parte]
        nodo = destino
    return nodo


def propiedades(doc: dict, respuesta: dict) -> set[str] | None:
    contenido = resolver(doc, respuesta).get("content", {}).get("application/json")
    if not contenido:
        return None
    return _props(doc, contenido["schema"])


def _props(doc: dict, esquema: dict) -> set[str]:
    """Propiedades de un esquema, incluidas las compuestas con allOf."""
    esquema = resolver(doc, esquema)
    props = set(esquema.get("properties", {}))
    for parte in esquema.get("allOf", []):
        props |= _props(doc, parte)
    return props


def parametros(doc: dict, op: dict) -> set[tuple[str, str]]:
    return {(p["in"], p["name"]) for p in (resolver(doc, x) for x in op.get("parameters", []))}


documentadas = {}
for ruta, ops in spec["paths"].items():
    for metodo, op in ops.items():
        if metodo not in METODOS:
            continue
        estado = op.get("x-implementacion")
        if estado not in ESTADOS:
            errores.append(f"{metodo.upper()} {ruta}: x-implementacion inválido ({estado!r})")
        # los parámetros declarados a nivel de ruta aplican a cada operación
        op = {**op, "parameters": list(ops.get("parameters", [])) + list(op.get("parameters", []))}
        documentadas[(metodo, ruta)] = (estado, op)

reales = {
    (metodo, ruta[len(PREFIJO):]): op
    for ruta, ops in real["paths"].items()
    if ruta.startswith(PREFIJO)
    for metodo, op in ops.items()
}
for clave in reales.keys() - documentadas.keys():
    errores.append(f"ruta real sin documentar: {clave[0].upper()} {clave[1]}")

for (metodo, ruta), (estado, op) in sorted(documentadas.items()):
    nombre = f"{metodo.upper()} {ruta}"
    if estado == "propuesta":
        if (metodo, ruta) in reales:
            errores.append(f"{nombre}: marcada propuesta pero existe en el backend")
        continue
    if (metodo, ruta) not in reales:
        errores.append(f"{nombre}: marcada {estado} pero no existe en el backend")
        continue
    r = reales[(metodo, ruta)]
    if parametros(spec, op) != parametros(real, r):
        errores.append(f"{nombre}: parámetros distintos. contrato={parametros(spec, op)} backend={parametros(real, r)}")
    if set(op["responses"]) != set(r["responses"]):
        errores.append(f"{nombre}: códigos distintos. contrato={sorted(op['responses'])} backend={sorted(r['responses'])}")
    for codigo in set(op["responses"]) & set(r["responses"]):
        p_doc, p_real = propiedades(spec, op["responses"][codigo]), propiedades(real, r["responses"][codigo])
        if p_doc != p_real:
            errores.append(f"{nombre} {codigo}: propiedades distintas. contrato={p_doc} backend={p_real}")
    alias = op.get("x-alias-raiz")
    if alias and (metodo, alias) not in {(m, p) for p, o in real["paths"].items() for m in o}:
        errores.append(f"{nombre}: el alias raíz {alias} no existe en el backend")

# Esquemas compartidos con Pydantic: mismas propiedades salvo adiciones declaradas.
esquemas = spec["components"]["schemas"]
for nombre, modelo in {"Localidad": LocalidadRead, "Fuente": FuenteRead, "Observacion": ObservacionRead}.items():
    doc = set(esquemas[nombre]["properties"])
    pyd = set(modelo.model_json_schema()["properties"])
    extra = set(esquemas[nombre].get("x-adiciones-propuestas", []))
    if doc - extra != pyd:
        errores.append(f"esquema {nombre}: contrato={sorted(doc)} pydantic={sorted(pyd)} adiciones={sorted(extra)}")
    if extra:
        print(f"Aviso: {nombre} añade {sorted(extra)} respecto de Pydantic (propuesto, no implementado).")

if errores:
    sys.exit("Contrato inconsistente:\n  - " + "\n  - ".join(errores))
conteo = {e: sum(1 for est, _ in documentadas.values() if est == e) for e in sorted(ESTADOS)}
print(f"OpenAPI {spec['openapi']} válido; coincide con el backend (métodos, parámetros, códigos, propiedades). Operaciones: {conteo}.")
