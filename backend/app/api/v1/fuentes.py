"""Rutas para el catálogo de fuentes documentales oficiales.

En la etapa base este endpoint opera de manera fail-closed: retorna HTTP 503.
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from app.schemas.common import NotConfiguredResponse

router = APIRouter(tags=["fuentes"])


@router.get(
    "/fuentes",
    response_model=NotConfiguredResponse,
    status_code=503,
    responses={
        503: {
            "model": NotConfiguredResponse,
            "description": "El catálogo de fuentes no está configurado en esta fase base.",
        }
    },
)
def get_fuentes() -> JSONResponse:
    """Consulta de fuentes documentales oficiales de datos.

    En la etapa base retorna HTTP 503 NOT_CONFIGURED. La persistencia y registro
    de fuentes se integrará en la fase B3.
    """
    return JSONResponse(
        status_code=503,
        content={
            "error": "NOT_CONFIGURED",
            "message": "El catálogo de fuentes no está configurado en esta fase base. Requiere base de datos.",
        },
    )
