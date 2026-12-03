"""Catálogo, detalle y comparación de localidades (solo lectura; roles consulta/administrador)."""

from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Path, Query
from pydantic import AfterValidator

from app.schemas.admin import sin_nul
from sqlalchemy.orm import Session

from app.api.v1.consulta_deps import RESPUESTAS_AUTH, get_session
from app.core.errors import APIError
from app.repositories import consulta as repo
from app.schemas.common import ErrorResponse
from app.schemas.consulta import Comparacion, IndicadorComparado, LocalidadDetalle, LocalidadesResponse

router = APIRouter(tags=["consulta"])

Cvegeo = Annotated[str, Path(pattern=r"^[0-9]{9}$", description="CVEGEO de nueve dígitos (con ceros).")]
CvegeoQ = Annotated[str, Query(pattern=r"^[0-9]{9}$")]
Periodo = Annotated[int, Query(ge=1900, le=2100, description="Año de los datos; obligatorio.")]
NO_ENCONTRADO = {404: {"model": ErrorResponse, "description": "Localidad inexistente (NOT_FOUND) o periodo sin observaciones (PERIODO_NOT_FOUND)."}}


def _localidad_o_404(session: Session, cvegeo: str):
    loc = repo.localidad_por_cvegeo(session, cvegeo)
    if loc is None:
        raise APIError(404, "NOT_FOUND", "La localidad no existe.")
    return loc


def _periodo_o_404(session: Session, periodo: int) -> None:
    if not repo.periodo_existe(session, periodo):
        raise APIError(404, "PERIODO_NOT_FOUND", "No hay observaciones para el periodo solicitado.")


@router.get("/localidades", response_model=LocalidadesResponse, responses=RESPUESTAS_AUTH)
def get_localidades(
    q: Annotated[Optional[str], Query(min_length=1, max_length=100, description="Búsqueda parcial por nombre o CVEGEO, sin distinguir mayúsculas ni acentos."), AfterValidator(sin_nul)] = None,
    session: Session = Depends(get_session),
):
    return {"localidades": repo.listar_localidades(session, q)}


def armar_detalle(session: Session, cvegeo: str, periodo: int) -> dict:
    """Solo las filas que existen para esa localidad y periodo (no se materializan faltantes)."""
    loc = _localidad_o_404(session, cvegeo)
    _periodo_o_404(session, periodo)
    filas = repo.observaciones_de(session, loc.id, periodo)
    fuentes = {f.codigo: f for _, _, f in filas}
    return {
        "periodo": periodo,
        "localidad": repo.localidad_a_schema(loc),
        "observaciones": [repo.observacion_a_schema(o, i, f) for o, i, f in filas],
        "fuentes": [repo.fuente_a_schema(fuentes[c]) for c in sorted(fuentes)],
    }


def armar_comparacion(session: Session, localidad_a: str, localidad_b: str, periodo: int) -> dict:
    """Valores de A y B lado a lado. Sin porcentajes, diferencias ni ganador."""
    if localidad_a == localidad_b:
        raise APIError(400, "INVALID_COMPARISON", "Las localidades A y B deben ser distintas.")
    a = _localidad_o_404(session, localidad_a)
    b = _localidad_o_404(session, localidad_b)
    _periodo_o_404(session, periodo)
    por_a = {i.id: (o, i, f) for o, i, f in repo.observaciones_de(session, a.id, periodo)}
    por_b = {i.id: (o, i, f) for o, i, f in repo.observaciones_de(session, b.id, periodo)}
    indicadores, fuentes = [], {}
    for ind in repo.listar_indicadores(session):
        lado = []
        for filas in (por_a, por_b):
            fila = filas.get(ind.id)
            if fila:
                fuentes[fila[2].codigo] = fila[2]
            lado.append(repo.observacion_a_schema(*fila) if fila else None)
        indicadores.append(IndicadorComparado(indicador=repo.indicador_a_schema(ind), a=lado[0], b=lado[1]))
    return {
        "periodo": periodo,
        "localidad_a": repo.localidad_a_schema(a),
        "localidad_b": repo.localidad_a_schema(b),
        "indicadores": indicadores,
        "fuentes": [repo.fuente_a_schema(fuentes[c]) for c in sorted(fuentes)],
    }


@router.get(
    "/localidades/{cvegeo}",
    response_model=LocalidadDetalle,
    responses={**RESPUESTAS_AUTH, **NO_ENCONTRADO},
)
def get_localidad(cvegeo: Cvegeo, periodo: Periodo, session: Session = Depends(get_session)):
    return armar_detalle(session, cvegeo, periodo)


@router.get(
    "/comparaciones",
    response_model=Comparacion,
    responses={
        **RESPUESTAS_AUTH,
        **NO_ENCONTRADO,
        400: {"model": ErrorResponse, "description": "Las localidades A y B son la misma (INVALID_COMPARISON)."},
    },
)
def get_comparacion(
    localidad_a: CvegeoQ,
    localidad_b: CvegeoQ,
    periodo: Periodo,
    session: Session = Depends(get_session),
):
    return armar_comparacion(session, localidad_a, localidad_b, periodo)
