"""Esquema Pydantic para la entidad Localidad.

Cumple con el contrato compartido del frontend:
localidad {id: number, clave_oficial: string, nombre: string, municipio: string, latitud: number|null, longitud: number|null}
Regla de coordenadas: ambas presentes o ambas nulas; no se inventan.
Regla de clave: no perder ceros de claves ni confundir un ID interno con CVEGEO.
"""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator


class LocalidadBase(BaseModel):
    """Atributos base de una localidad."""
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    clave_oficial: str = Field(
        ...,
        pattern=r"^[0-9]{9}$",
        description="Clave oficial de la localidad (CVEGEO de 9 dígitos, ej. '110070001'), preservando ceros a la izquierda.",
    )
    nombre: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Nombre oficial de la localidad según INEGI.",
    )
    municipio: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Municipio al que pertenece la localidad (ej. 'Celaya').",
    )
    latitud: Optional[float] = Field(
        default=None,
        description="Latitud geográfica en grados decimales (WGS84). Nula si no está georreferenciada.",
    )
    longitud: Optional[float] = Field(
        default=None,
        description="Longitud geográfica en grados decimales (WGS84). Nula si no está georreferenciada.",
    )

    @model_validator(mode="after")
    def validate_coordinate_pair(self) -> LocalidadBase:
        """Valida que las coordenadas estén ambas presentes o ambas nulas, y dentro de rangos válidos."""
        lat_none = self.latitud is None
        lon_none = self.longitud is None

        if lat_none != lon_none:
            raise ValueError(
                "Las coordenadas deben estar ambas presentes o ambas nulas. "
                "No se permite definir solo latitud o solo longitud."
            )

        if not lat_none and not lon_none:
            if not (-90.0 <= self.latitud <= 90.0):
                raise ValueError(
                    f"Latitud fuera de rango válido (-90 a 90): {self.latitud}"
                )
            if not (-180.0 <= self.longitud <= 180.0):
                raise ValueError(
                    f"Longitud fuera de rango válido (-180 a 180): {self.longitud}"
                )

        return self


class LocalidadRead(LocalidadBase):
    """Esquema de salida de localidad para el cliente frontend."""
    id: int = Field(
        ...,
        gt=0,
        description="Identificador entero interno en la base de datos (distinto de clave_oficial).",
    )
