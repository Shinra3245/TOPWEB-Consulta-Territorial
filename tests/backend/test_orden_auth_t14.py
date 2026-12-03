"""T14: orden de las dependencias de autenticación sin FIREBASE_PROJECT_ID (sin overrides)."""
from fastapi.testclient import TestClient

from app.main import create_app


def _cliente(monkeypatch):
    monkeypatch.delenv("FIREBASE_PROJECT_ID", raising=False)
    return TestClient(create_app())


def test_sin_cabecera_es_401_auth_required_aunque_falte_el_project_id(monkeypatch):
    r = _cliente(monkeypatch).get("/api/v1/localidades")
    assert r.status_code == 401 and r.json()["error"] == "AUTH_REQUIRED"


def test_con_token_y_sin_project_id_es_503_auth_unavailable(monkeypatch):
    r = _cliente(monkeypatch).get("/api/v1/localidades", headers={"Authorization": "Bearer x.y.z"})
    assert r.status_code == 503 and r.json()["error"] == "AUTH_UNAVAILABLE"
