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


# --- Base de datos para pruebas de integridad -----------------------------------------
# Por defecto SQLite en memoria (create_all; simulación, NO es PostgreSQL). Si existe
# TEST_DATABASE_URL (PostgreSQL desechable), se aplica la migración Alembic real.
import os  # noqa: E402

from sqlalchemy import create_engine, event, text  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.models import Base  # noqa: E402

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "").strip()
USING_POSTGRES = bool(TEST_DATABASE_URL)


def alembic_config():
    from alembic.config import Config

    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    return cfg


@pytest.fixture
def db_engine(monkeypatch):
    if USING_POSTGRES:
        from alembic import command

        from app.core.config import normalize_database_url

        url = normalize_database_url(TEST_DATABASE_URL)
        monkeypatch.setenv("DATABASE_URL", url)
        engine = create_engine(url)
        with engine.begin() as conn:
            conn.execute(text("DROP SCHEMA public CASCADE"))
            conn.execute(text("CREATE SCHEMA public"))
        command.upgrade(alembic_config(), "head")
        yield engine
        engine.dispose()
    else:
        engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})

        @event.listens_for(engine, "connect")
        def _fk(dbapi_conn, _record):
            dbapi_conn.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(engine)
        yield engine
        engine.dispose()


@pytest.fixture
def session_factory(db_engine):
    return sessionmaker(db_engine, expire_on_commit=False)


@pytest.fixture
def session(session_factory):
    with session_factory() as s:
        yield s
