"""Genera la colección Postman v2.1 y el entorno de plantilla a partir del OpenAPI real (docs/contratos/openapi-v1.yaml).

Uso: python -I scripts/generar_postman.py [--comprobar]   (--comprobar falla si los archivos versionados no coinciden con lo generado)
Las rutas, los métodos y la cobertura salen del OpenAPI; los cuerpos de ejemplo son FICTICIOS. Sin secretos: los tokens son variables vacías.
"""
import json
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
OPENAPI = RAIZ / "docs/contratos/openapi-v1.yaml"
SALIDA = RAIZ / "docs/postman"
COLECCION = SALIDA / "consulta-territorial.postman_collection.json"
ENTORNO = SALIDA / "consulta-territorial-local.postman_environment.json"
COLECCION_ESC = SALIDA / "consulta-territorial-ESCRITURAS-DESTRUCTIVAS.postman_collection.json"
ENTORNO_ESC = SALIDA / "consulta-territorial-ESCRITURAS-DESTRUCTIVAS.postman_environment.json"

COMPUERTA = (
    "// Escritura protegida: no se ejecuta salvo que permitir_escrituras sea \"true\" (solo contra una base DESECHABLE).\n"
    "if (pm.variables.get('permitir_escrituras') !== 'true') { pm.execution.skipRequest(); }"
)
LOC = {"clave_oficial": "110079003", "nombre": "Localidad Ficticia Tres", "municipio": "Celaya", "latitud": None, "longitud": None}
IND = {"clave": "IND_FICTICIO", "descripcion": "Indicador ficticio de ejemplo", "unidad": "unidad ficticia", "universo": "Universo ficticio de ejemplo"}
FUE = {"codigo": "FUENTE_FICTICIA", "institucion": "Institución ficticia", "titulo": "Fuente ficticia de ejemplo", "enlace": None, "edicion": None, "fecha_consulta": "2026-12-01"}
OBS = {"localidad": "110079003", "indicador": "IND_FICTICIO", "periodo": 2020, "valor": 0, "estado": "DISPONIBLE", "fuente": "FUENTE_FICTICIA", "nota": None}

# (carpeta, nombre, operationId, rol, esperado, ruta con {{variables}}, consulta, cuerpo, escritura, nota)
# rol: None = sin Authorization; "consulta" / "administrador" = Bearer {{token_...}}; "invalido" = Bearer inválido fijo
R = []


def r(carpeta, nombre, op, rol, esperado, ruta, query=None, cuerpo=None, escritura=False, csv=None, texto=None):
    escritura = escritura or carpeta in (C3, C4, C5B)
    R.append(dict(carpeta=carpeta, nombre=nombre, op=op, rol=rol, esperado=esperado, ruta=ruta, query=query or {}, cuerpo=cuerpo,
                  escritura=escritura, csv=csv, texto=texto))


C5B = "05b Rechazos esperados con POST (no escriben)"
C0, C1, C2, C3, C4, C5 = "00 Estado", "01 Lectura", "02 Fichas PDF", "03 Administración (escrituras)", "04 Importación CSV (escrituras)", "05 Errores esperados"
r(C0, "Health (público)", "getHealth", None, 200, "/health")
r(C0, "Ready (público; 200 o 503 según configuración)", "getReady", None, (200, 503), "/ready")
r(C1, "Listar localidades", "listLocalidades", "consulta", 200, "/localidades")
r(C1, "Buscar localidades (?q=)", "listLocalidades", "consulta", 200, "/localidades", {"q": "Celaya"})
r(C1, "Detalle de localidad", "getLocalidad", "consulta", 200, "/localidades/{{cvegeo_a}}", {"periodo": "{{periodo}}"})
r(C1, "Listar indicadores", "listIndicadores", "consulta", 200, "/indicadores")
r(C1, "Listar fuentes", "listFuentes", "consulta", 200, "/fuentes")
r(C1, "Comparar dos localidades", "compareLocalidades", "consulta", 200, "/comparaciones",
  {"localidad_a": "{{cvegeo_a}}", "localidad_b": "{{cvegeo_b}}", "periodo": "{{periodo}}"})
