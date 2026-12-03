"""Acceso a PostgreSQL con SQLAlchemy.

El motor se crea de forma perezosa a partir de `DATABASE_URL`; importar este módulo no
abre conexiones. Sin configuración, `get_session_factory()` devuelve None.
"""

from __future__ import annotations

from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_database_url


@lru_cache(maxsize=4)
def _engine_for(url: str) -> Engine:
    return create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 5})


def get_engine() -> Engine | None:
    url = get_database_url()
    return _engine_for(url) if url else None


def get_session_factory() -> "sessionmaker[Session] | None":
    """Fábrica de sesiones, o None si DATABASE_URL no está configurada."""
    engine = get_engine()
    return sessionmaker(engine, expire_on_commit=False) if engine is not None else None
