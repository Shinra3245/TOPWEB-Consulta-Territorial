"""Pruebas de la sonda de preparación (Readiness probe)."""

from fastapi.testclient import TestClient


def test_ready_v1_returns_503(client: TestClient) -> None:
    """Verifica que /api/v1/ready retorne 503 mientras BD y Auth no estén configuradas."""
    response = client.get("/api/v1/ready")
    assert response.status_code == 503
    data = response.json()
    assert data["error"] == "NOT_CONFIGURED"
    assert "no configuradas" in data["message"].lower()

    # La respuesta 503 NO debe afirmar falsamente que BD o Auth fueron verificadas
    assert "verificad" not in data["message"].lower()


def test_ready_root_alias_returns_503(client: TestClient) -> None:
    """Verifica que el alias raíz /ready también retorne 503 controlado."""
    response = client.get("/ready")
    assert response.status_code == 503
    data = response.json()
    assert data["error"] == "NOT_CONFIGURED"
    assert "no configuradas" in data["message"].lower()
    assert "verificad" not in data["message"].lower()
