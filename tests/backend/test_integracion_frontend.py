"""Contrato de integración frontend <-> backend T07, con el cliente REAL del frontend.

Incluye el ciclo login/logout del módulo real `sesionFirebase.mjs` con un SDK Firebase simulado.
Levanta la API (uvicorn, 127.0.0.1, puerto libre) con Firebase SIMULADO y la base de pruebas, y ejecuta
`tests/integracion/cliente_contrato.mjs` con Node contra el código de `FRONTEND_DIR` (por defecto
`frontend/` de este checkout; apuntar a otro worktree, p. ej. feature/t06-firebase-cliente, para compararlo).
NO demuestra un recorrido funcional: no hay login Firebase real ni navegador, solo el contrato HTTP.
"""

import json
import os
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

import pytest
import uvicorn

from app.core.auth import FirebaseTokenVerifier, get_token_verifier
from app.core.database import get_session_factory
from app.main import create_app
from app.models import Usuario
from app.services.carga_dataset import cargar, leer_dataset

from .conftest import BACKEND_DIR
from .firebase_helpers import PROJECT_ID, FakeCertificates, make_token

RAIZ = BACKEND_DIR.parent
FRONTEND_DIR = Path(os.environ.get("FRONTEND_DIR", RAIZ / "frontend")).resolve()
SCRIPT = RAIZ / "tests/integracion/cliente_contrato.mjs"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="requiere Node")


@pytest.fixture
def servidor(session_factory, session):
    session.add(Usuario(firebase_uid="u-c", nombre="C", correo="c@e.com", rol="consulta"))
    session.commit()
    with session.begin():
        cargar(session, leer_dataset())
    app = create_app()
    app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=puerto, log_level="warning"))
    hilo = threading.Thread(target=server.run, daemon=True)
    hilo.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{puerto}", app
    server.should_exit = True
    hilo.join(timeout=5)


def ejecutar(base):
    p = subprocess.run(
        ["node", str(SCRIPT), str(FRONTEND_DIR), base, make_token("u-c"), make_token("u-sin-registro")],
        capture_output=True, text=True, timeout=60,
    )
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout.strip().splitlines()[-1])


def test_contrato_con_cliente_real_del_frontend(servidor):
    base, _ = servidor
    r = ejecutar(base)
    print("\nRESULTADO_CONTRATO " + json.dumps({"frontend": str(FRONTEND_DIR), **r}, ensure_ascii=False))
    assert r["health"]["estado"] == "ok"
    # /ready: la base de pruebas no tiene DATABASE_URL de PostgreSQL ni FIREBASE_PROJECT_ID en el proceso -> 503 controlado
    assert r["ready"]["http"] == 503
    # sin sesión: 401 -> «requiere acceso» (ya no 503 NOT_CONFIGURED)
    assert r["sin_token_localidades"]["estado"] == "auth_required" and r["sin_token_localidades"]["http"] == 401
    assert r["sin_token_fuentes"]["estado"] == "auth_required"
    # con token simulado de usuario registrado: datos reales cargados
    assert r["con_token_localidades"] == {"estado": "ok", "items": 20}
    assert r["con_token_fuentes"]["estado"] == "ok" and r["con_token_fuentes"]["items"] == 2
    assert r["localidades_formato"] == {"claves_texto_9": True, "ids_positivos": True, "coordenadas_par": True}
    assert r["fuentes_codigos"] == ["INEGI_CENSO_2020", "INEGI_ITER_2020_GUANAJUATO"]
    assert r["detalle"]["estado"] == "ok" and r["comparacion"]["estado"] == "ok"
    assert all(len(o) == 5 and o[4] == "string" and o[3] == "INEGI_CENSO_2020" for o in r["detalle_campos"]["observaciones"])
    assert r["comparacion_campos"] == ["fuentes", "indicadores", "localidad_a", "localidad_b", "periodo"]
    assert r["comparacion_misma"]["codigo"] == "INVALID_COMPARISON" and r["comparacion_misma"]["http"] == 400
    assert r["detalle_periodo_inexistente"]["codigo"] == "PERIODO_NOT_FOUND"
    assert r["token_invalido"]["http"] == 401
    assert r["sin_registro"]["http"] == 403 and r["sin_registro"]["estado"] == "forbidden"
    # ciclo de sesión con el módulo real y un SDK Firebase simulado: sin sesión no hay Bearer ni red
    c = r["ciclo_sesion"]
    assert c["antes_de_entrar"] == {"estado": "auth_required", "codigo": "AUTH_REQUIRED"}
    assert c["sesion_iniciada"] == "ok"
    assert c["tras_cerrar"] == {"estado": "auth_required", "codigo": "AUTH_REQUIRED"}
    assert c["sin_red_sin_token"] is True
    assert r["sin_configuracion"] == {"configurada": False, "rechaza": "FIREBASE_NOT_CONFIGURED"}


def test_503_de_dependencias_segun_el_frontend(servidor):
    """Registra cómo el frontend interpreta 503 DEPENDENCY_UNAVAILABLE (hallazgo de integración)."""
    base, app = servidor
    app.dependency_overrides[get_session_factory] = lambda: None
    r = ejecutar(base)
    print("\nRESULTADO_503 " + json.dumps({"frontend": str(FRONTEND_DIR), "con_token_localidades": r["con_token_localidades"]}))
    assert r["con_token_localidades"]["http"] == 503 and r["con_token_localidades"]["codigo"] == "DEPENDENCY_UNAVAILABLE"
    assert r["con_token_localidades"]["estado"] == "dependency_unavailable"