r(C2, "Ficha PDF de localidad", "getFichaLocalidad", "consulta", 200, "/fichas/localidades/{{cvegeo_a}}/pdf", {"periodo": "{{periodo}}"})
r(C2, "Ficha PDF comparativa", "getFichaComparacion", "consulta", 200, "/fichas/comparacion/pdf",
  {"localidad_a": "{{cvegeo_a}}", "localidad_b": "{{cvegeo_b}}", "periodo": "{{periodo}}"})
A = "administrador"
r(C3, "1 Crear fuente ficticia", "createFuente", A, 201, "/admin/fuentes", cuerpo=FUE, escritura=True)
r(C3, "2 Crear indicador ficticio", "createIndicador", A, 201, "/admin/indicadores", cuerpo=IND, escritura=True)
r(C3, "3 Crear localidad ficticia", "createLocalidad", A, 201, "/admin/localidades", cuerpo=LOC, escritura=True)
r(C3, "4 Crear observación ficticia", "createObservacion", A, 201, "/admin/observaciones", cuerpo=OBS, escritura=True)
r(C3, "5 Crear fuente duplicada (409)", "createFuente", A, 409, "/admin/fuentes", cuerpo=FUE, escritura=True)
r(C3, "6 Cambiar fuente", "updateFuente", A, 200, "/admin/fuentes/FUENTE_FICTICIA", cuerpo={"titulo": "Fuente ficticia (editada)"}, escritura=True)
r(C3, "7 Cambiar indicador", "updateIndicador", A, 200, "/admin/indicadores/IND_FICTICIO", cuerpo={"descripcion": "Descripción ficticia editada"}, escritura=True)
r(C3, "8 Cambiar localidad", "updateLocalidad", A, 200, "/admin/localidades/110079003", cuerpo={"nombre": "Localidad Ficticia Tres (editada)"}, escritura=True)
r(C3, "9 Cambiar observación", "updateObservacion", A, 200, "/admin/observaciones/110079003/IND_FICTICIO/2020", cuerpo={"valor": 7}, escritura=True)
r(C3, "10 Borrar localidad con observaciones (409)", "deleteLocalidad", A, 409, "/admin/localidades/110079003", escritura=True)
r(C4, "1 Importar CSV inválido (422, sin escritura)", "importObservaciones", A, 422, "/admin/importaciones/observaciones",
  csv="ejemplos/importacion-ficticia-invalida.csv", escritura=True)
r(C4, "2 Importar CSV válido (201)", "importObservaciones", A, 201, "/admin/importaciones/observaciones",
  csv="ejemplos/importacion-ficticia-valida.csv", escritura=True)
r(C4, "3 Reimportar el mismo CSV (422 por fila duplicada en la base)", "importObservaciones", A, 422, "/admin/importaciones/observaciones",
  csv="ejemplos/importacion-ficticia-valida.csv", escritura=True)
for per in ("2020", "2021", "2022"):
    r(C4, f"Limpieza: borrar observación {per}", "deleteObservacion", A, 204, f"/admin/observaciones/110079003/IND_FICTICIO/{per}", escritura=True)
