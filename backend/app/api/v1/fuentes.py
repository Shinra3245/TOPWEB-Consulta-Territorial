"""Catálogo de fuentes documentales (solo lectura; roles consulta/administrador)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.v1.consulta_deps import RESPUESTAS_AUTH, get_session
from app.repositories import consulta as repo
from app.schemas.consulta import FuentesResponse

router = APIRouter(tags=["fuentes"])


@router.get("/fuentes", response_model=FuentesResponse, responses=RESPUESTAS_AUTH)
def get_fuentes(session: Session = Depends(get_session)):
    return {"fuentes": repo.listar_fuentes(session)}
