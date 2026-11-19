"""Endpoint público de salud del servicio (Health Check).

Procedencia: Adaptado de ATLAS (commit 9047da8, backend/app/api/health.py).
Retorna el estado del servicio en la etapa base con código HTTP 200.
"""

from __future__ import annotations

from fastapi import APIRouter
from app.core.config import SERVICE_NAME, STAGE
from app.schemas.common import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, status_code=200)
def get_health() -> HealthResponse:
    """Verificación básica de salud del proceso."""
    return HealthResponse(
        status="ok",
        service=SERVICE_NAME,
        stage=STAGE,
    )
