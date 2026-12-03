"""Esquema Pydantic para observaciones de indicadores demográficos y habitacionales.

Cumple con el contrato compartido del frontend:
observacion {indicador: string, unidad: string, periodo: number, valor: number|null, estado: string, fuente: string}

Reglas obligatorias:
1. DISPONIBLE exige entero no negativo (>= 0).
2. SIN_DATO, RESERVADO y NO_APLICA exigen valor null.
3. Cero no es faltante; valor 0 con estado DISPONIBLE es un dato plenamente válido.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator


class EstadoObservacion(str, Enum):
    """Estados documentados para el valor de una observación."""
    DISPONIBLE = "DISPONIBLE"
    SIN_DATO = "SIN_DATO"
    RESERVADO = "RESERVADO"
    NO_APLICA = "NO_APLICA"


class IndicadorClave(str, Enum):
    """Tres indicadores iniciales del ITER 2020 contemplados en el alcance."""
    POBTOT = "POBTOT"
    VIVPAR_HAB = "VIVPAR_HAB"
    VPH_C_ELEC = "VPH_C_ELEC"


class ObservacionBase(BaseModel):
    """Atributos de una observación estadística territorial."""
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    indicador: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Clave del indicador (ej. 'POBTOT', 'VIVPAR_HAB', 'VPH_C_ELEC').",
    )
    unidad: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Unidad de medida (ej. 'Personas', 'Viviendas particulares habitadas').",
    )
    periodo: int = Field(
        ...,
        ge=1900,
        le=2100,
        description="Año de levantamiento del dato (ej. 2020 para Censo 2020).",
    )
    valor: Optional[int] = Field(
        default=None,
        strict=True,
        description="Conteo numérico entero. Obligatorio si estado es DISPONIBLE (>=0); debe ser null en otros estados.",
    )
    estado: EstadoObservacion = Field(
        ...,
        description="Estado de disponibilidad del dato según la fuente oficial.",
    )
    fuente: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Código o identificador de la fuente oficial (ej. 'INEGI_ITER_2020').",
    )

    @model_validator(mode="after")
    def validate_valor_and_estado(self) -> ObservacionBase:
        """Aplica la regla de consistencia entre estado y valor."""
        if self.estado == EstadoObservacion.DISPONIBLE:
            if self.valor is None:
                raise ValueError(
                    "El estado 'DISPONIBLE' exige un valor numérico entero no negativo. "
                    "Para indicar ausencia de dato utilice 'SIN_DATO', 'RESERVADO' o 'NO_APLICA'."
                )
            if self.valor < 0:
                raise ValueError(
                    f"El valor de una observación DISPONIBLE no puede ser negativo: {self.valor}"
                )
        else:
            if self.valor is not None:
                raise ValueError(
                    f"El estado '{self.estado.value}' exige valor nulo (null), "
                    f"pero se recibió el valor numérico {self.valor}. Cero no es faltante."
                )

        return self


class ObservacionRead(ObservacionBase):
    """Esquema de lectura de observación. `universo` y `nota` los emite la API de consulta (T07)."""

    universo: Optional[str] = Field(
        default=None, min_length=1, description="Universo estadístico del indicador (siempre presente en la API de consulta)."
    )
    nota: Optional[str] = Field(default=None, description="Fundamento de la fuente para estados no disponibles.")
