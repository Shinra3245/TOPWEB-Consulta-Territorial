"""Pruebas de configuración y políticas CORS orientadas al frontend Vite."""

import os
from unittest import mock

from fastapi.testclient import TestClient

from app.core.config import DEFAULT_PORT, DEV_CORS_ORIGINS, get_cors_origins, get_settings


def test_default_configuration() -> None:
    """Verifica los valores por defecto de la configuración."""
    settings = get_settings()
    assert settings.port == DEFAULT_PORT
    assert settings.port == 8018
    assert settings.host == "127.0.0.1"
    assert settings.service_name == "consulta-territorial"
    assert settings.stage == "base"
    assert "http://localhost:5188" in settings.cors_origins
    assert "http://127.0.0.1:5188" in settings.cors_origins


def test_custom_cors_origins_parsing() -> None:
    """Verifica que se puedan añadir orígenes mediante la variable de entorno."""
    with mock.patch.dict(os.environ, {"TOPWEB_CORS_ORIGINS": "http://192.168.1.50:5188, https://app.example.com"}):
        origins = get_cors_origins()
        assert "http://192.168.1.50:5188" in origins
        assert "https://app.example.com" in origins
        # Los orígenes base siguen estando presentes en desarrollo
        assert "http://localhost:5188" in origins


def test_cors_preflight_options(client: TestClient) -> None:
    """Verifica que el preflight OPTIONS responda con los encabezados CORS adecuados."""
    headers = {
        "Origin": "http://localhost:5188",
        "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "Content-Type",
    }
    response = client.options("/api/v1/health", headers=headers)
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5188"
