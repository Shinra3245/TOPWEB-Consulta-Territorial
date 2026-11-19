"""Sonda de preparación (Readiness probe).

Retorna HTTP 503 mientras la base de datos PostgreSQL y Firebase Authentication
no estén configuradas. No afirma que los servicios hayan sido verificados o validados.
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from app.schemas.common import NotConfiguredResponse

router = APIRouter(tags=["readiness"])


@router.get(
    "/ready",
    response_model=NotConfiguredResponse,
    status_code=503,
    responses={
        503: {
            "model": NotConfiguredResponse,
            "description": "Servicios de persistencia y autenticación pendientes de configuración.",
        }
    },
)
def get_ready() -> JSONResponse:
    """Verifica si la API está lista para procesar consultas de dominio.

    En la etapa base retorna 503 indicando que la persistencia y la autenticación
    no se encuentran configuradas, sin simular verificaciones inexistentes.
    """
    return JSONResponse(
        status_code=503,
        content={
            "error": "NOT_CONFIGURED",
            "message": "Persistencia de base de datos y autenticación no configuradas en la etapa base.",
        },
    )
