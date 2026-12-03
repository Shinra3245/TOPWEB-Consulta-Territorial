"""T13: pruebas rápidas de las utilidades del ensayo de carga y respaldo (no ejecutan el ensayo, que dura minutos)."""
import importlib.util
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def _carga():
    spec = importlib.util.spec_from_file_location("carga_t13", RAIZ / "tests/carga/carga.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_percentil_nearest_rank():
    p = _carga().percentil
    xs = list(range(1, 101))  # 1..100 ms
    assert p(xs, 50) == 50 and p(xs, 95) == 95 and p(xs, 99) == 99 and p(xs, 100) == 100
    assert p([7], 95) == 7 and p([], 95) is None
    assert p([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 95) == 10  # con pocas muestras el p95 es el máximo


def test_los_scripts_de_carga_no_llevan_credenciales_ni_tokens():
    prohibido = re.compile(r"eyJ[A-Za-z0-9_-]{10,}|postgres(?:ql)?://[^\s\"'<>$]*:[^\s\"'<>@$]+@(?!\$|\{)|BEGIN [A-Z ]*PRIVATE KEY")
    for f in (RAIZ / "tests/carga").glob("*"):
        if not f.is_file():
            continue
        assert not prohibido.search(f.read_text(encoding="utf-8")), f.name
    for f in (RAIZ / "docs/base/evidencias/t13").rglob("*.json"):
        assert not prohibido.search(f.read_text(encoding="utf-8")), f.name
        assert not re.search(r"[0-9a-f]{32}", f.read_text(encoding="utf-8")), f.name  # hashes completos no se versionan


def test_postgres_del_ensayo_es_desechable_y_con_clave_aleatoria():
    lib = (RAIZ / "tests/carga/lib.sh").read_text(encoding="utf-8")
    assert "/dev/urandom" in lib and "--rm" in lib and "127.0.0.1:$puerto" in lib
