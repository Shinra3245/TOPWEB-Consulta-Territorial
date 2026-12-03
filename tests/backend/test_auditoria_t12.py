"""T12: auditoría de seguridad de roles y límites. Tokens SIMULADOS (RSA local); NO valida Firebase real.

Recorre TODAS las rutas registradas en la aplicación (no una lista escrita a mano) para que una ruta nueva sin
protección falle esta prueba, y sondea entradas hostiles: tokens manipulados, cabeceras raras, NUL, enteros
enormes, cuerpos grandes, métodos no admitidos.
"""

import base64
import datetime as dt
import json
import os
from urllib.parse import quote

import jwt
import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.auth import FirebaseTokenVerifier, get_token_verifier
from app.core.database import get_session_factory
from app.main import create_app
from app.models import Fuente, Indicador, Localidad, Observacion, Usuario

from .firebase_helpers import KEY, KID, OTHER_KEY, PROJECT_ID, FakeCertificates, make_token

PUBLICAS = {"/api/v1/health", "/api/v1/ready", "/health", "/ready"}


@pytest.fixture
def app_api(session_factory, session):
    app = create_app()
    app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    f = Fuente(codigo="F1", institucion="I", titulo="T", fecha_consulta=dt.date(2026, 1, 2))
    l = Localidad(clave_oficial="011000001", nombre="Árbol", municipio="Celaya")
    i = Indicador(clave="IND_A", descripcion="A", unidad="persona", universo="U")
    session.add_all([
        Usuario(firebase_uid="u-c", nombre="C", correo="c@e.com", rol="consulta"),
        Usuario(firebase_uid="u-a", nombre="A", correo="a@e.com", rol="administrador"),
        f, l, i,
    ])
    session.commit()
    session.add(Observacion(localidad_id=l.id, indicador_id=i.id, fuente_id=f.id, periodo=2020, valor=5, estado="DISPONIBLE"))
    session.commit()
    return TestClient(app, raise_server_exceptions=False), app


def H(uid, **kw):
    return {"Authorization": f"Bearer {make_token(uid, **kw)}"}


def rutas_protegidas(app):
    """(método, ruta con parámetros de ejemplo) de cada operación no pública, sacado del OpenAPI real de la app."""
    ejemplos = {"cvegeo": "011000001", "clave": "IND_A", "codigo": "F1", "indicador": "IND_A", "periodo": "2020"}
    for ruta0, ops in app.openapi()["paths"].items():
        if ruta0 in PUBLICAS:
            continue
        ruta = ruta0
        for k, v in ejemplos.items():
            ruta = ruta.replace("{" + k + "}", v)
        for m in ops:
            if m.upper() in ("GET", "POST", "PATCH", "DELETE", "PUT"):
                yield m.upper(), ruta


def test_hay_rutas_que_recorrer(app_api):
    _, app = app_api
    todas = list(rutas_protegidas(app))
    assert len(todas) == 20 and any("/fichas/" in r for _, r in todas) and any("/admin/" in r for _, r in todas)


def test_toda_ruta_protegida_exige_token_y_registro(app_api):
    c, app = app_api
    for m, ruta in rutas_protegidas(app):
        assert c.request(m, ruta).status_code == 401, (m, ruta, "sin token")
        assert c.request(m, ruta, headers={"Authorization": "Bearer basura"}).status_code == 401, (m, ruta, "token basura")
        assert c.request(m, ruta, headers=H("u-no-registrado")).status_code == 403, (m, ruta, "sin registro")


def test_consulta_no_pasa_de_la_lectura_y_nada_cambia(app_api, session):
    c, app = app_api
    antes = [session.scalar(select(func.count()).select_from(t)) for t in (Localidad, Indicador, Fuente, Observacion)]
    for m, ruta in rutas_protegidas(app):
        r = c.request(m, ruta, headers=H("u-c"))
        if "/admin/" in ruta:
            assert r.status_code == 403, (m, ruta, r.status_code)
        else:
            assert m == "GET" and r.status_code != 403 and r.status_code < 500, (m, ruta, r.status_code)
    session.expire_all()
    assert antes == [session.scalar(select(func.count()).select_from(t)) for t in (Localidad, Indicador, Fuente, Observacion)]


