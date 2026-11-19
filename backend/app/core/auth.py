"""Módulo de autenticación fail-closed para TOPWEB Consulta Territorial.

Procedencia: Adaptado de ATLAS (commit 9047da8, backend/app/core/auth.py).
En la etapa actual ('base'), los servicios de Firebase Authentication y persistencia
de roles en PostgreSQL no están inicializados. Este módulo opera en modo fail-closed:
no acepta tokens arbitrarios, tokens falsos ni desvíos (auth bypass).
"""

from __future__ import annotations

import os
from typing import Optional

from fastapi import Header

from app.core.errors import APIError
from app.core.logging import get_logger

logger = get_logger("auth")


def verify_authorization_header(
    authorization: Optional[str] = Header(None, description="Token Bearer de autenticación")
) -> str:
    """Verifica el encabezado Authorization de forma fail-closed.

    Reglas de la etapa base:
    1. Si no hay encabezado -> 401 AUTH_REQUIRED
    2. Si el formato no es 'Bearer <token>' -> 401 AUTH_INVALID
    3. Si se proporciona cualquier token (incluyendo simulados o bypass) -> 503 AUTH_UNAVAILABLE
       ya que el proyecto independiente de Firebase y los roles de PostgreSQL no están configurados.
       NUNCA acepta tokens falsos ni concede bypass.
    """
    if not authorization:
        raise APIError(
            status_code=401,
            error="AUTH_REQUIRED",
            message="Se requiere autenticación para acceder a este recurso.",
        )

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise APIError(
            status_code=401,
            error="AUTH_INVALID",
            message="El encabezado de autorización debe tener el formato 'Bearer <token>'.",
        )

    # Verificación de configuración de Firebase en el entorno
    firebase_project = os.environ.get("FIREBASE_PROJECT_ID", "").strip()
    if not firebase_project:
        logger.warning("auth_attempt_rejected: Firebase no configurado en etapa base")
        raise APIError(
            status_code=503,
            error="AUTH_UNAVAILABLE",
            message="El servicio de autenticación no está configurado en esta etapa base.",
        )

    # Si en el futuro existe configuración, aquí se verificará criptográficamente el token con Firebase
    # En esta etapa base, fail-closed permanente para evitar aceptar tokens espurios
    raise APIError(
        status_code=503,
        error="AUTH_UNAVAILABLE",
        message="Verificación de identidad no implementada en la etapa base.",
    )
