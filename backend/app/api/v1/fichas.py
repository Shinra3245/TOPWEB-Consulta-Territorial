"""Fichas PDF (solo lectura; roles consulta/administrador). Los errores son siempre JSON."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.v1.consulta_deps import RESPUESTAS_AUTH, get_session
from app.api.v1.localidades import NO_ENCONTRADO, Cvegeo, CvegeoQ, Periodo, armar_comparacion, armar_detalle
from app.repositories import consulta as repo
from app.schemas.common import ErrorResponse
from app.services import fichas

router = APIRouter(prefix="/fichas", tags=["fichas"])

PDF_OK = {
    200: {
        "description": "PDF generado en el servidor.",
        "content": {"application/pdf": {"schema": {"type": "string", "format": "binary"}}},
    },
    500: {"model": ErrorResponse, "description": "Fallo inesperado al generar el PDF (INTERNAL_ERROR)."},
}


def _pdf(contenido: bytes, nombre: str) -> Response:
    return Response(
        content=contenido,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"', "Cache-Control": "no-store"},
    )


@router.get("/localidades/{cvegeo}/pdf", response_class=Response, responses={**RESPUESTAS_AUTH, **NO_ENCONTRADO, **PDF_OK})
def get_ficha_localidad(cvegeo: Cvegeo, periodo: Periodo, session: Session = Depends(get_session)):
    detalle = armar_detalle(session, cvegeo, periodo)
    catalogo = [repo.indicador_a_schema(i) for i in repo.listar_indicadores(session)]
    return _pdf(fichas.ficha_localidad(detalle, catalogo), f"ficha-{cvegeo}-{periodo}.pdf")


@router.get(
    "/comparacion/pdf",
    response_class=Response,
    responses={
        **RESPUESTAS_AUTH, **NO_ENCONTRADO, **PDF_OK,
        400: {"model": ErrorResponse, "description": "Las localidades A y B son la misma (INVALID_COMPARISON)."},
    },
)
def get_ficha_comparacion(localidad_a: CvegeoQ, localidad_b: CvegeoQ, periodo: Periodo, session: Session = Depends(get_session)):
    comp = armar_comparacion(session, localidad_a, localidad_b, periodo)
    return _pdf(fichas.ficha_comparacion(comp), f"ficha-comparacion-{localidad_a}-{localidad_b}-{periodo}.pdf")
