"""Enrutador de la API versión 1 (/api/v1)."""

from fastapi import APIRouter

from app.api.v1.admin import router as admin_router
from app.api.v1.fichas import router as fichas_router
from app.api.v1.fuentes import router as fuentes_router
from app.api.v1.health import router as health_router
from app.api.v1.localidades import router as localidades_router
from app.api.v1.ready import router as ready_router

v1_router = APIRouter(prefix="/api/v1")

v1_router.include_router(health_router)
v1_router.include_router(ready_router)
v1_router.include_router(localidades_router)
v1_router.include_router(fuentes_router)
v1_router.include_router(admin_router)
v1_router.include_router(fichas_router)

__all__ = ["v1_router"]
