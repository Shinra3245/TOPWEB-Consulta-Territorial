"""Configuración de la API mediante variables del entorno.

Procedencia: Adaptado de ATLAS (commit 9047da8, backend/app/core/config.py).
Reemplaza parámetros del motor analítico por el contrato TOPWEB Consulta Territorial.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

SYSTEM_NAME = "TOPWEB - Consulta Territorial"
SERVICE_NAME = "consulta-territorial"
STAGE = "base"
API_VERSION = "0.1.0"
API_V1_PREFIX = "/api/v1"

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8018

# En desarrollo Vite corre en http://127.0.0.1:5188 o http://localhost:5188
DEV_CORS_ORIGINS: List[str] = [
    "http://localhost:5188",
    "http://127.0.0.1:5188",
]


def load_local_env() -> None:
    """Carga variables desde `backend/.env` si existe, sin sobreescribir el entorno."""
    if os.environ.get("TOPWEB_ENV") == "production":
        return
    path = Path(__file__).resolve().parents[2] / ".env"
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not key or key in os.environ:
            continue
        os.environ[key] = value.strip().strip('"').strip("'")


load_local_env()


def get_cors_origins() -> List[str]:
    """Obtiene orígenes CORS permitidos según entorno y variables de configuración."""
    env = os.environ.get("TOPWEB_ENV", "development").lower()
    origins: List[str] = [] if env == "production" else list(DEV_CORS_ORIGINS)

    extra = os.environ.get("TOPWEB_CORS_ORIGINS", "")
    for item in extra.split(","):
        origin = item.strip()
        if origin and origin not in origins and origin != "*":
            origins.append(origin)
    return origins


@dataclass
class Settings:
    system_name: str = SYSTEM_NAME
    service_name: str = SERVICE_NAME
    stage: str = STAGE
    api_version: str = API_VERSION
    api_v1_prefix: str = API_V1_PREFIX
    host: str = os.environ.get("TOPWEB_HOST", DEFAULT_HOST)
    port: int = int(os.environ.get("TOPWEB_PORT", str(DEFAULT_PORT)))
    env: str = os.environ.get("TOPWEB_ENV", "development").lower()
    cors_origins: List[str] = field(default_factory=get_cors_origins)


def get_settings() -> Settings:
    return Settings(
        host=os.environ.get("TOPWEB_HOST", DEFAULT_HOST),
        port=int(os.environ.get("TOPWEB_PORT", str(DEFAULT_PORT))),
        env=os.environ.get("TOPWEB_ENV", "development").lower(),
        cors_origins=get_cors_origins(),
    )


# --- Persistencia e identidad (T05) -------------------------------------------------
# Se leen en el momento de uso (no al importar) para que las pruebas y el arranque sin
# configuración sigan funcionando. Nunca se registran sus valores.

def normalize_database_url(raw: str) -> str:
    """Valida que sea PostgreSQL y fija el controlador psycopg 3.

    Lanza ValueError con un mensaje sin el valor recibido (puede contener credenciales).
    """
    url = (raw or "").strip()
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    if url.startswith("postgresql+psycopg://"):
        return url
    raise ValueError("DATABASE_URL debe usar el esquema postgresql:// (PostgreSQL).")


def get_database_url() -> str | None:
    """URL normalizada de PostgreSQL, o None si no está configurada."""
    raw = os.environ.get("DATABASE_URL", "").strip()
    return normalize_database_url(raw) if raw else None


def get_firebase_project_id() -> str | None:
    value = os.environ.get("FIREBASE_PROJECT_ID", "").strip()
    return value or None
