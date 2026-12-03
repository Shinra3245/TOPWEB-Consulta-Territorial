"""Manejo de errores HTTP estructurados de la API.

Procedencia: Adaptado de ATLAS (commit 9047da8, backend/app/core/errors.py).
Se retiran referencias a EngineUnavailableError y EngineContractError del motor analítico.
"""

from __future__ import annotations

import math
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import get_logger

logger = get_logger("errors")


class APIError(Exception):
    """Error de negocio o infraestructura con código HTTP y código estable de contrato."""

    def __init__(
        self,
        status_code: int,
        error: str,
        message: str,
        details: Any = None,
    ) -> None:
        self.status_code = status_code
        self.error = error
        self.message = message
        self.details = details
        super().__init__(message)


def error_body(error: str, message: str, details: Any = None) -> dict[str, Any]:
    """Construye el cuerpo estándar de error de la API."""
    body: dict[str, Any] = {"error": error, "message": message}
    if details is not None:
        body["details"] = details
    return body


def _malformed_json(exc: RequestValidationError) -> bool:
    """Detecta si el fallo de validación se originó por sintaxis JSON inválida."""
    for item in exc.errors():
        if item.get("type") in {"json_invalid", "json_decode"}:
            return True
    return False


def _json_safe(value: Any) -> Any:
    """Elimina valores no compatibles con JSON estricto (NaN, infinitos)."""
    if isinstance(value, float):
        if not math.isfinite(value):
            return "non_finite"
        return value
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, (str, int, bool)) or value is None:
        return value
    return str(value)


def register_exception_handlers(app: FastAPI) -> None:
    """Registra manejadores de excepciones para toda la aplicación FastAPI."""

    @app.exception_handler(APIError)
    async def api_error_handler(_request: Request, exc: APIError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(exc.error, exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        if _malformed_json(exc):
            return JSONResponse(
                status_code=400,
                content=error_body(
                    "BAD_REQUEST",
                    "El cuerpo de la solicitud no es JSON válido.",
                ),
            )
        return JSONResponse(
            status_code=422,
            content=error_body(
                "VALIDATION_ERROR",
                "La solicitud no cumple con el esquema establecido.",
                details=jsonable_encoder(_json_safe(exc.errors())),
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        _request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        error_code = "HTTP_ERROR"
        if exc.status_code == 404:
            error_code = "NOT_FOUND"
            message = "Ruta o recurso no encontrado."
        elif exc.status_code == 413:
            error_code = "PAYLOAD_TOO_LARGE"
            message = "El cuerpo de la solicitud excede el tamaño permitido."
        elif exc.status_code == 405:
            error_code = "METHOD_NOT_ALLOWED"
            message = "Método HTTP no permitido para esta ruta."
        else:
            message = str(exc.detail) if exc.detail else "Error HTTP."

        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(error_code, message),
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_handler(_request: Request, exc: SQLAlchemyError) -> JSONResponse:
        # Solo el tipo: el texto puede incluir SQL, parámetros o datos de conexión.
        logger.error("database_error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content=error_body("DEPENDENCY_UNAVAILABLE", "La base de datos no está disponible."),
        )

    @app.exception_handler(Exception)
    async def unhandled_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_server_error: %s", exc)
        return JSONResponse(
            status_code=500,
            content=error_body(
                "INTERNAL_ERROR",
                "Error interno del servidor.",
            ),
        )
