"""Dependencias comunes de las rutas de consulta."""

from __future__ import annotations

from typing import Iterator

from fastapi import Depends
from sqlalchemy.orm import Session, sessionmaker

from app.core.auth import CurrentUser, require_role
from app.core.database import get_session_factory
from app.core.errors import APIError
from app.schemas.common import ErrorResponse

# Roles con acceso de lectura según el contrato.
LECTORES = ("consulta", "administrador")
lector = require_role(*LECTORES)

RESPUESTAS_AUTH = {
    401: {"model": ErrorResponse, "description": "Sin credenciales válidas (AUTH_REQUIRED / AUTH_INVALID)."},
    403: {"model": ErrorResponse, "description": "Usuario sin registro o sin rol suficiente (FORBIDDEN)."},
    422: {"model": ErrorResponse, "description": "Parámetro inválido (VALIDATION_ERROR)."},
    503: {"model": ErrorResponse, "description": "Identidad o base de datos no disponible."},
}


def get_session(
    _user: CurrentUser = Depends(lector),
    factory: "sessionmaker[Session] | None" = Depends(get_session_factory),
) -> Iterator[Session]:
    """Sesión de lectura; solo se abre cuando el usuario ya fue autenticado y autorizado."""
    if factory is None:
        raise APIError(503, "DEPENDENCY_UNAVAILABLE", "La base de datos no está configurada.")
    with factory() as session:
        yield session
