"""Pruebas de enrutamiento y captura de errores HTTP."""

from fastapi.testclient import TestClient


def test_unknown_v1_route_returns_404(client: TestClient) -> None:
    """Verifica que una ruta desconocida bajo /api/v1/ devuelva 404 (NUNCA 200)."""
    response = client.get("/api/v1/ruta_inexistente")
    assert response.status_code == 404
    data = response.json()
    assert data["error"] == "NOT_FOUND"
    assert "no encontrado" in data["message"].lower()


def test_unknown_root_route_returns_404(client: TestClient) -> None:
    """Verifica que una ruta inexistente en la raíz devuelva 404 (NUNCA 200)."""
    response = client.get("/ruta_no_definida_totalmente_desconocida")
    assert response.status_code == 404
    data = response.json()
    assert data["error"] == "NOT_FOUND"


def test_method_not_allowed_returns_405(client: TestClient) -> None:
    """Verifica que un método no implementado en un endpoint devuelva 405."""
    response = client.delete("/api/v1/health")
    assert response.status_code == 405
    data = response.json()
    assert data["error"] == "METHOD_NOT_ALLOWED"
