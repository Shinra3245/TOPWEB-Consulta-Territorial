"""API con Firebase SIMULADO para la demostración local en contenedor (perfil `simulado` de compose).

NO verifica tokens reales: firma tokens con una clave RSA generada al arrancar (se pierde al reiniciar) y los acepta.
Requiere TOPWEB_SIMULADO=1 (confirmación explícita) y una base SEPARADA llamada `simulada` (servicio `db-simulada`, efímera):
se niega a arrancar contra cualquier otra base (p. ej. la `topweb` real). Migra esa base, crea los dos usuarios ficticios
y carga el dataset T02 si faltan; no borra nada. Escribe los tokens (1 h) en
TOPWEB_TOKENS_FILE (0600, dentro del contenedor); no los imprime.
"""
import json
import os
import sys

if os.environ.get("TOPWEB_SIMULADO") != "1":
    sys.exit("Este servidor usa Firebase SIMULADO. Defina TOPWEB_SIMULADO=1 para confirmarlo.")
sys.path[:0] = ["/app/backend", "/app/simulado"]

import subprocess  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

_u = make_url(os.environ["DATABASE_URL"].replace("postgresql://", "postgresql+psycopg://", 1))
if _u.database != "simulada" or _u.host != "db-simulada":
    sys.exit("La simulación solo se ejecuta contra la base separada `simulada` (host db-simulada); se rechaza otra base.")
subprocess.run(["alembic", "upgrade", "head"], cwd="/app/backend", check=True)  # solo la base simulada

import uvicorn  # noqa: E402
from sqlalchemy import create_engine, select  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.core.auth import FirebaseTokenVerifier, get_token_verifier  # noqa: E402
from app.core.config import normalize_database_url  # noqa: E402
from app.core.database import get_session_factory  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import Usuario  # noqa: E402
from app.services.carga_dataset import cargar, leer_dataset  # noqa: E402
from firebase_helpers import PROJECT_ID, FakeCertificates, make_token  # noqa: E402

sf = sessionmaker(create_engine(normalize_database_url(os.environ["DATABASE_URL"])), expire_on_commit=False)
with sf() as s:
    for uid, nombre, correo, rol in (("demo-consulta", "Consulta Ficticia", "consulta@example.com", "consulta"),
                                     ("demo-admin", "Admin Ficticio", "admin@example.com", "administrador")):
        if s.scalar(select(Usuario).where(Usuario.firebase_uid == uid)) is None:
            s.add(Usuario(firebase_uid=uid, nombre=nombre, correo=correo, rol=rol))
    s.commit()
    with s.begin():
        cargar(s, leer_dataset())  # idempotente
app = create_app()
app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
app.dependency_overrides[get_session_factory] = lambda: sf
ruta = os.environ.get("TOPWEB_TOKENS_FILE", "/tmp/tokens-simulados.json")
fd = os.open(ruta, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as f:
    json.dump({"consulta": make_token("demo-consulta", exp_delta=3600), "administrador": make_token("demo-admin", exp_delta=3600)}, f)
uvicorn.run(app, host=os.environ.get("TOPWEB_HOST", "0.0.0.0"), port=int(os.environ.get("TOPWEB_PORT", "8018")), log_level="info")
