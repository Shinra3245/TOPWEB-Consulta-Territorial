"""Comprobación de preparación: PostgreSQL migrado y configuración de identidad.

No devuelve ni registra URLs, credenciales ni mensajes de excepción del controlador.
La identidad solo comprueba que `FIREBASE_PROJECT_ID` esté definido y tenga forma de
projectId; NO contacta a Google ni verifica el proyecto (los certificados se obtienen al
verificar el primer token).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from alembic.script import ScriptDirectory
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_database_url, get_firebase_project_id
from app.core.database import get_engine
from app.core.logging import get_logger

logger = get_logger("readiness")

_PROJECT_ID = re.compile(r"^[a-z][a-z0-9-]{4,28}[a-z0-9]$")
_MIGRATIONS = Path(__file__).resolve().parents[2] / "migrations"


@dataclass(frozen=True)
class Readiness:
    ready: bool
    error: str | None = None  # NOT_CONFIGURED | DEPENDENCY_UNAVAILABLE
    message: str | None = None


def expected_head() -> str:
    script = ScriptDirectory(str(_MIGRATIONS))
    head = script.get_current_head()
    assert head is not None
    return head


def check_readiness() -> Readiness:
    missing = []
    try:
        db_url = get_database_url()
    except ValueError:
        db_url = None
    if not db_url:
        missing.append("base de datos")
    project = get_firebase_project_id()
    if not project or not _PROJECT_ID.match(project):
        missing.append("identidad")
    if missing:
        if len(missing) == 2:
            msg = "Persistencia de base de datos y autenticación no configuradas."
        elif missing == ["base de datos"]:
            msg = "La base de datos no está configurada."
        else:
            msg = "La identidad (Firebase) no está configurada."
        return Readiness(False, "NOT_CONFIGURED", msg)

    try:
        engine = get_engine()
        assert engine is not None
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
        if version != expected_head():
            logger.warning("readiness: esquema no migrado a la revisión esperada")
            return Readiness(False, "DEPENDENCY_UNAVAILABLE", "La base de datos no tiene el esquema migrado.")
    except (SQLAlchemyError, OSError) as exc:
        logger.warning("readiness: base de datos no disponible (%s)", type(exc).__name__)
        return Readiness(False, "DEPENDENCY_UNAVAILABLE", "La base de datos no está disponible.")
    return Readiness(True)
