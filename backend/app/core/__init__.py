"""Módulo core: configuración, errores, logging y autenticación fail-closed."""

from app.core.config import get_settings
from app.core.errors import APIError, register_exception_handlers
from app.core.logging import get_logger

__all__ = ["get_settings", "APIError", "register_exception_handlers", "get_logger"]
