"""Pruebas de endpoints no configurados (localidades y fuentes).

Verifica que respondan 503 controlado con error NOT_CONFIGURED
y que NUNCA expongan un catálogo ficticio público.
"""

from fastapi.testclient import TestClient


def test_localidades_endpoint_returns_503_not_configured(client: TestClient) -> None:
    """Verifica que /api/v1/localidades falle con 503 controlado sin exponer datos falsos."""
    response = client.get("/api/v1/localidades")
    assert response.status_code == 503
    data = response.json()
    assert data["error"] == "NOT_CONFIGURED"
    assert "localidades" in data["message"].lower()

    # NUNCA debe devolver una lista o catálogo ficticio
    assert not isinstance(data, list)
    assert "items" not in data
    assert "data" not in data


def test_fuentes_endpoint_returns_503_not_configured(client: TestClient) -> None:
    """Verifica que /api/v1/fuentes falle con 503 controlado."""
    response = client.get("/api/v1/fuentes")
    assert response.status_code == 503
    data = response.json()
    assert data["error"] == "NOT_CONFIGURED"
    assert "fuentes" in data["message"].lower()

    # NUNCA debe devolver una lista ficticia
    assert not isinstance(data, list)
    assert "items" not in data
