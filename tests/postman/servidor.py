"""API real con Firebase SIMULADO y PostgreSQL DESECHABLE para validar la colección Postman (T15).

Variables: TOPWEB_POSTMAN_DB (URL LOCAL de una base nueva, migrada y vacía), TOPWEB_POSTMAN_OUT (directorio nuevo), TOPWEB_POSTMAN_PORT.
Carga el dataset T02 y crea un usuario `consulta` y uno `administrador`; escribe sus tokens simulados (1 h) en OUT/tokens.json (0600, O_EXCL).
"""
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "backend"), str(RAIZ)]

import uvicorn  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.core.auth import FirebaseTokenVerifier, get_token_verifier  # noqa: E402
from app.core.config import normalize_database_url  # noqa: E402
from app.core.database import get_session_factory  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import Usuario  # noqa: E402
from app.services.carga_dataset import cargar, leer_dataset  # noqa: E402
from tests.backend.firebase_helpers import PROJECT_ID, FakeCertificates, make_token  # noqa: E402
from tests.carga import seguridad  # noqa: E402

db_url = seguridad.url_desde_entorno("TOPWEB_POSTMAN_DB", "base del ensayo")  # solo loopback; no se imprime
salida = Path(os.environ["TOPWEB_POSTMAN_OUT"])
sf = sessionmaker(create_engine(normalize_database_url(db_url)), expire_on_commit=False)
with sf() as s:
    seguridad.exigir_base_vacia(s.connection())
    s.rollback()
    s.add(Usuario(firebase_uid="pm-consulta", nombre="Consulta Ficticia", correo="consulta@example.com", rol="consulta"))
    s.add(Usuario(firebase_uid="pm-admin", nombre="Admin Ficticio", correo="admin@example.com", rol="administrador"))
    s.commit()
    with s.begin():
        cargar(s, leer_dataset())
app = create_app()
app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
app.dependency_overrides[get_session_factory] = lambda: sf
fd = os.open(salida / "tokens.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
with os.fdopen(fd, "w") as f:
    json.dump({"consulta": make_token("pm-consulta", exp_delta=3600), "administrador": make_token("pm-admin", exp_delta=3600)}, f)
uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("TOPWEB_POSTMAN_PORT", "8021")), log_level="warning")
