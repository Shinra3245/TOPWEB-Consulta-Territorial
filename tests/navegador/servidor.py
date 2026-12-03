"""API real (uvicorn) con Firebase SIMULADO y PostgreSQL desechable, para los recorridos de navegador de T12.

Uso: TOPWEB_AUDIT_DB=postgresql://... TOPWEB_AUDIT_OUT=/ruta/salida TOPWEB_AUDIT_PORT=8019 python servidor.py
La base debe estar migrada (alembic upgrade head) y ser DESECHABLE: se cargan el dataset T02 y dos usuarios de prueba.
Escribe en TOPWEB_AUDIT_OUT los tokens simulados (token_a.txt administrador, token_c.txt consulta). Sin red externa.
"""
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "backend"), str(RAIZ)]

import uvicorn  # noqa: E402
from sqlalchemy import create_engine, select  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.core.auth import FirebaseTokenVerifier, get_token_verifier  # noqa: E402
from app.core.config import normalize_database_url  # noqa: E402
from app.core.database import get_session_factory  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import Usuario  # noqa: E402
from app.services.carga_dataset import cargar, leer_dataset  # noqa: E402
from tests.backend.firebase_helpers import PROJECT_ID, FakeCertificates, make_token  # noqa: E402

url = normalize_database_url(os.environ["TOPWEB_AUDIT_DB"])
salida = Path(os.environ["TOPWEB_AUDIT_OUT"])
salida.mkdir(parents=True, exist_ok=True)
sf = sessionmaker(create_engine(url), expire_on_commit=False)
with sf() as s:
    if not s.scalar(select(Usuario)):
        s.add(Usuario(firebase_uid="u-c", nombre="C", correo="c@example.com", rol="consulta"))
        s.add(Usuario(firebase_uid="u-a", nombre="A", correo="a@example.com", rol="administrador"))
        s.commit()
        with s.begin():
            cargar(s, leer_dataset())
app = create_app()
app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
app.dependency_overrides[get_session_factory] = lambda: sf
(salida / "token_a.txt").write_text(make_token("u-a"))
(salida / "token_c.txt").write_text(make_token("u-c"))
uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("TOPWEB_AUDIT_PORT", "8019")), log_level="warning")