r(C4, "Limpieza: borrar localidad ficticia", "deleteLocalidad", A, 204, "/admin/localidades/110079003", escritura=True)
r(C4, "Limpieza: borrar indicador ficticio", "deleteIndicador", A, 204, "/admin/indicadores/IND_FICTICIO", escritura=True)
r(C4, "Limpieza: borrar fuente ficticia", "deleteFuente", A, 204, "/admin/fuentes/FUENTE_FICTICIA", escritura=True)
r(C5, "Sin Authorization → 401 AUTH_REQUIRED", "listLocalidades", None, 401, "/localidades")
r(C5, "Token inválido → 401 AUTH_INVALID", "listLocalidades", "invalido", 401, "/localidades")
r(C5B, "Rol consulta en /admin → 403 FORBIDDEN (no escribe)", "createLocalidad", "consulta", 403, "/admin/localidades", cuerpo=LOC)
r(C5, "Localidad inexistente → 404", "getLocalidad", "consulta", 404, "/localidades/999999999", {"periodo": "{{periodo}}"})
r(C5, "CVEGEO inválido → 422", "getLocalidad", "consulta", 422, "/localidades/abc")
r(C5, "Comparar la misma localidad → 400 INVALID_COMPARISON", "compareLocalidades", "consulta", 400, "/comparaciones",
  {"localidad_a": "{{cvegeo_a}}", "localidad_b": "{{cvegeo_a}}", "periodo": "{{periodo}}"})
r(C5, "Periodo inexistente → 404", "getLocalidad", "consulta", 404, "/localidades/{{cvegeo_a}}", {"periodo": "1900"})
r(C5B, "Cuerpo inválido con administrador → 422 (no escribe)", "createLocalidad", A, 422, "/admin/localidades", cuerpo={"clave_oficial": "12"})
r(C5B, "CSV con tipo no admitido → 415 (no escribe)", "importObservaciones", A, 415, "/admin/importaciones/observaciones",
  texto="no es un archivo")


