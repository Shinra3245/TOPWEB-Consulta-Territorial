"""Revisión de enlaces locales de los .md (T14): el repositorio no debe tener enlaces rotos y el verificador debe detectarlos."""
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SCRIPT = RAIZ / "scripts" / "verificar_enlaces_docs.py"


def _correr(raiz):
    return subprocess.run([sys.executable, "-I", str(SCRIPT), str(raiz)], capture_output=True, text=True, timeout=60)


def test_el_repositorio_no_tiene_enlaces_locales_rotos():
    p = _correr(RAIZ)
    assert p.returncode == 0, p.stdout


def test_el_verificador_detecta_archivo_y_ancla_inexistentes(tmp_path):
    (tmp_path / "a.md").write_text("# Titulo\n[ok](b.md) [roto](nada.md) [ancla](b.md#no-existe) [buena](b.md#sección)\n")
    (tmp_path / "b.md").write_text("## Sección\n")
    p = _correr(tmp_path)
    assert p.returncode == 1
    assert "nada.md (no existe)" in p.stdout and "b.md#no-existe (ancla inexistente)" in p.stdout
    assert "b.md#sección" not in p.stdout and "[ok]" not in p.stdout
