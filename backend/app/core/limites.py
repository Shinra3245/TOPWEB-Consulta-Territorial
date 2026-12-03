"""Límite de tamaño del cuerpo de las solicitudes y configuración de la documentación interactiva (T20).

El límite se aplica contando los bytes que realmente llegan (streaming), sin confiar en `Content-Length`: un cliente que
miente o usa `Transfer-Encoding: chunked` también se detiene al superar el tope. `Content-Length` solo se usa para rechazar
antes, nunca para aceptar. Va por dentro del CORS, de modo que la respuesta 413 conserva las cabeceras CORS.

Variables (se leen al crear la aplicación; no contienen secretos):
- `TOPWEB_MAX_BODY_BYTES`: tope para cuerpos que no son la importación CSV (por omisión 1 MiB; mínimo 1 KiB).
- `TOPWEB_DOCS`: `auto` (por omisión: `/docs`, `/redoc` y `/openapi.json` activos salvo con `TOPWEB_ENV=production`), `on` u `off`.

La importación CSV tiene su propio límite en streaming (`FILE_TOO_LARGE`, provisional) y queda exenta de este.
"""

from __future__ import annotations

import os
from typing import Any

from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

CODIGO_413 = "PAYLOAD_TOO_LARGE"
MENSAJE_413 = "El cuerpo de la solicitud excede el tamaño permitido."
MAX_BODY_POR_OMISION = 1024 * 1024
MAX_BODY_MINIMO = 1024
RUTAS_CON_LIMITE_PROPIO = frozenset({"/api/v1/admin/importaciones/observaciones"})


class CuerpoDemasiadoGrande(StarletteHTTPException):
    """Se lanza desde `receive` al superar el tope; FastAPI deja pasar las HTTPException y el manejador responde 413."""

    def __init__(self) -> None:
        super().__init__(status_code=413, detail=MENSAJE_413)


def max_body_bytes() -> int:
    raw = os.environ.get("TOPWEB_MAX_BODY_BYTES", "").strip()
    try:
        valor = int(raw) if raw else MAX_BODY_POR_OMISION
    except ValueError:
        valor = MAX_BODY_POR_OMISION
    return max(valor, MAX_BODY_MINIMO)


def docs_habilitada(env: str | None = None) -> bool:
    modo = os.environ.get("TOPWEB_DOCS", "auto").strip().lower()
    if modo == "on":
        return True
    if modo == "off":
        return False
    return (env if env is not None else os.environ.get("TOPWEB_ENV", "development")).lower() != "production"


def respuesta_413() -> JSONResponse:
    return JSONResponse(status_code=413, content={"error": CODIGO_413, "message": MENSAJE_413})


class LimitarCuerpoMiddleware:
    def __init__(self, app: ASGIApp, max_bytes: int | None = None) -> None:
        self.app = app
        self.max_bytes = max_bytes if max_bytes is not None else max_body_bytes()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope.get("path") in RUTAS_CON_LIMITE_PROPIO:
            await self.app(scope, receive, send)
            return
        for nombre, valor in scope.get("headers", []):
            if nombre == b"content-length":
                # Solo para rechazar antes: lo declarado NO autoriza a pasar; el conteo real sigue activo.
                if valor.isdigit() and int(valor) > self.max_bytes:
                    await respuesta_413()(scope, receive, send)
                    return
                break
        total = 0

        async def receive_limitado() -> Message:
            nonlocal total
            mensaje: dict[str, Any] = await receive()
            if mensaje["type"] == "http.request":
                total += len(mensaje.get("body", b""))
                if total > self.max_bytes:
                    raise CuerpoDemasiadoGrande()
            return mensaje

        await self.app(scope, receive_limitado, send)
