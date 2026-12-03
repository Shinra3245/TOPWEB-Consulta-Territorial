"""Readiness y permisos contra la configuración real del proceso.

Las pruebas marcadas `pg` requieren TEST_DATABASE_URL (PostgreSQL real y desechable).
Identidad: solo se comprueba configuración; Firebase NO se contacta.
"""

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.core.auth import CurrentUser, FirebaseTokenVerifier, get_token_verifier, require_role
from app.core.errors import register_exception_handlers
from app.models import Usuario

from .conftest import USING_POSTGRES
from .firebase_helpers import PROJECT_ID, FakeCertificates, make_token

pg = pytest.mark.skipif(not USING_POSTGRES, reason="requiere TEST_DATABASE_URL (PostgreSQL real)")
SECRETO = "contrasena-secreta-xyz"


def ready(client, path="/api/v1/ready"):
    return client.get(path)


def test_sin_base_pero_con_identidad(client, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("FIREBASE_PROJECT_ID", PROJECT_ID)
    r = ready(client)
    assert r.status_code == 503 and r.json()["error"] == "NOT_CONFIGURED"
    assert "base de datos" in r.json()["message"]


def test_sin_identidad_o_identidad_invalida(client, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"postgresql://u:{SECRETO}@127.0.0.1:1/db")
    for valor in ("", "MAYUS", "con espacios", "x"):
        monkeypatch.setenv("FIREBASE_PROJECT_ID", valor)
        r = ready(client)
        assert r.status_code == 503 and r.json()["error"] == "NOT_CONFIGURED", valor
        assert "identidad" in r.json()["message"].lower()


def test_url_no_postgres_cuenta_como_no_configurada(client, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"mysql://u:{SECRETO}@h/db")
    monkeypatch.setenv("FIREBASE_PROJECT_ID", PROJECT_ID)
    r = ready(client)
    assert r.status_code == 503 and r.json()["error"] == "NOT_CONFIGURED"
    assert SECRETO not in r.text


def test_base_inalcanzable_503_sin_filtrar_secretos(client, monkeypatch, caplog):
    monkeypatch.setenv("DATABASE_URL", f"postgresql://usuario:{SECRETO}@127.0.0.1:1/db")
    monkeypatch.setenv("FIREBASE_PROJECT_ID", PROJECT_ID)
    for path in ("/api/v1/ready", "/ready"):
        r = ready(client, path)
        assert r.status_code == 503 and r.json()["error"] == "DEPENDENCY_UNAVAILABLE"
        assert SECRETO not in r.text and "127.0.0.1" not in r.text
    assert SECRETO not in caplog.text


@pg
def test_listo_con_postgresql_real_migrado(client, db_engine, monkeypatch):
    monkeypatch.setenv("FIREBASE_PROJECT_ID", PROJECT_ID)
    for path in ("/api/v1/ready", "/ready"):
        r = ready(client, path)
        assert r.status_code == 200
        assert r.json() == {
            "status": "ready",
            "checks": {"database": "ok", "identity_configured": "ok", "identity_verified": False, "identity": "ok"},
        }


@pg
def test_postgresql_sin_migrar_503(client, db_engine, monkeypatch):
    from sqlalchemy import text

    monkeypatch.setenv("FIREBASE_PROJECT_ID", PROJECT_ID)
    with db_engine.begin() as conn:
        conn.execute(text("DROP TABLE alembic_version"))
    r = ready(client)
    assert r.status_code == 503 and r.json()["error"] == "DEPENDENCY_UNAVAILABLE"


@pg
def test_postgresql_revision_distinta_503(client, db_engine, monkeypatch):
    from sqlalchemy import text

    monkeypatch.setenv("FIREBASE_PROJECT_ID", PROJECT_ID)
    with db_engine.begin() as conn:
        conn.execute(text("UPDATE alembic_version SET version_num = '9999'"))
    assert ready(client).status_code == 503


@pg
def test_permisos_contra_postgresql_real_por_configuracion_del_proceso(db_engine, monkeypatch, session):
    """get_current_user sin sustituir la sesión: usa DATABASE_URL real; Firebase simulado."""
    monkeypatch.setenv("FIREBASE_PROJECT_ID", PROJECT_ID)
    session.add_all([
        Usuario(firebase_uid="uid-c", nombre="C", correo="c@e.com", rol="consulta"),
        Usuario(firebase_uid="uid-a", nombre="A", correo="a@e.com", rol="administrador"),
    ])
    session.commit()
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/admin")
    def admin(u: CurrentUser = Depends(require_role("administrador"))):
        return {"rol": u.rol}

    app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
    c = TestClient(app)
    h = lambda uid: {"Authorization": f"Bearer {make_token(uid)}"}
    assert c.get("/admin").status_code == 401
    assert c.get("/admin", headers={"Authorization": "Bearer x.y.z"}).status_code == 401
    assert c.get("/admin", headers=h("uid-c")).status_code == 403
    assert c.get("/admin", headers=h("uid-nadie")).status_code == 403
    assert c.get("/admin", headers=h("uid-a")).json() == {"rol": "administrador"}


# --- Fallos controlados (nunca 500, nunca secretos) ------------------------------------
def _env(monkeypatch, url):
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("FIREBASE_PROJECT_ID", PROJECT_ID)


def test_url_malformada_503_controlado(client, monkeypatch):
    _env(monkeypatch, f"postgresql://u:{SECRETO}@:::/db")
    for path in ("/api/v1/ready", "/ready"):
        r = ready(client, path)
        assert r.status_code == 503 and r.json()["error"] in {"DEPENDENCY_UNAVAILABLE", "NOT_CONFIGURED"}
        assert SECRETO not in r.text


def test_migraciones_ilegibles_503_controlado(client, monkeypatch, caplog):
    import app.core.readiness as rd

    _env(monkeypatch, f"postgresql://u:{SECRETO}@127.0.0.1:1/db")

    def roto():
        raise RuntimeError(f"/ruta/secreta {SECRETO}")

    monkeypatch.setattr(rd, "expected_head", roto)
    r = ready(client)
    assert r.status_code == 503 and r.json()["error"] == "DEPENDENCY_UNAVAILABLE"
    assert SECRETO not in r.text and "/ruta/secreta" not in r.text and SECRETO not in caplog.text


def test_error_inesperado_del_controlador_503(client, monkeypatch, caplog):
    import app.core.readiness as rd

    _env(monkeypatch, f"postgresql://u:{SECRETO}@127.0.0.1:1/db")

    def roto():
        raise ImportError(f"controlador {SECRETO}")

    monkeypatch.setattr(rd, "get_engine", roto)
    r = ready(client)
    assert r.status_code == 503 and r.json()["error"] == "DEPENDENCY_UNAVAILABLE"
    assert SECRETO not in r.text and SECRETO not in caplog.text


def test_cabeza_unica_de_migracion():
    from app.core.readiness import expected_head

    assert expected_head() == "0001"


@pg
def test_varias_filas_en_alembic_version_503(client, db_engine, monkeypatch):
    from sqlalchemy import text

    monkeypatch.setenv("FIREBASE_PROJECT_ID", PROJECT_ID)
    with db_engine.begin() as conn:
        conn.execute(text("ALTER TABLE alembic_version DROP CONSTRAINT alembic_version_pkc"))
        conn.execute(text("INSERT INTO alembic_version VALUES ('otra')"))
    assert ready(client).status_code == 503
