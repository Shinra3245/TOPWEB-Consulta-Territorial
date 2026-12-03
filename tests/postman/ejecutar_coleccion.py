"""Ejecutor MÍNIMO de la colección Postman (solo biblioteca estándar). NO es Postman ni Newman.

Reproduce lo que la colección declara: variables de colección, auth Bearer/noauth, cuerpos raw JSON y formdata (archivo o texto),
la compuerta `permitir_escrituras` y el estado HTTP esperado (se lee de la prueba `pm.expect([...]).to.include(pm.response.code)`).
No ejecuta otros scripts de Postman: los `pm.test` de JSON/PDF se emulan con comprobaciones equivalentes (Content-Type).
La colección destructiva se omite por completo sin --escrituras (emula la compuerta; Postman usa skipRequest).
Uso: python ejecutar_coleccion.py --coleccion C.json --base-url URL --tokens tokens.json [--escrituras] [--dir-trabajo DIR]
La URL debe ser local (loopback). No imprime tokens.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from tests.carga import seguridad  # noqa: E402


def sustituir(texto, v):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: v.get(m.group(1), ""), texto)


def hoja(items):
    for it in items:
        if "item" in it:
            yield from hoja(it["item"])
        else:
            yield it


def multipart(partes):
    lim = uuid.uuid4().hex
    cuerpo = b""
    for p in partes:
        cuerpo += f"--{lim}\r\n".encode()
        if p["type"] == "file":
            cuerpo += (f'Content-Disposition: form-data; name="{p["key"]}"; filename="{Path(p["src"]).name}"\r\nContent-Type: text/csv\r\n\r\n').encode() + p["data"] + b"\r\n"
        else:
            cuerpo += (f'Content-Disposition: form-data; name="{p["key"]}"; filename="nota.txt"\r\nContent-Type: {p.get("contentType", "text/plain")}\r\n\r\n').encode() + p["value"].encode() + b"\r\n"
    cuerpo += f"--{lim}--\r\n".encode()
    return cuerpo, f"multipart/form-data; boundary={lim}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--coleccion", required=True)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--tokens", required=True)
    ap.add_argument("--escrituras", action="store_true")
    ap.add_argument("--dir-trabajo", default=".")
    a = ap.parse_args()
    seguridad.exigir_base_http_local(a.base_url)
    col = json.loads(Path(a.coleccion).read_text(encoding="utf-8"))
    toks = json.loads(Path(a.tokens).read_text(encoding="utf-8"))
    v = {x["key"]: x["value"] for x in col["variable"]}
    v["base_url"] = a.base_url.rstrip("/") + ("" if a.base_url.rstrip("/").endswith("/api/v1") else "/api/v1")
    v["token_consulta"], v["token_administrador"] = toks["consulta"], toks["administrador"]
    v["permitir_escrituras"] = "true" if a.escrituras else "false"
    res = {"ejecutadas": 0, "omitidas": 0, "fallidas": []}
    for it in hoja(col["item"]):
        req = it["request"]
        guion = "".join(l for e in it["event"] for l in e["script"]["exec"])
        if "skipRequest" in guion and v["permitir_escrituras"] != "true":
            res["omitidas"] += 1
            print(f"OMITIDA  {it['name']}")
            continue
        esperado = json.loads(re.search(r"pm\.expect\((\[[^\]]*\])\)", guion).group(1))
        url = sustituir(req["url"]["raw"], v)
        cab = {}
        auth = req.get("auth", {})
        if auth.get("type") == "bearer":
            cab["Authorization"] = "Bearer " + sustituir(auth["bearer"][0]["value"], v)
        body = req.get("body")
        datos = None
        if body and body["mode"] == "raw":
            datos, cab["Content-Type"] = sustituir(body["raw"], v).encode(), "application/json"
        elif body and body["mode"] == "formdata":
            partes = []
            for p in body["formdata"]:
                p = dict(p)
                if p["type"] == "file":
                    p["data"] = (Path(a.dir_trabajo) / p["src"]).read_bytes()
                partes.append(p)
            datos, cab["Content-Type"] = multipart(partes)
        pedido = urllib.request.Request(url, data=datos, headers=cab, method=req["method"])
        try:
            with urllib.request.urlopen(pedido, timeout=30) as r:
                codigo, tipo, cuerpo = r.status, r.headers.get("Content-Type", ""), r.read()
        except urllib.error.HTTPError as e:
            codigo, tipo, cuerpo = e.code, e.headers.get("Content-Type", ""), e.read()
        ok = codigo in esperado
        if ok and "es un PDF" in guion:
            ok = "application/pdf" in tipo and cuerpo.startswith(b"%PDF-")
        if ok and "responde JSON" in guion:
            try:
                json.loads(cuerpo)
            except ValueError:
                ok = False
        res["ejecutadas"] += 1
        print(f"{'OK      ' if ok else 'FALLA   '} {codigo} (esperado {esperado}) {req['method']} {it['name']}")
        if not ok:
            res["fallidas"].append({"peticion": it["name"], "http": codigo, "esperado": esperado, "error": json.loads(cuerpo).get("error") if tipo.startswith("application/json") else None})
    print(json.dumps(res, ensure_ascii=False))
    return 1 if res["fallidas"] else 0


if __name__ == "__main__":
    sys.exit(main())
