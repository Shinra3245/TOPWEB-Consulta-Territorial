"""T15: estructura de la colección Postman, ausencia de secretos, cobertura del OpenAPI y compuerta de escrituras."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[2]
DIR = RAIZ / "docs/postman"
COL = json.loads((DIR / "consulta-territorial.postman_collection.json").read_text(encoding="utf-8"))
ENT = json.loads((DIR / "consulta-territorial-local.postman_environment.json").read_text(encoding="utf-8"))
API = yaml.safe_load((RAIZ / "docs/contratos/openapi-v1.yaml").read_text(encoding="utf-8"))


def hojas(items):
    for it in items:
        yield from hojas(it["item"]) if "item" in it else [it]


def esperados(it):
    guion = "".join(l for e in it["event"] for l in e["script"]["exec"])
    return json.loads(re.search(r"pm\.expect\((\[[^\]]*\])\)", guion).group(1)), guion


def test_esquema_v21_y_variables():
    assert COL["info"]["schema"].endswith("/v2.1.0/collection.json")
    v = {x["key"]: x["value"] for x in COL["variable"]}
    assert v["permitir_escrituras"] == "false" and v["token_consulta"] == "" and v["token_administrador"] == ""
    assert v["base_url"].startswith("http://127.0.0.1")


def test_entorno_sin_secretos():
    vals = {x["key"]: x for x in ENT["values"]}
    for k in ("token_consulta", "token_administrador"):
        assert vals[k]["value"] == "" and vals[k]["type"] == "secret"
    assert vals["permitir_escrituras"]["value"] == "false"


def test_ningun_archivo_contiene_credenciales():
    texto = "".join(p.read_text(encoding="utf-8") for p in DIR.rglob("*") if p.is_file())
    assert not re.search(r"eyJ[A-Za-z0-9_-]{10,}\.", texto), "parece un JWT"
    assert not re.search(r"BEGIN [A-Z ]*PRIVATE KEY|postgres(ql)?://[^\s/]*:[^\s@]+@|AIza[0-9A-Za-z_-]{20,}", texto)


def test_cubre_todas_las_operaciones_del_openapi_con_rutas_y_metodos_reales():
    ops = {o["operationId"]: (m.upper(), p) for p, v in API["paths"].items() for m, o in v.items() if isinstance(o, dict) and "operationId" in o}
    vistas = set()
    for it in hojas(COL["item"]):
        met, ruta = it["request"]["method"], "/" + "/".join(it["request"]["url"]["path"])
        coincide = [op for op, (m, p) in ops.items() if m == met and re.fullmatch(re.sub(r"\{[^}]+\}", "[^/]+", p), re.sub(r"\{\{[^}]+\}\}", "x", ruta))]
        assert coincide, f"{met} {ruta} no existe en el OpenAPI"
        vistas.update(coincide)
    assert vistas == set(ops), sorted(set(ops) - vistas)


def test_toda_escritura_esta_protegida_o_espera_un_rechazo():
    for it in hojas(COL["item"]):
        if it["request"]["method"] not in ("POST", "PATCH", "DELETE"):
            continue
        cods, _ = esperados(it)
        protegida = any(e["listen"] == "prerequest" and "permitir_escrituras" in "".join(e["script"]["exec"]) for e in it["event"])
        assert protegida or all(400 <= c < 500 for c in cods), f"escritura sin compuerta: {it['name']}"


def test_sin_cuerpos_con_secretos_y_auth_por_variables():
    for it in hojas(COL["item"]):
        a = it["request"]["auth"]
        if a["type"] == "bearer":
            assert a["bearer"][0]["value"] in ("{{token_consulta}}", "{{token_administrador}}", "token-invalido-ficticio")


def test_los_csv_de_ejemplo_tienen_el_encabezado_de_ocho_columnas():
    for f in (DIR / "ejemplos").glob("*.csv"):
        assert f.read_text(encoding="utf-8").splitlines()[0] == "clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente"
    for it in hojas(COL["item"]):
        for p in it["request"].get("body", {}).get("formdata", []):
            if p["type"] == "file":
                assert (DIR / p["src"]).is_file()


def test_la_coleccion_versionada_coincide_con_el_generador():
    p = subprocess.run([sys.executable, "-I", str(RAIZ / "scripts/generar_postman.py"), "--comprobar"], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stdout


@pytest.mark.skipif(os.environ.get("TOPWEB_PRUEBAS_DOCKER") != "1", reason="usa Docker (PostgreSQL desechable); activar con TOPWEB_PRUEBAS_DOCKER=1")
def test_ejecucion_real_contra_api_local_con_tokens_simulados(tmp_path):
    p = subprocess.run([str(RAIZ / "tests/postman/ejecutar.sh"), str(tmp_path)], capture_output=True, text=True, timeout=300, env={**os.environ, "PY": sys.executable})
    assert p.returncode == 0, p.stdout[-800:]
    assert '"fallidas": []' in p.stdout and p.stdout.count('"fallidas": []') == 2
    assert "20,3,2,60" in p.stdout  # tras las escrituras ficticias y su limpieza, la base queda como estaba
