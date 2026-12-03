"""Esquemas de respuesta de la API de consulta (catálogo, fuentes, detalle y comparación)."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.fuente import FuenteRead
from app.schemas.localidad import LocalidadRead
from app.schemas.observacion import ObservacionRead


class IndicadorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    clave: str = Field(..., min_length=1, max_length=50)
    descripcion: str = Field(..., min_length=1)
    unidad: str = Field(..., min_length=1, max_length=100)
    universo: str = Field(..., min_length=1)


class ObservacionDetalle(ObservacionRead):
    """Lectura con unidad y universo copiados del indicador (obligatorios)."""

    universo: str = Field(..., min_length=1)
    nota: Optional[str] = None


class LocalidadesResponse(BaseModel):
    localidades: list[LocalidadRead]


class IndicadoresResponse(BaseModel):
    indicadores: list[IndicadorRead]


class FuentesResponse(BaseModel):
    fuentes: list[FuenteRead]


class LocalidadDetalle(BaseModel):
    model_config = ConfigDict(extra="forbid")

    periodo: int
    localidad: LocalidadRead
    observaciones: list[ObservacionDetalle]
    fuentes: list[FuenteRead]


class IndicadorComparado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    indicador: IndicadorRead
    a: Optional[ObservacionDetalle]
    b: Optional[ObservacionDetalle]


class Comparacion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    periodo: int
    localidad_a: LocalidadRead
    localidad_b: LocalidadRead
    indicadores: list[IndicadorComparado]
    fuentes: list[FuenteRead]
