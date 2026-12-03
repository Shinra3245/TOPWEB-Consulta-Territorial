"""API real (uvicorn, un solo proceso) con Firebase SIMULADO y PostgreSQL DESECHABLE para el ensayo de carga T13.

Variables: TOPWEB_CARGA_DB (URL LOCAL de una base desechable, nueva, migrada y vacía; se rechaza otra cosa), TOPWEB_CARGA_OUT (directorio de salida),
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

n = int(os.environ.get("TOPWEB_CARGA_USUARIOS", "20"))
db_url = seguridad.url_desde_entorno("TOPWEB_CARGA_DB", "base del ensayo")  # solo loopback; no se imprime
salida = Path(os.environ["TOPWEB_CARGA_OUT"])
sf = sessionmaker(create_engine(normalize_database_url(db_url), pool_size=10, max_overflow=20), expire_on_commit=False)
with sf() as s:
    seguridad.exigir_base_vacia(s.connection())  # nunca se reutiliza una base con datos
    s.rollback()
    s.add_all(Usuario(firebase_uid=f"carga-{i:02d}", nombre=f"Usuario {i:02d}", correo=f"carga{i:02d}@example.com", rol="consulta") for i in range(n))
    s.commit()
    with s.begin():
        cargar(s, leer_dataset())
app = create_app()
app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
app.dependency_overrides[get_session_factory] = lambda: sf
# tokens simulados de vida corta (1 h), archivo 0600; ejecutar.sh los borra siempre al terminar (también ante error o interrupción)
# O_EXCL|O_NOFOLLOW: nunca se sobrescribe ni se sigue un archivo o enlace preexistente
fd = os.open(salida / "tokens.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
with os.fdopen(fd, "w") as f:
    json.dump([make_token(f"carga-{i:02d}", exp_delta=3600) for i in range(n)], f)
uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("TOPWEB_CARGA_PORT", "8020")), log_level="warning")
