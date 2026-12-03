"""Autenticación: verificación de ID tokens de Firebase y rol por UID en PostgreSQL.

Procedencia: adaptado de ATLAS (commit 9047da8, backend/app/core/auth.py); la verificación
y la resolución de rol son desarrollo propio de TOPWEB.

Reglas (fail-closed):
- Sin `Authorization` -> 401 AUTH_REQUIRED; formato distinto de `Bearer <token>` -> 401 AUTH_INVALID.
- Firma RS256 contra los certificados públicos del proyecto, `aud` = FIREBASE_PROJECT_ID,
  `iss` = https://securetoken.google.com/<project>; `exp` futuro, `iat` y `auth_time` pasados
  (los tres obligatorios, numéricos finitos, no booleanos) y `sub` cadena no vacía de hasta 128.
  Token inválido o vencido -> 401 AUTH_INVALID.
- El rol sale SOLO de la tabla `usuarios` (por UID). Se ignoran los claims personalizados.
  UID sin registro -> 403 FORBIDDEN; rol insuficiente -> 403 FORBIDDEN.
- Sin FIREBASE_PROJECT_ID, certificados inalcanzables -> 503 AUTH_UNAVAILABLE;
  sin DATABASE_URL o BD caída -> 503 DEPENDENCY_UNAVAILABLE.

Estas dependencias NO están conectadas a las rutas actuales (health/ready/localidades/fuentes
siguen siendo las del contrato); quedan listas para las rutas futuras. Nunca se registra el token.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Callable, Optional, Protocol

import httpx
import jwt
from cryptography import x509
from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_firebase_project_id
from app.core.database import get_session_factory
from app.core.errors import APIError
from app.core.logging import get_logger
from app.models import Usuario

logger = get_logger("auth")

GOOGLE_CERTS_URL = (
    "https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com"
)
ISSUER_PREFIX = "https://securetoken.google.com/"
DEFAULT_CERT_TTL = 3600


class AuthUnavailable(Exception):
    """No se pudieron obtener las claves públicas para verificar."""


class CertificateProvider(Protocol):
    def get_certificates(self) -> dict[str, str]:  # kid -> certificado X.509 PEM
        ...


class GoogleCertificateProvider:
    """Descarga y cachea (según Cache-Control) los certificados públicos de Firebase.

    Son claves públicas: no requieren credenciales ni cuenta de servicio.
    """

    def __init__(self, url: str = GOOGLE_CERTS_URL, timeout: float = 5.0, clock: Callable[[], float] = time.time):
        self._url = url
        self._timeout = timeout
        self._clock = clock
        self._certs: dict[str, str] = {}
        self._expires_at = 0.0

    def get_certificates(self) -> dict[str, str]:
        now = self._clock()
        if self._certs and now < self._expires_at:
            return self._certs
        try:
            response = httpx.get(self._url, timeout=self._timeout)
            response.raise_for_status()
            certs = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise AuthUnavailable("No se pudieron obtener los certificados públicos.") from exc
        if not isinstance(certs, dict) or not certs:
            raise AuthUnavailable("Respuesta de certificados vacía o inválida.")
        ttl = DEFAULT_CERT_TTL
        for part in response.headers.get("cache-control", "").split(","):
            part = part.strip()
            if part.startswith("max-age="):
                try:
                    ttl = max(0, int(part[len("max-age="):]))
                except ValueError:
                    pass
        self._certs = {str(k): str(v) for k, v in certs.items()}
        self._expires_at = now + ttl
        return self._certs


@dataclass(frozen=True)
class VerifiedToken:
    uid: str
    email: Optional[str] = None
    name: Optional[str] = None


@dataclass(frozen=True)
class CurrentUser:
    uid: str
    rol: str
    nombre: str
    correo: str


def _is_finite_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _invalid(message: str = "El token de autenticación no es válido o ha vencido.") -> APIError:
    return APIError(status_code=401, error="AUTH_INVALID", message=message)


class FirebaseTokenVerifier:
    def __init__(self, project_id: str, certificates: CertificateProvider, clock: Callable[[], float] = time.time):
        self.project_id = project_id
        self._certificates = certificates
        self._clock = clock

    def verify(self, token: str) -> VerifiedToken:
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError:
            raise _invalid() from None
        if header.get("alg") != "RS256" or not isinstance(header.get("kid"), str):
            raise _invalid()

        try:
            certs = self._certificates.get_certificates()
        except AuthUnavailable:
            logger.warning("auth_certificates_unavailable")
            raise APIError(503, "AUTH_UNAVAILABLE", "El servicio de identidad no está disponible.") from None
        pem = certs.get(header["kid"])
        if pem is None:
            raise _invalid()
        try:
            key = x509.load_pem_x509_certificate(pem.encode()).public_key()
            claims = jwt.decode(
                token,
                key,
                algorithms=["RS256"],
                audience=self.project_id,
                issuer=ISSUER_PREFIX + self.project_id,
                options={"require": ["exp", "iat", "auth_time", "sub", "aud", "iss"], "verify_iat": False, "verify_exp": False},
            )
        except (jwt.PyJWTError, ValueError):
            raise _invalid() from None

        now = self._clock()
        exp, iat, auth_time = claims.get("exp"), claims.get("iat"), claims.get("auth_time")
        sub = claims.get("sub")
        # Reglas oficiales de Firebase: exp en el futuro; iat y auth_time en el pasado.
        # Los tres deben ser números finitos (no bool, NaN ni Infinity).
        if not all(_is_finite_number(v) for v in (exp, iat, auth_time)):
            raise _invalid()
        if exp <= now or iat > now or auth_time > now:
            raise _invalid()
        if not isinstance(sub, str) or not 1 <= len(sub) <= 128:
            raise _invalid()
        email = claims.get("email") if isinstance(claims.get("email"), str) else None
        name = claims.get("name") if isinstance(claims.get("name"), str) else None
        return VerifiedToken(uid=sub, email=email, name=name)


_default_provider = GoogleCertificateProvider()


def get_token_verifier() -> FirebaseTokenVerifier:
    """Dependencia sustituible en pruebas. Exige FIREBASE_PROJECT_ID."""
    project_id = get_firebase_project_id()
    if not project_id:
        logger.warning("auth_unavailable: FIREBASE_PROJECT_ID no configurado")
        raise APIError(503, "AUTH_UNAVAILABLE", "El servicio de autenticación no está configurado.")
    return FirebaseTokenVerifier(project_id, _default_provider)


def get_bearer_token(
    authorization: Optional[str] = Header(None, description="Token Bearer de autenticación")
) -> str:
    if not authorization:
        raise APIError(401, "AUTH_REQUIRED", "Se requiere autenticación para acceder a este recurso.")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise APIError(401, "AUTH_INVALID", "El encabezado de autorización debe tener el formato 'Bearer <token>'.")
    return token.strip()


def get_current_user(
    token: str = Depends(get_bearer_token),
    verifier: FirebaseTokenVerifier = Depends(get_token_verifier),
    session_factory: "sessionmaker[Session] | None" = Depends(get_session_factory),
) -> CurrentUser:
    """Verifica el token y resuelve el rol por UID en PostgreSQL."""
    verified = verifier.verify(token)
    if session_factory is None:
        raise APIError(503, "DEPENDENCY_UNAVAILABLE", "La base de datos no está configurada.")
    try:
        with session_factory() as session:
            usuario = session.scalar(select(Usuario).where(Usuario.firebase_uid == verified.uid))
            current = (
                CurrentUser(uid=usuario.firebase_uid, rol=usuario.rol, nombre=usuario.nombre, correo=usuario.correo)
                if usuario is not None
                else None
            )
    except SQLAlchemyError:
        logger.error("auth_database_error")
        raise APIError(503, "DEPENDENCY_UNAVAILABLE", "La base de datos no está disponible.") from None
    if current is None:
        raise APIError(403, "FORBIDDEN", "El usuario no está autorizado para usar este sistema.")
    return current


def require_role(*roles: str) -> Callable[[CurrentUser], CurrentUser]:
    """Dependencia que exige alguno de los roles dados (resueltos en servidor)."""

    def dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.rol not in roles:
            raise APIError(403, "FORBIDDEN", "Su rol no permite realizar esta operación.")
        return user

    return dependency
