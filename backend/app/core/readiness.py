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
    """Revisión Alembic más reciente del código (una sola cabeza; si no, ValueError)."""
    heads = ScriptDirectory(str(_MIGRATIONS)).get_heads()
    if len(heads) != 1:
        raise ValueError("Se esperaba exactamente una cabeza de migración.")
    return heads[0]


def _no_disponible(motivo: str, mensaje: str) -> Readiness:
    # Solo el motivo/tipo de error; nunca la URL, credenciales ni el texto de la excepción.
    logger.warning("readiness: %s", motivo)
    return Readiness(False, "DEPENDENCY_UNAVAILABLE", mensaje)


def check_readiness() -> Readiness:
    """Nunca lanza: cualquier fallo se traduce en un estado 503 controlado."""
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
        head = expected_head()
    except Exception as exc:  # migraciones del código ilegibles o con varias cabezas
        return _no_disponible(f"migraciones no legibles ({type(exc).__name__})", "No se pudo determinar el esquema esperado.")
    try:
        engine = get_engine()
        if engine is None:
            return Readiness(False, "NOT_CONFIGURED", "La base de datos no está configurada.")
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            versions = {row[0] for row in conn.execute(text("SELECT version_num FROM alembic_version"))}
    except Exception as exc:  # SQLAlchemyError, OSError, ImportError del controlador, etc.
        return _no_disponible(
            f"base de datos no disponible o sin tabla de migraciones ({type(exc).__name__})",
            "La base de datos no está disponible o no está migrada.",
        )
    if versions != {head}:
        return _no_disponible("esquema no migrado a la revisión esperada", "La base de datos no tiene el esquema migrado.")
    return Readiness(True)
