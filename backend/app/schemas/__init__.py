"""Esquemas de validación y transferencia de datos (Pydantic)."""

from app.schemas.common import ErrorResponse, HealthResponse, NotConfiguredResponse
from app.schemas.fuente import FuenteBase, FuenteRead
from app.schemas.localidad import LocalidadBase, LocalidadRead
from app.schemas.observacion import (
    EstadoObservacion,
    IndicadorClave,
    ObservacionBase,
    ObservacionRead,
)

__all__ = [
    "HealthResponse",
    "ErrorResponse",
    "NotConfiguredResponse",
    "LocalidadBase",
    "LocalidadRead",
    "ObservacionBase",
    "ObservacionRead",
    "EstadoObservacion",
    "IndicadorClave",
    "FuenteBase",
    "FuenteRead",
]
