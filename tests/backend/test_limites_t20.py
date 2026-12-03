"""T20: límite de cuerpo por streaming, 413 coherente (forma, contrato, CORS) y documentación interactiva condicionada.

Casos adversos: Content-Length enorme, cuerpo en chunks sin Content-Length, Content-Length que MIENTE (llamada ASGI directa),
cuerpo justo en el límite, origen CORS permitido y no permitido, importación CSV (límite propio), variables inválidas.
Firebase SIMULADO; datos ficticios; sin secretos."""
import asyncio
import datetime as dt
import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.auth import FirebaseTokenVerifier, get_token_verifier
from app.core.database import get_session_factory
from app.core.limites import MAX_BODY_MINIMO, MAX_BODY_POR_OMISION, docs_habilitada, max_body_bytes
from app.main import create_app
from app.models import Fuente, Localidad, Usuario

from .firebase_helpers import PROJECT_ID, FakeCertificates, make_token

LOC = "/api/v1/admin/localidades"
IMP = "/api/v1/admin/importaciones/observaciones"
ORIGEN = "http://127.0.0.1:5188"
TOPE = 2048


def adm():
    return {"Authorization": f"Bearer {make_token('u-a')}"}


@pytest.fixture
def api(session_factory, session, monkeypatch):
    monkeypatch.setenv("TOPWEB_MAX_BODY_BYTES", str(TOPE))
    session.add_all([
        Usuario(firebase_uid="u-a", nombre="A", correo="a@e.com", rol="administrador"),
        Fuente(codigo="F1", institucion="Inst", titulo="Fuente 1", fecha_consulta=dt.date(2026, 1, 2)),
    ])
    session.commit()
    app = create_app()
    app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    return TestClient(app), app


def n_loc(session):
    session.expire_all()
    return session.scalar(select(func.count()).select_from(Localidad))


def cuerpo_loc(relleno=0):
    return json.dumps({"clave_oficial": "110079003", "nombre": "Ficticia" + "x" * relleno, "municipio": "Celaya"})


def test_cuerpo_pequeno_sigue_funcionando(api, session):
    c, _ = api
    r = c.post(LOC, headers={**adm(), "Content-Type": "application/json"}, content=cuerpo_loc())
    assert r.status_code == 201 and n_loc(session) == 1


def test_413_por_content_length_con_forma_de_contrato_y_sin_efectos(api, session):
    c, _ = api
    r = c.post(LOC, headers={**adm(), "Content-Type": "application/json"}, content=cuerpo_loc(TOPE * 2))
    assert r.status_code == 413 and r.json() == {"error": "PAYLOAD_TOO_LARGE", "message": "El cuerpo de la solicitud excede el tamaño permitido."}
    assert n_loc(session) == 0


def test_413_en_chunks_sin_content_length(api, session):
    c, _ = api

    def trozos():
        for _ in range(TOPE * 4 // 256):
            yield b"x" * 256

    r = c.post(LOC, headers={**adm(), "Content-Type": "application/json"}, content=trozos())
    assert r.status_code == 413 and r.json()["error"] == "PAYLOAD_TOO_LARGE" and n_loc(session) == 0


def test_413_aunque_content_length_mienta_llamada_asgi_directa(api, session):
    """El servidor real hace cumplir Content-Length, pero el límite no debe depender de él: se prueba la app sin servidor."""
    _, app = api
    cuerpo = cuerpo_loc(TOPE * 3).encode()
    enviados, partes = [], [cuerpo[i:i + 512] for i in range(0, len(cuerpo), 512)]
    cola = [{"type": "http.request", "body": p, "more_body": True} for p in partes[:-1]] + [{"type": "http.request", "body": partes[-1], "more_body": False}]

    async def receive():
        return cola.pop(0) if cola else {"type": "http.disconnect"}

    async def send(m):
        enviados.append(m)

    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST", "path": LOC, "raw_path": LOC.encode(), "query_string": b"",
             "root_path": "", "scheme": "http", "server": ("test", 80), "client": ("x", 1),
             "headers": [(b"content-length", b"10"), (b"content-type", b"application/json"), (b"authorization", adm()["Authorization"].encode())]}
    asyncio.run(app(scope, receive, send))
    inicio = next(m for m in enviados if m["type"] == "http.response.start")
    cuerpo_resp = b"".join(m.get("body", b"") for m in enviados if m["type"] == "http.response.body")
    assert inicio["status"] == 413 and json.loads(cuerpo_resp)["error"] == "PAYLOAD_TOO_LARGE"
    assert cola, "debe dejar de leer al superar el límite (quedaban trozos sin consumir)"


