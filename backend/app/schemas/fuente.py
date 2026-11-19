"""Esquema Pydantic para la entidad Fuente documental de datos."""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class FuenteBase(BaseModel):
    """Atributos de una fuente documental o estadística."""
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    codigo: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Código identificador único (ej. 'INEGI_ITER_2020').",
    )
    institucion: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Institución responsable (ej. 'Instituto Nacional de Estadística y Geografía').",
    )
    titulo: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Título de la publicación o conjunto de datos.",
    )
    enlace: Optional[str] = Field(
        default=None,
        description="URL o referencia documental verificable.",
    )
    edicion: Optional[str] = Field(
        default=None,
        description="Edición, versión o corte del conjunto de datos.",
    )
    fecha_consulta: Optional[str] = Field(
        default=None,
        description="Fecha real de consulta documental (ISO 8601 o AAAA-MM-DD).",
    )


class FuenteRead(FuenteBase):
    """Esquema de salida de fuentes documentales."""
    pass