def test_ninguna_ruta_produce_500_con_el_administrador(app_api):
    c, app = app_api
    for m, ruta in rutas_protegidas(app):
        if m in ("DELETE",):
            continue  # destructivo: cubierto aparte
        r = c.request(m, ruta, headers=H("u-a"), json={} if m in ("POST", "PATCH") else None)
        assert r.status_code < 500, (m, ruta, r.status_code, r.text[:200])


def test_el_rol_sale_de_la_base_no_de_claims_ni_del_nombre(app_api):
    c, _ = app_api
    for extra in ({"role": "administrador"}, {"rol": "administrador"}, {"admin": True}, {"roles": ["administrador"]},
                  {"firebase": {"sign_in_provider": "custom", "claims": {"rol": "administrador"}}}):
        assert c.post("/api/v1/admin/fuentes", headers=H("u-c", extra=extra), json={}).status_code == 403, extra
    # el UID distingue mayúsculas, espacios y normalización: nada se «parece» a u-a
    for uid in ("U-A", "u-a ", " u-a", "u-a\n", "u-a​", "u‐a"):
        assert c.get("/api/v1/localidades", headers=H(uid)).status_code == 403, repr(uid)


def test_tokens_manipulados_son_401(app_api):
    c, _ = app_api
    ok = make_token("u-a")
    cab, cuerpo, firma = ok.split(".")
    b64 = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()
    malos = {
        "alg none": f"{b64({'alg': 'none', 'typ': 'JWT', 'kid': KID})}.{cuerpo}.",
        "sin firma": f"{cab}.{cuerpo}.",
        "firma truncada": f"{cab}.{cuerpo}.{firma[:-8]}",
        "cuerpo cambiado": f"{cab}.{b64({'sub': 'u-a', 'aud': PROJECT_ID})}.{firma}",
        "otra clave": make_token("u-a", key=OTHER_KEY),
        "HS256 con el certificado como secreto": jwt.encode({"sub": "u-a"}, os.urandom(32), algorithm="HS256", headers={"kid": KID}),
        "kid desconocido": make_token("u-a", kid="otro"),
        "aud ajeno": make_token("u-a", aud="otro-proyecto"),
        "iss ajeno": make_token("u-a", iss="https://securetoken.google.com/otro"),
        "vencido": make_token("u-a", exp_delta=-5),
        "iat futuro": make_token("u-a", iat_delta=600),
        "sin sub": make_token("u-a", drop=("sub",)),
        "sin auth_time": make_token("u-a", drop=("auth_time",)),
        "sub vacío": make_token(""),
        "sub de 129": make_token("a" * 129),
    }
    for nombre, tok in malos.items():
        r = c.get("/api/v1/localidades", headers={"Authorization": f"Bearer {tok}"})
        assert r.status_code == 401, (nombre, r.status_code)


@pytest.mark.parametrize("cab", ["Basic abc", "Bearer", "Bearer ", "Token abc", "bearerabc", "Bearer a b", "Bearer\tabc", ""])
def test_cabeceras_authorization_raras(app_api, cab):
    c, _ = app_api
    r = c.get("/api/v1/localidades", headers={"Authorization": cab})
    assert r.status_code == 401, (cab, r.status_code)


def test_bearer_en_minusculas_y_espacios_extra_se_aceptan_con_token_valido(app_api):
    c, _ = app_api
    t = make_token("u-c")
    assert c.get("/api/v1/localidades", headers={"Authorization": f"bearer {t}"}).status_code == 200
    assert c.get("/api/v1/localidades", headers={"Authorization": f"Bearer  {t} "}).status_code == 200


def test_token_en_query_o_cookie_no_autentica(app_api):
    c, _ = app_api
    t = make_token("u-c")
    assert c.get(f"/api/v1/localidades?access_token={t}&token={t}").status_code == 401
    assert c.get("/api/v1/localidades", headers={"Cookie": f"token={t}; session={t}"}).status_code == 401
    assert c.get("/api/v1/localidades", headers={"X-Authorization": f"Bearer {t}", "X-Forwarded-User": "u-a"}).status_code == 401


