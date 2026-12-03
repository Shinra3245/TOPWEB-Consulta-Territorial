"""Sonda de preparación (Readiness probe).

200 solo si PostgreSQL responde con el esquema migrado y la identidad está configurada
(solo configuración: no se contacta a Firebase). Sin configuración: 503 NOT_CONFIGURED;
base caída o sin migrar: 503 DEPENDENCY_UNAVAILABLE. No expone URLs ni credenciales.
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core.readiness import check_readiness
from app.schemas.common import ErrorResponse, ReadyResponse

router = APIRouter(tags=["readiness"])


@router.get(
    "/ready",
    response_model=ReadyResponse,
    responses={503: {"model": ErrorResponse, "description": "Dependencias no configuradas o no disponibles."}},
)
def get_ready():
    result = check_readiness()
    if result.ready:
        return ReadyResponse()
    return JSONResponse(status_code=503, content={"error": result.error, "message": result.message})
