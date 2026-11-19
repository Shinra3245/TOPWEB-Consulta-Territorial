"""Configuración de pytest y fixtures del backend de TOPWEB."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Generator

import pytest
from fastapi.testclient import TestClient

# Asegurar que el directorio backend/ esté en sys.path para imports limpios
ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import create_app  # noqa: E402


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """Cliente HTTP en memoria para pruebas de la API."""
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