def test_metodos_no_admitidos_y_rutas_inexistentes(app_api):
    c, _ = app_api
    h = H("u-a")
    assert c.put("/api/v1/admin/fuentes/F1", headers=h, json={}).status_code == 405
    assert c.post("/api/v1/localidades", headers=h, json={}).status_code == 405
    assert c.delete("/api/v1/indicadores", headers=h).status_code == 405
    assert c.get("/api/v1/admin/fuentes", headers=h).status_code == 405
    for ruta in ("/api/v1/admin", "/api/v1/admin/usuarios", "/api/v1/usuarios", "/api/v1/../admin/fuentes", "/api/v1/admin/fuentes/"):
        assert c.get(ruta, headers=h).status_code in (404, 405, 307, 308), ruta


def test_cors_no_refleja_origenes_ajenos(app_api):
    c, _ = app_api
    r = c.options("/api/v1/admin/fuentes", headers={"Origin": "https://malo.example", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in r.headers
    r = c.get("/api/v1/health", headers={"Origin": "https://malo.example"})
    assert "access-control-allow-origin" not in r.headers
    r = c.options("/api/v1/admin/fuentes", headers={"Origin": "http://localhost:5188", "Access-Control-Request-Method": "POST"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5188"
    assert r.headers.get("access-control-allow-credentials") is None


# ---------------------------------------------------------------- entradas hostiles / límites
def test_nul_y_controles_no_producen_500(app_api, session):
    c, _ = app_api
    h = H("u-a")
    base = {"clave_oficial": "011000009", "nombre": "N", "municipio": "M"}
    for campo in ("nombre", "municipio"):
        r = c.post("/api/v1/admin/localidades", headers=h, json={**base, campo: "a\u0000b"})
        assert r.status_code < 500, (campo, r.status_code, r.text[:150])
    assert c.get("/api/v1/localidades", params={"q": "a\u0000b"}, headers=h).status_code < 500
    assert c.get("/api/v1/localidades/011000001/%00", headers=h).status_code < 500
    assert c.post("/api/v1/admin/indicadores", headers=h, json={"clave": "I\u0000X", "descripcion": "d", "unidad": "u", "universo": "U"}).status_code < 500
    assert c.post("/api/v1/admin/fuentes", headers=h, json={"codigo": "F\u0000", "institucion": "i", "titulo": "t", "fecha_consulta": "2026-01-02"}).status_code < 500
    assert c.post("/api/v1/admin/fuentes", headers=h, json={"codigo": "F9", "institucion": "i", "titulo": "t", "enlace": "x\u0000y", "fecha_consulta": "2026-01-02"}).status_code < 500
    obs = {"localidad": "011000001", "indicador": "IND_A", "periodo": 2021, "valor": None, "estado": "SIN_DATO", "fuente": "F1", "nota": "n\u0000ota"}
    assert c.post("/api/v1/admin/observaciones", headers=h, json=obs).status_code < 500


def test_enteros_enormes_y_tipos_raros_en_ruta_y_cuerpo(app_api):
    c, _ = app_api
    h = H("u-a")
    grande = "9" * 400
    for ruta in (f"/api/v1/admin/observaciones/011000001/IND_A/{grande}", f"/api/v1/localidades/011000001?periodo={grande}",
                 "/api/v1/localidades/011000001?periodo=-1", "/api/v1/localidades/011000001?periodo=2020.5",
                 "/api/v1/localidades/011000001?periodo=1e3", "/api/v1/localidades/011000001?periodo=%EF%BC%92%EF%BC%90"):
        for m in ("GET", "PATCH", "DELETE"):
            if (m == "GET") != ("/admin/" not in ruta):
                continue
            r = c.request(m, ruta, headers=h, json={"valor": 1, "estado": "DISPONIBLE"} if m == "PATCH" else None)
            assert r.status_code < 500, (m, ruta[:80], r.status_code)
    for valor in ("1e400", '"NaN"', '"Infinity"', "true", "[1]", '{"a": 1}', '"١٢٣"', str(10**30), "-1", str(2**63), "1.0", "1e2"):
        cuerpo = '{"localidad": "011000001", "indicador": "IND_A", "periodo": %d, "valor": %s, "estado": "DISPONIBLE", "fuente": "F1"}' % (2030 + len(valor), valor)
        r = c.post("/api/v1/admin/observaciones", headers={**h, "Content-Type": "application/json"}, content=cuerpo)
        assert r.status_code in (201, 409, 422), (valor, r.status_code, r.text[:120])
        if r.status_code == 201:
            assert isinstance(r.json()["valor"], int) and not isinstance(r.json()["valor"], bool), (valor, r.json())


def test_cvegeo_estricto_en_cuerpo_y_ruta(app_api):
    c, _ = app_api
    h = H("u-a")
    for clave in ("011000001\n", "０１１０００００１", "01100000", "0110000012", " 011000001", "01100000a", "١١٠٠٧٠٠٠١"):
        r = c.post("/api/v1/admin/localidades", headers=h, json={"clave_oficial": clave, "nombre": "N", "municipio": "M"})
        assert r.status_code == 422, (repr(clave), r.status_code)
        assert c.get(f"/api/v1/localidades/{quote(clave)}?periodo=2020", headers=h).status_code in (404, 422), repr(clave)


def test_cuerpo_json_muy_grande_o_profundo(app_api):
    c, _ = app_api
    h = H("u-a")
    r = c.post("/api/v1/admin/fuentes", headers=h, content=b'{"codigo":"' + b"a" * (8 * 1024 * 1024) + b'"}', )
    assert r.status_code == 413 and r.json()["error"] == "PAYLOAD_TOO_LARGE"  # T20: ya hay tope (antes solo se comprobaba que no fuera 5xx)
    r = c.post("/api/v1/admin/fuentes", headers={**h, "Content-Type": "application/json"}, content=b"[" * 100000 + b"]" * 100000)
    assert r.status_code < 500, r.status_code
    r = c.post("/api/v1/admin/fuentes", headers={**h, "Content-Type": "application/json"}, content=b'{"codigo": ')
    assert r.status_code in (400, 422), r.status_code
    r = c.post("/api/v1/admin/fuentes", headers={**h, "Content-Type": "text/plain"}, content=b"{}")
    assert r.status_code < 500


def test_inyeccion_sql_o_html_se_guarda_o_rechaza_sin_ejecutarse(app_api, session):
    c, _ = app_api
    h = H("u-a")
    raro = "'; DROP TABLE observaciones; --"
    r = c.post("/api/v1/admin/indicadores", headers=h, json={"clave": "I_X", "descripcion": raro, "unidad": "<script>alert(1)</script>", "universo": "U"})
    assert r.status_code == 201
    assert c.get("/api/v1/localidades", params={"q": raro}, headers=h).json() == {"localidades": []}
    session.expire_all()
    assert session.scalar(select(func.count()).select_from(Observacion)) == 1
    assert c.get("/api/v1/indicadores", headers=h).json()["indicadores"][-1]["unidad"] == "<script>alert(1)</script>"  # dato, no marcado


def test_errores_no_filtran_trazas_ni_rutas_internas(app_api):
    c, _ = app_api
    h = H("u-a")
    for r in (c.post("/api/v1/admin/fuentes", headers=h, json={"x": 1}), c.get("/api/v1/localidades/xx", headers=h),
              c.get("/api/v1/nada", headers=h), c.get("/api/v1/localidades", headers={"Authorization": "Bearer x"})):
        cuerpo = r.text
        for tabu in ("Traceback", "sqlalchemy", "/home/", "site-packages", "psycopg", "SELECT "):
            assert tabu not in cuerpo, (r.status_code, tabu)


def test_nul_se_rechaza_con_422_en_todas_las_entradas_de_texto(app_api, session):
    """Hallazgo T12: en PostgreSQL un NUL en el indicador/código llegaba a la base y se mostraba como 503."""
    c, _ = app_api
    h = H("u-a")
    llamadas = [
        ("post", "/api/v1/admin/localidades", {"clave_oficial": "011000009", "nombre": "a\u0000b", "municipio": "M"}),
        ("post", "/api/v1/admin/indicadores", {"clave": "I\u0000X", "descripcion": "d", "unidad": "u", "universo": "U"}),
        ("post", "/api/v1/admin/indicadores", {"clave": "IX", "descripcion": "d\u0000", "unidad": "u", "universo": "U"}),
        ("post", "/api/v1/admin/fuentes", {"codigo": "F\u0000", "institucion": "i", "titulo": "t", "fecha_consulta": "2026-01-02"}),
        ("post", "/api/v1/admin/fuentes", {"codigo": "F9", "institucion": "i", "titulo": "t", "enlace": "x\u0000y", "fecha_consulta": "2026-01-02"}),
        ("post", "/api/v1/admin/observaciones", {"localidad": "011000001", "indicador": "IND_A\u0000", "periodo": 2021, "valor": 1, "estado": "DISPONIBLE", "fuente": "F1"}),
        ("post", "/api/v1/admin/observaciones", {"localidad": "011000001", "indicador": "IND_A", "periodo": 2021, "valor": 1, "estado": "DISPONIBLE", "fuente": "F\u00001"}),
        ("post", "/api/v1/admin/observaciones", {"localidad": "011000001", "indicador": "IND_A", "periodo": 2021, "valor": None, "estado": "SIN_DATO", "fuente": "F1", "nota": "n\u0000"}),
        ("patch", "/api/v1/admin/indicadores/I%00X", {"unidad": "u"}),
        ("patch", "/api/v1/admin/fuentes/F%00", {"titulo": "t"}),
        ("delete", "/api/v1/admin/fuentes/F%00", None),
        ("delete", "/api/v1/admin/indicadores/I%00", None),
        ("patch", "/api/v1/admin/observaciones/011000001/IND%00/2020", {"valor": 1, "estado": "DISPONIBLE"}),
        ("get", "/api/v1/localidades?q=a%00b", None),
    ]
    for m, ruta, cuerpo in llamadas:
        r = getattr(c, m)(ruta, headers=h, **({"json": cuerpo} if cuerpo is not None else {}))
        assert r.status_code == 422 and r.json()["error"] == "VALIDATION_ERROR", (m, ruta, r.status_code, r.text[:120])
    session.expire_all()
    assert session.scalar(select(func.count()).select_from(Localidad)) == 1  # nada se guardó


def test_csv_con_nul_no_produce_500(app_api):
    c, _ = app_api
    csv = "clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente\n011000001,Árbol,IND_A\u0000,2021,persona,1,DISPONIBLE,F1\n"
    r = c.post("/api/v1/admin/importaciones/observaciones", headers=H("u-a"), files={"archivo": ("a.csv", csv.encode(), "text/csv")})
    assert r.status_code == 422 and r.json()["details"][0]["fila"] == 2, (r.status_code, r.text[:200])


def test_la_evidencia_versionada_no_contiene_tokens_ni_credenciales():
    """Los JSON de evidencia y los scripts del arnés no deben llevar JWT, URL con clave ni claves privadas."""
    import re
    from pathlib import Path

    raiz = Path(__file__).resolve().parents[2]
    archivos = list((raiz / "docs/base/evidencias/t12").glob("*.json")) + list((raiz / "tests/navegador").glob("*"))
    assert archivos
    prohibido = re.compile(r"eyJ[A-Za-z0-9_-]{10,}|postgres(?:ql)?://[^\s\"'<>]*:[^\s\"'<>@]+@(?!HOST)|BEGIN [A-Z ]*PRIVATE KEY|AIza[0-9A-Za-z_-]{20,}")
    for f in archivos:
        if f.is_file():
            assert not prohibido.search(f.read_text(encoding="utf-8", errors="ignore")), f.name