def test_cuerpo_exactamente_en_el_limite_pasa_y_un_byte_mas_no(api):
    c, _ = api
    base = len(cuerpo_loc().encode())
    h = {**adm(), "Content-Type": "application/json"}
    justo = c.post(LOC, headers=h, content=cuerpo_loc(TOPE - base))
    assert len(cuerpo_loc(TOPE - base).encode()) == TOPE and justo.status_code != 413
    pasado = c.post(LOC, headers=h, content=cuerpo_loc(TOPE - base + 1))
    assert pasado.status_code == 413


def test_sin_credenciales_el_cuerpo_enorme_igual_se_corta_antes_de_leerlo_completo(api):
    c, _ = api
    r = c.post(LOC, headers={"Content-Type": "application/json"}, content=b"{" + b" " * (TOPE * 5))
    assert r.status_code == 413  # el límite precede a 401: FastAPI lee el cuerpo antes de resolver la autenticación


def test_cors_permitido_conserva_cabeceras_en_el_413_y_ajeno_no(api):
    c, _ = api
    h = {**adm(), "Content-Type": "application/json"}
    ok = c.post(LOC, headers={**h, "Origin": ORIGEN}, content=cuerpo_loc(TOPE * 2))
    assert ok.status_code == 413 and ok.headers.get("access-control-allow-origin") == ORIGEN
    ajeno = c.post(LOC, headers={**h, "Origin": "http://evil.example"}, content=cuerpo_loc(TOPE * 2))
    assert ajeno.status_code == 413 and "access-control-allow-origin" not in ajeno.headers


def test_importacion_csv_conserva_su_propio_limite(api):
    c, _ = api
    csv = b"clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente\n" + b"x" * (2 * 1024 * 1024 + 10)
    r = c.post(IMP, headers=adm(), files={"archivo": ("a.csv", csv, "text/csv")})
    assert r.status_code == 413 and r.json()["error"] == "FILE_TOO_LARGE"


def test_get_y_preflight_no_se_ven_afectados(api):
    c, _ = api
    assert c.options(LOC, headers={"Origin": ORIGEN, "Access-Control-Request-Method": "POST"}).status_code == 200
    assert c.get("/api/v1/health").status_code == 200


def test_variable_invalida_o_diminuta_se_acota(monkeypatch):
    for valor, esperado in (("abc", MAX_BODY_POR_OMISION), ("", MAX_BODY_POR_OMISION), ("-5", MAX_BODY_MINIMO), ("1", MAX_BODY_MINIMO), ("4096", 4096)):
        monkeypatch.setenv("TOPWEB_MAX_BODY_BYTES", valor)
        assert max_body_bytes() == esperado


def test_contrato_declara_413_en_las_operaciones_con_cuerpo_json():
    ops = create_app().openapi()["paths"]
    for ruta, metodo in [("/localidades", "post"), ("/localidades/{cvegeo}", "patch"), ("/indicadores", "post"), ("/indicadores/{clave}", "patch"),
                         ("/fuentes", "post"), ("/fuentes/{codigo}", "patch"), ("/observaciones", "post"),
                         ("/observaciones/{cvegeo}/{indicador}/{periodo}", "patch")]:
        assert "413" in ops["/api/v1/admin" + ruta][metodo]["responses"], (metodo, ruta)
    assert "413" in ops["/api/v1/admin/importaciones/observaciones"]["post"]["responses"]


# ── documentación interactiva ───────────────────────────────────────────────
@pytest.mark.parametrize("env,docs,esperada", [
    ("development", None, True), ("test", None, True), ("production", None, False), ("PRODUCTION", "auto", False),
    ("production", "on", True), ("development", "off", False), ("production", "off", False), ("production", " ON ", True),
])
def test_docs_segun_entorno_y_variable(monkeypatch, env, docs, esperada):
    monkeypatch.setenv("TOPWEB_ENV", env)
    monkeypatch.delenv("TOPWEB_DOCS", raising=False)
    if docs is not None:
        monkeypatch.setenv("TOPWEB_DOCS", docs)
    assert docs_habilitada() is esperada
    c = TestClient(create_app())
    for ruta in ("/docs", "/redoc", "/openapi.json"):
        assert (c.get(ruta).status_code == 200) is esperada, ruta
    if not esperada:
        assert c.get("/docs").json()["error"] == "NOT_FOUND"


def test_en_produccion_la_app_sigue_generando_el_openapi_para_las_herramientas(monkeypatch):
    monkeypatch.setenv("TOPWEB_ENV", "production")
    monkeypatch.delenv("TOPWEB_DOCS", raising=False)
    assert "/api/v1/localidades" in create_app().openapi()["paths"]  # scripts/verificar_contrato.py y Postman usan esto, no la ruta HTTP
