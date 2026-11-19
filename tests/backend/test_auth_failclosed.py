"""Pruebas de autenticación fail-closed.

Verifica que el sistema:
1. Exija encabezado Authorization (401 AUTH_REQUIRED).
2. Valide el formato 'Bearer <token>' (401 AUTH_INVALID).
3. Falle cerrado (503 AUTH_UNAVAILABLE) ante cualquier token (falso, simulado o bypass),
   sin admitir puertas traseras ni autenticación ficticia en esta etapa base.
"""

import pytest

from app.core.auth import verify_authorization_header
from app.core.errors import APIError


def test_auth_missing_header_raises_401() -> None:
    """Sin encabezado de autorización debe elevar 401 AUTH_REQUIRED."""
    with pytest.raises(APIError) as exc_info:
        verify_authorization_header(None)
    assert exc_info.value.status_code == 401
    assert exc_info.value.error == "AUTH_REQUIRED"


def test_auth_invalid_scheme_raises_401() -> None:
    """Un esquema distinto a Bearer (ej. Basic) debe elevar 401 AUTH_INVALID."""
    with pytest.raises(APIError) as exc_info:
        verify_authorization_header("Basic dXNlcjpwYXNz")
    assert exc_info.value.status_code == 401
    assert exc_info.value.error == "AUTH_INVALID"


def test_auth_empty_bearer_raises_401() -> None:
    """Un esquema Bearer sin token o solo con espacios debe elevar 401 AUTH_INVALID."""
    with pytest.raises(APIError) as exc_info:
        verify_authorization_header("Bearer   ")
    assert exc_info.value.status_code == 401
    assert exc_info.value.error == "AUTH_INVALID"


def test_auth_fake_token_rejected_failclosed_503() -> None:
    """Cualquier token arbitrario debe rechazarse fail-closed (503 AUTH_UNAVAILABLE)."""
    with pytest.raises(APIError) as exc_info:
        verify_authorization_header("Bearer fake-token-12345")
    assert exc_info.value.status_code == 503
    assert exc_info.value.error == "AUTH_UNAVAILABLE"


def test_auth_bypass_attempt_rejected_failclosed_503() -> None:
    """Intentos de elusión (bypass/admin) deben rechazarse sin excepción."""
    for token in ["bypass", "admin-token", "dev-bypass", "test"]:
        with pytest.raises(APIError) as exc_info:
            verify_authorization_header(f"Bearer {token}")
        assert exc_info.value.status_code == 503
        assert exc_info.value.error == "AUTH_UNAVAILABLE"
