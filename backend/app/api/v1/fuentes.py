"""Catálogos de fuentes e indicadores (solo lectura; roles consulta/administrador)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.v1.consulta_deps import RESPUESTAS_AUTH, get_session
from app.repositories import consulta as repo
from app.schemas.consulta import FuentesResponse, IndicadoresResponse

router = APIRouter(tags=["fuentes"])


@router.get("/fuentes", response_model=FuentesResponse, responses=RESPUESTAS_AUTH)
def get_fuentes(session: Session = Depends(get_session)):
    return {"fuentes": repo.listar_fuentes(session)}


@router.get("/indicadores", response_model=IndicadoresResponse, responses=RESPUESTAS_AUTH)
def get_indicadores(session: Session = Depends(get_session)):
    return {"indicadores": [repo.indicador_a_schema(i) for i in repo.listar_indicadores(session)]}
