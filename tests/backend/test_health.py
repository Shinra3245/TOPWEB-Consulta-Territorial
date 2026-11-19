"""Pruebas del endpoint de salud (Health Check)."""

from fastapi.testclient import TestClient


def test_health_v1_returns_200(client: TestClient) -> None:
    """Verifica que /api/v1/health responda 200 con el contrato JSON exacto."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    data = response.json()
    assert data == {
        "status": "ok",
        "service": "consulta-territorial",
        "stage": "base",
    }


def test_health_root_alias_returns_200(client: TestClient) -> None:
    """Verifica que el alias raíz /health también responda 200 con el mismo contrato."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "consulta-territorial",
        "stage": "base",
    }
