"""Rutas para el catálogo y consulta de localidades.

En la etapa base este endpoint opera de manera fail-closed: retorna HTTP 503
y NUNCA expone catálogos ficticios en producción.
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from app.schemas.common import NotConfiguredResponse

router = APIRouter(tags=["localidades"])


@router.get(
    "/localidades",
    response_model=NotConfiguredResponse,
    status_code=503,
    responses={
        503: {
            "model": NotConfiguredResponse,
            "description": "El catálogo de localidades no está configurado en esta fase base.",
        }
    },
)
def get_localidades() -> JSONResponse:
    """Consulta del catálogo de localidades de Celaya.

    En la etapa base retorna HTTP 503 NOT_CONFIGURED. No expone datos simulados ni ficticios.
    La persistencia y carga de las 20 localidades se integrará en las fases B2/B3.
    """
    return JSONResponse(
        status_code=503,
        content={
            "error": "NOT_CONFIGURED",
            "message": "El catálogo de localidades no está configurado en esta fase base. Requiere base de datos.",
        },
    )
