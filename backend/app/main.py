"""Aplicación FastAPI para TOPWEB Consulta Territorial.

Procedencia: Adaptado de ATLAS (commit 9047da8, backend/app/main.py).
Se desacoplan dependencias de motor analítico, assistant y ML.
Se implementa el contrato base: /api/v1/health, /api/v1/ready, /api/v1/localidades y /api/v1/fuentes.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import v1_router
from app.api.v1.health import router as root_health_router
from app.api.v1.ready import router as root_ready_router
from app.core.config import get_cors_origins, get_settings
from app.core.errors import register_exception_handlers
from app.core.limites import LimitarCuerpoMiddleware, docs_habilitada
from app.core.logging import get_logger

logger = get_logger("main")


def create_app() -> FastAPI:
    """Fábrica de la aplicación FastAPI."""
    settings = get_settings()
    docs = docs_habilitada(settings.env)

    app = FastAPI(
        title=f"{settings.system_name} API",
        version=settings.api_version,
        description=(
            "API para el sistema de consulta y comparación territorial de localidades "
            "de Celaya, Guanajuato. Proyecto final TOPWEB."
        ),
        # Documentación interactiva: activa en desarrollo; desactivada con TOPWEB_ENV=production salvo TOPWEB_DOCS=on.
        docs_url="/docs" if docs else None,
        redoc_url="/redoc" if docs else None,
        openapi_url="/openapi.json" if docs else None,
    )

    # Límite del cuerpo por streaming. Se añade ANTES que CORS (queda por dentro): el 413 también lleva cabeceras CORS.
    app.add_middleware(LimitarCuerpoMiddleware)

    # Configuración de CORS orientada al frontend Vite (puerto 5188 en dev)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_cors_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Accept", "Authorization"],
        expose_headers=["Content-Disposition"],
    )

    # Manejo estructurado de excepciones y códigos de contrato
    register_exception_handlers(app)

    # Enrutador principal /api/v1
    app.include_router(v1_router)

    # Alias raíz para verificaciones de infraestructura y monitoreo (/health, /ready)
    app.include_router(root_health_router)
    app.include_router(root_ready_router)

    logger.info(
        "topweb_api_initialized version=%s stage=%s env=%s cors_origins=%s",
        settings.api_version,
        settings.stage,
        settings.env,
        settings.cors_origins,
    )
    return app


app = create_app()