def construir(destructiva):
    api = yaml.safe_load(OPENAPI.read_text(encoding="utf-8"))
    ops = {o["operationId"]: (m.upper(), p) for p, v in api["paths"].items() for m, o in v.items() if isinstance(o, dict) and "operationId" in o}
    cubiertas = {x["op"] for x in R}
    faltan = set(ops) - cubiertas
    assert not faltan, f"operaciones del OpenAPI sin petición: {sorted(faltan)}"
    for x in R:
        assert (ops[x["op"]][0] != "GET") == x["escritura"], x["nombre"]  # todo mutador va a la colección destructiva y con compuerta
    carpetas = {}
    for x in R:
        metodo, plantilla = ops[x["op"]]
        if (metodo != "GET") != destructiva:
            continue
        patron = plantilla.split("{")[0]
        assert x["ruta"].startswith(patron.rstrip("/")) , (x["nombre"], plantilla)
        esperado = [x["esperado"]] if isinstance(x["esperado"], int) else list(x["esperado"])
        eventos = []
        if x["escritura"]:
            eventos.append({"listen": "prerequest", "script": {"type": "text/javascript", "exec": COMPUERTA.split("\n")}})
        pruebas = [f"pm.test('estado {'/'.join(map(str, esperado))}', function () {{ pm.expect({esperado}).to.include(pm.response.code); }});"]
        if x["op"] in ("getFichaLocalidad", "getFichaComparacion") and x["esperado"] == 200:
            pruebas.append("pm.test('es un PDF', function () { pm.expect(pm.response.headers.get('Content-Type')).to.include('application/pdf'); });")
        elif x["esperado"] not in (204,) and x["op"] != "getReady":
            pruebas.append("pm.test('responde JSON', function () { pm.response.to.be.json; });")
        eventos.append({"listen": "test", "script": {"type": "text/javascript", "exec": pruebas}})
        url = "{{base_url}}" + x["ruta"]
        req = {"method": metodo, "header": [], "url": {"raw": url + ("?" + "&".join(f"{k}={v}" for k, v in x["query"].items()) if x["query"] else ""),
               "host": ["{{base_url}}"], "path": [s for s in x["ruta"].split("/") if s],
               "query": [{"key": k, "value": v} for k, v in x["query"].items()]}}
        if x["rol"] is None:
            req["auth"] = {"type": "noauth"}
        else:
            tok = "{{token_" + x["rol"] + "}}" if x["rol"] != "invalido" else "token-invalido-ficticio"
            req["auth"] = {"type": "bearer", "bearer": [{"key": "token", "value": tok, "type": "string"}]}
        if x["cuerpo"] is not None:
            req["header"].append({"key": "Content-Type", "value": "application/json"})
            req["body"] = {"mode": "raw", "raw": json.dumps(x["cuerpo"], ensure_ascii=False, indent=2), "options": {"raw": {"language": "json"}}}
        if x["csv"]:
            req["body"] = {"mode": "formdata", "formdata": [{"key": "archivo", "type": "file", "src": x["csv"]}]}
        if x["texto"]:
            req["body"] = {"mode": "formdata", "formdata": [{"key": "archivo", "type": "text", "value": x["texto"], "contentType": "text/plain"}]}
        carpetas.setdefault(x["carpeta"], []).append({"name": x["nombre"], "event": eventos, "request": req})
    base = "" if destructiva else "http://127.0.0.1:8018/api/v1"
    var = [{"key": "base_url", "value": base, "type": "string"},
           {"key": "cvegeo_a", "value": "110070001", "type": "string"}, {"key": "cvegeo_b", "value": "110070143", "type": "string"},
           {"key": "periodo", "value": "2020", "type": "string"}]
    if destructiva:
        var.append({"key": "permitir_escrituras", "value": "false", "type": "string"})
    var += [{"key": "token_consulta", "value": "", "type": "string"}, {"key": "token_administrador", "value": "", "type": "string"}]
    desc = ("Generada desde docs/contratos/openapi-v1.yaml con scripts/generar_postman.py. Ver docs/postman/README.md. Datos ficticios; sin secretos. ")
    desc += ("COLECCIÓN DESTRUCTIVA: contiene POST/PATCH/DELETE. `base_url` viene VACÍA a propósito: asígnela solo a una base DESECHABLE. "
             "Además exige permitir_escrituras=true. NUNCA la apunte a una base con datos que importen." if destructiva
             else "Solo peticiones GET: no modifica datos. Las escrituras están en otra colección (ESCRITURAS-DESTRUCTIVAS).")
    return {
        "info": {"name": "Consulta Territorial · API v1 · ESCRITURAS (DESTRUCTIVA)" if destructiva else "Consulta Territorial · API v1 · solo lectura",
                 "description": desc, "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
        "variable": var,
        "item": [{"name": n, "item": items} for n, items in carpetas.items()],
    }


def entorno(destructiva):
    def v(k, val="", secreto=False):
        return {"key": k, "value": val, "type": "secret" if secreto else "default", "enabled": True}
    vals = [v("base_url", "" if destructiva else "http://127.0.0.1:8018/api/v1"), v("token_consulta", "", True), v("token_administrador", "", True)]
    if destructiva:
        vals.append(v("permitir_escrituras", "false"))
    vals += [v("cvegeo_a", "110070001"), v("cvegeo_b", "110070143"), v("periodo", "2020")]
    return {"id": "ct-destructivo" if destructiva else "ct-lectura",
            "name": "Consulta Territorial · ESCRITURAS destructivas (plantilla: base_url vacía)" if destructiva else "Consulta Territorial · lectura local (plantilla sin secretos)",
            "_postman_variable_scope": "environment", "values": vals}


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    salidas = {COLECCION: construir(False), ENTORNO: entorno(False), COLECCION_ESC: construir(True), ENTORNO_ESC: entorno(True)}
    ok = True
    for ruta, dato in salidas.items():
        texto = json.dumps(dato, ensure_ascii=False, indent=2) + "\n"
        if "--comprobar" in sys.argv:
            if not ruta.exists() or ruta.read_text(encoding="utf-8") != texto:
                print("DESACTUALIZADO", ruta.relative_to(RAIZ)); ok = False
        else:
            ruta.write_text(texto, encoding="utf-8")
    print("peticiones: %d (solo lectura: %d)" % (len(R), sum(1 for x in R if not x["escritura"])) if ok else "regenerar con: python -I scripts/generar_postman.py")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
