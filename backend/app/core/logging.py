"""Registro estructurado de eventos a stderr y archivo local de desarrollo.

Procedencia: Adaptado de ATLAS (commit 9047da8, backend/app/core/logging.py).
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

_CONFIGURED = False


def configure_logging() -> None:
    """Configura el logger base `topweb.api` una sola vez."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )
    root = logging.getLogger("topweb.api")
    root.setLevel(logging.INFO)

    stream = logging.StreamHandler(sys.stderr)
    stream.setFormatter(formatter)
    root.handlers.clear()
    root.addHandler(stream)

    # En desarrollo local opcionalmente escribe a logs/ si existe la carpeta o no es producción
    env = os.environ.get("TOPWEB_ENV", "development").lower()
    if env != "production" and os.environ.get("TOPWEB_FILE_LOGGING") == "1":
        log_dir = Path(__file__).resolve().parents[2] / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_dir / "api.log", encoding="utf-8")
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)

    root.propagate = False
    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Obtiene un logger subordinado bajo el espacio `topweb.api`."""
    configure_logging()
    return logging.getLogger(f"topweb.api.{name}")
