"""Escribe un entorno de Newman (plantilla + tokens simulados + base_url local (y url_app = base_url sin /api/v1) + permitir_escrituras) en un archivo NUEVO 0600.
Uso: entorno_newman.py PLANTILLA TOKENS SALIDA BASE_URL [permitir_escrituras]. No imprime tokens. La URL debe ser local."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests.carga import seguridad  # noqa: E402

plantilla, tokens, salida, base = sys.argv[1:5]
permitir = sys.argv[5] if len(sys.argv) > 5 else "false"
registro = sys.argv[6] if len(sys.argv) > 6 else "false"
seguridad.exigir_base_http_local(base)
env = json.loads(Path(plantilla).read_text(encoding="utf-8"))
t = json.loads(Path(tokens).read_text(encoding="utf-8"))
valores = {"base_url": base, "url_app": base.removesuffix("/api/v1"), "token_consulta": t["consulta"], "token_administrador": t["administrador"], "permitir_escrituras": permitir, "registro_publico": registro}
for v in env["values"]:
    if v["key"] in valores:
        v["value"] = valores[v["key"]]
fd = os.open(salida, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
with os.fdopen(fd, "w") as f:
    json.dump(env, f)
