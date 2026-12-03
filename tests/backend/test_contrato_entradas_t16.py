"""T16: los cuerpos JSON de entrada del YAML coinciden con los de app.openapi() (propiedades y obligatorios) y Fuente entrada != respuesta."""
from pathlib import Path

import pytest
import yaml

from app.main import create_app

RAIZ = Path(__file__).resolve().parents[2]
YAML = yaml.safe_load((RAIZ / "docs/contratos/openapi-v1.yaml").read_text(encoding="utf-8"))
APP = create_app().openapi()


def _res(doc, s):
    while "$ref" in s:
        s = doc["components"]["schemas"][s["$ref"].split("/")[-1]]
    return s


def _cuerpos():
    for p, v in YAML["paths"].items():
        for m, o in v.items():
            if isinstance(o, dict) and "application/json" in o.get("requestBody", {}).get("content", {}):
                yield m, p, o["requestBody"]["content"]["application/json"]["schema"]


@pytest.mark.parametrize("m,p,esquema", list(_cuerpos()), ids=lambda x: x if isinstance(x, str) else "")
def test_cuerpo_de_entrada_coincide_con_app_openapi(m, p, esquema):
    y = _res(YAML, esquema)
    a = _res(APP, APP["paths"]["/api/v1" + p][m]["requestBody"]["content"]["application/json"]["schema"])
    assert set(y["properties"]) == set(a["properties"]), (m, p)
    assert set(y.get("required", [])) == set(a.get("required", [])), (m, p)


def test_fuente_entrada_exige_fecha_no_nula_y_la_respuesta_la_admite_nula():
    ent_y = _res(YAML, YAML["paths"]["/admin/fuentes"]["post"]["requestBody"]["content"]["application/json"]["schema"])
    ent_a = APP["components"]["schemas"]["FuenteEntrada"]
    assert "fecha_consulta" in ent_y["required"] and "fecha_consulta" in ent_a["required"]
    assert ent_y["properties"]["fecha_consulta"]["type"] == "string"  # sin null
    assert ent_a["properties"]["fecha_consulta"]["type"] == "string"
    resp_y = YAML["components"]["schemas"]["Fuente"]["properties"]["fecha_consulta"]["type"]
    resp_a = APP["components"]["schemas"]["FuenteRead"]["properties"]["fecha_consulta"]["anyOf"]
    assert "null" in resp_y and {"type": "null"} in resp_a  # la respuesta sí puede declararla nula
