"""Catálogo y fuentes ya no son scaffolds (T07): sin credenciales responden 401, nunca datos.

Las pruebas de lectura con permisos están en test_api_consulta.py.
"""

from fastapi.testclient import TestClient


def test_localidades_sin_token_401_sin_datos(client: TestClient) -> None:
    response = client.get("/api/v1/localidades")
    assert response.status_code == 401
    data = response.json()
    assert data["error"] == "AUTH_REQUIRED"
    assert "localidades" not in data and not isinstance(data, list)


def test_fuentes_sin_token_401_sin_datos(client: TestClient) -> None:
    response = client.get("/api/v1/fuentes")
    assert response.status_code == 401
    data = response.json()
    assert data["error"] == "AUTH_REQUIRED"
    assert "fuentes" not in data and not isinstance(data, list)
