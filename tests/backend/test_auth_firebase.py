"""Autenticación: 401/403/503 y rol por UID.

Firebase está SIMULADO (clave RSA local); la BD es SQLite en memoria salvo que se defina
TEST_DATABASE_URL (PostgreSQL real). Las rutas de este archivo existen solo en una app de
prueba: la API productiva no expone ninguna ruta protegida todavía.
"""

import jwt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.core.auth import (
    CurrentUser,
    FirebaseTokenVerifier,
    get_current_user,
    get_token_verifier,
    require_role,
)
from app.core.database import get_session_factory
from app.core.errors import register_exception_handlers
from app.models import Usuario

from .firebase_helpers import KID, OTHER_KEY, PROJECT_ID, FakeCertificates, make_token


@pytest.fixture
def certs():
    return FakeCertificates()


@pytest.fixture
def app_prueba(session_factory, certs):
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/consulta")
    def consulta(u: CurrentUser = Depends(require_role("consulta", "administrador"))):
        return {"uid": u.uid, "rol": u.rol}

    @app.get("/admin")
    def admin(u: CurrentUser = Depends(require_role("administrador"))):
        return {"uid": u.uid, "rol": u.rol}

    app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, certs)
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    return app


@pytest.fixture
def c(app_prueba):
    return TestClient(app_prueba)


@pytest.fixture
def usuarios(session):
    session.add_all([
        Usuario(firebase_uid="uid-consulta", nombre="C", correo="c@example.com", rol="consulta"),
        Usuario(firebase_uid="uid-admin", nombre="A", correo="a@example.com", rol="administrador"),
    ])
    session.commit()


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


# --- 401 ---------------------------------------------------------------------------
def test_sin_encabezado_401(c):
    r = c.get("/consulta")
    assert r.status_code == 401 and r.json()["error"] == "AUTH_REQUIRED"


@pytest.mark.parametrize("h", ["Basic abc", "Bearer", "Bearer    "])
def test_formato_invalido_401(c, h):
    r = c.get("/consulta", headers={"Authorization": h})
    assert r.status_code == 401 and r.json()["error"] == "AUTH_INVALID"


@pytest.mark.parametrize("token", [
    "basura", "a.b.c",
    make_token(key=OTHER_KEY),                       # firma de otra clave
    make_token(aud="otro-proyecto"),
    make_token(iss="https://securetoken.google.com/otro"),
    make_token(exp_delta=-5),                        # vencido
    make_token(iat_delta=600),                       # emitido en el futuro
    make_token(kid="desconocido"),
    make_token(uid=""),
    make_token(uid="u" * 129),
    make_token(drop=("sub",)),
    make_token(drop=("exp",)),
    make_token(extra={"auth_time": 9999999999}),   # auth_time en el futuro
    make_token(drop=("auth_time",)),               # auth_time ausente
    make_token(drop=("iat",)),
    make_token(extra={"exp": float("nan")}),
    make_token(extra={"exp": float("inf")}),
    make_token(extra={"iat": float("nan")}),
    make_token(extra={"iat": float("-inf")}),
    make_token(extra={"auth_time": float("nan")}),
    make_token(extra={"auth_time": float("inf")}),
    make_token(extra={"exp": True}),
    make_token(extra={"iat": True}),
    make_token(extra={"auth_time": True}),
    make_token(extra={"auth_time": "123"}),
    make_token(extra={"exp": "9999999999"}),
    make_token(key="secreto-hmac-de-32-bytes-o-mas-xxxxxxxx", alg="HS256"),
])
def test_token_invalido_401(c, usuarios, token):
    r = c.get("/consulta", headers=bearer(token))
    assert r.status_code == 401 and r.json()["error"] == "AUTH_INVALID"


def test_alg_none_401(c, usuarios):
    token = jwt.encode({"sub": "uid-admin", "aud": PROJECT_ID}, None, algorithm="none", headers={"kid": KID})
    r = c.get("/consulta", headers=bearer(token))
    assert r.status_code == 401


# --- 403 / éxito ---------------------------------------------------------------------
def test_uid_sin_registro_403(c, usuarios):
    r = c.get("/consulta", headers=bearer(make_token("uid-desconocido")))
    assert r.status_code == 403 and r.json()["error"] == "FORBIDDEN"


def test_consulta_en_ruta_de_consulta_ok_y_en_admin_403(c, usuarios):
    h = bearer(make_token("uid-consulta"))
    assert c.get("/consulta", headers=h).json() == {"uid": "uid-consulta", "rol": "consulta"}
    r = c.get("/admin", headers=h)
    assert r.status_code == 403 and r.json()["error"] == "FORBIDDEN"


