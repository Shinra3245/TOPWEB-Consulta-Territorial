"""Esquemas comunes y respuestas genéricas de la API."""

from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    """Respuesta del endpoint de salud."""
    model_config = ConfigDict(extra="forbid")

    status: str = Field(default="ok", description="Estado del servicio")
    service: str = Field(default="consulta-territorial", description="Identificador del servicio")
    stage: str = Field(default="base", description="Etapa actual de desarrollo")


class ErrorResponse(BaseModel):
    """Cuerpo estándar de error HTTP de la API."""
    model_config = ConfigDict(extra="forbid")

    error: str = Field(..., description="Código de error estandarizado")
    message: str = Field(..., description="Descripción legible del error")
    details: Optional[Any] = Field(default=None, description="Detalles complementarios del fallo")


class NotConfiguredResponse(BaseModel):
    """Respuesta para servicios no implementados o pendientes de configuración."""
    model_config = ConfigDict(extra="forbid")

    error: str = Field(default="NOT_CONFIGURED", description="Código de estado de configuración")
    message: str = Field(..., description="Explicación del componente pendiente")


class ReadyChecks(BaseModel):
    model_config = ConfigDict(extra="forbid")

    database: str = Field(default="ok", pattern="^ok$")
    identity: str = Field(default="ok", pattern="^ok$", description="Solo configuración presente; no contacta a Firebase.")


class ReadyResponse(BaseModel):
    """Respuesta 200 de /ready."""
    model_config = ConfigDict(extra="forbid")

    status: str = Field(default="ready", pattern="^ready$")
    checks: ReadyChecks = Field(default_factory=ReadyChecks)
