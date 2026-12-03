"""API real (uvicorn, un solo proceso) con Firebase SIMULADO y PostgreSQL DESECHABLE para el ensayo de carga T13.

Variables: TOPWEB_CARGA_DB (URL de la base desechable, ya migrada), TOPWEB_CARGA_OUT (directorio de salida),
TOPWEB_CARGA_PORT, TOPWEB_CARGA_USUARIOS (por defecto 20). Carga el dataset T02 real y crea N usuarios de rol
`consulta`; escribe sus tokens simulados en TOPWEB_CARGA_OUT/tokens.json (fuera del repositorio; no se imprimen).
"""
import json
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

n = int(os.environ.get("TOPWEB_CARGA_USUARIOS", "20"))
salida = Path(os.environ["TOPWEB_CARGA_OUT"])
salida.mkdir(parents=True, exist_ok=True)
sf = sessionmaker(create_engine(normalize_database_url(os.environ["TOPWEB_CARGA_DB"]), pool_size=10, max_overflow=20), expire_on_commit=False)
with sf() as s:
    if not s.scalar(select(Usuario)):
        s.add_all(Usuario(firebase_uid=f"carga-{i:02d}", nombre=f"Usuario {i:02d}", correo=f"carga{i:02d}@example.com", rol="consulta") for i in range(n))
        s.commit()
        with s.begin():
            cargar(s, leer_dataset())
app = create_app()
app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
app.dependency_overrides[get_session_factory] = lambda: sf
(salida / "tokens.json").write_text(json.dumps([make_token(f"carga-{i:02d}", exp_delta=6 * 3600) for i in range(n)]))
uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("TOPWEB_CARGA_PORT", "8020")), log_level="warning")