def test_administrador_accede_a_ambas(c, usuarios):
    h = bearer(make_token("uid-admin"))
    assert c.get("/admin", headers=h).status_code == 200
    assert c.get("/consulta", headers=h).json()["rol"] == "administrador"


def test_claims_de_rol_del_token_se_ignoran(c, usuarios):
    token = make_token("uid-consulta", extra={"rol": "administrador", "role": "administrador", "admin": True})
    assert c.get("/admin", headers=bearer(token)).status_code == 403


def test_rol_se_consulta_en_cada_peticion(c, usuarios, session):
    h = bearer(make_token("uid-consulta"))
    assert c.get("/admin", headers=h).status_code == 403
    u = session.query(Usuario).filter_by(firebase_uid="uid-consulta").one()
    u.rol = "administrador"
    session.commit()
    assert c.get("/admin", headers=h).status_code == 200


# --- 503 -----------------------------------------------------------------------------
def test_certificados_inalcanzables_503(app_prueba, certs, usuarios):
    certs.fail = True
    r = TestClient(app_prueba).get("/consulta", headers=bearer(make_token("uid-admin")))
    assert r.status_code == 503 and r.json()["error"] == "AUTH_UNAVAILABLE"


def test_bd_no_configurada_503(app_prueba):
    app_prueba.dependency_overrides[get_session_factory] = lambda: None
    r = TestClient(app_prueba).get("/consulta", headers=bearer(make_token("uid-admin")))
    assert r.status_code == 503 and r.json()["error"] == "DEPENDENCY_UNAVAILABLE"


def test_error_de_bd_503(app_prueba):
    from sqlalchemy.exc import OperationalError

    def roto():
        raise OperationalError("x", {}, Exception("secreto-de-conexion"))

    class Fabrica:
        def __call__(self):
            roto()

    app_prueba.dependency_overrides[get_session_factory] = lambda: Fabrica()
    r = TestClient(app_prueba).get("/consulta", headers=bearer(make_token("uid-admin")))
    assert r.status_code == 503 and r.json()["error"] == "DEPENDENCY_UNAVAILABLE"
    assert "secreto" not in r.text


def test_sin_firebase_project_id_503(monkeypatch, session_factory):
    monkeypatch.delenv("FIREBASE_PROJECT_ID", raising=False)
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/x")
    def x(u: CurrentUser = Depends(get_current_user)):
        return {}

    app.dependency_overrides[get_session_factory] = lambda: session_factory
    r = TestClient(app).get("/x", headers=bearer("cualquiera"))
    assert r.status_code == 503 and r.json()["error"] == "AUTH_UNAVAILABLE"
    # y sin encabezado sigue siendo 401 (se evalúa antes)
    assert TestClient(app).get("/x").status_code == 401


# --- Rutas productivas protegidas ------------------------------------------------------
def test_rutas_de_consulta_protegidas_y_sin_rutas_extra(client, monkeypatch):
    monkeypatch.delenv("FIREBASE_PROJECT_ID", raising=False)
    for ruta in ("/api/v1/localidades", "/api/v1/fuentes", "/api/v1/indicadores", "/api/v1/localidades/110070001?periodo=2020",
                 "/api/v1/comparaciones?localidad_a=110070001&localidad_b=110070143&periodo=2020"):
        assert client.get(ruta).status_code == 401, ruta
        r = client.get(ruta, headers=bearer(make_token("uid-admin")))  # sin FIREBASE_PROJECT_ID: fail-closed
        assert r.status_code == 503 and r.json()["error"] == "AUTH_UNAVAILABLE", ruta
    paths = client.get("/openapi.json").json()["paths"]
    assert {p for p in paths if "/admin/" not in p} == {
        "/api/v1/health", "/api/v1/ready", "/api/v1/localidades", "/api/v1/localidades/{cvegeo}",
        "/api/v1/comparaciones", "/api/v1/fuentes", "/api/v1/indicadores", "/health", "/ready",
        "/api/v1/fichas/localidades/{cvegeo}/pdf", "/api/v1/fichas/comparacion/pdf"}
    # las rutas administrativas (T09) existen solo bajo /api/v1/admin y exigen rol administrador
    assert {p for p in paths if "/admin/" in p} == {
        "/api/v1/admin/localidades", "/api/v1/admin/localidades/{cvegeo}", "/api/v1/admin/indicadores",
        "/api/v1/admin/indicadores/{clave}", "/api/v1/admin/fuentes", "/api/v1/admin/fuentes/{codigo}",
        "/api/v1/admin/observaciones", "/api/v1/admin/observaciones/{cvegeo}/{indicador}/{periodo}",
        "/api/v1/admin/importaciones/observaciones"}
