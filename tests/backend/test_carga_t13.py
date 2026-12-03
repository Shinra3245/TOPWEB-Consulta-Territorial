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


# ---------------------------------------------------------------- T13b: revisión de scripts (seguridad)
import json  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402

import pytest  # noqa: E402

CARGA = RAIZ / "tests/carga"
CLAVE = "Cl4v3-N0-Imprimible-9z"  # valor de prueba: nunca debe aparecer en una salida
RUTAS_RARAS = [
    "dir con espacios",
    'dir "comillas dobles"',
    "dir 'comillas simples'",
    "dir $(echo INYECTADO) `echo INYECTADO`",
    "dir ; echo INYECTADO #",
    'dir """ + __import__("os").system("echo INYECTADO") + """',
    "dir ñandú ü & | > <",
    "dir con\nsalto",
]


def _seg():
    spec = importlib.util.spec_from_file_location("seguridad_t13", CARGA / "seguridad.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.mark.parametrize("host,esperado", [
    ("127.0.0.1", True), ("localhost", True), ("::1", True), ("127.5.5.5", True),
    ("10.0.0.5", False), ("192.168.1.9", False), ("0.0.0.0", False), ("example.com", False), ("", False), (None, False),
    ("127.0.0.1.evil.com", False), ("localhost.evil.com", False),
])
def test_host_local(host, esperado):
    assert _seg().host_es_local(host) is esperado


def test_url_remota_se_rechaza_sin_filtrar_la_clave():
    seg = _seg()
    for url in (f"postgresql://postgres:{CLAVE}@10.1.2.3:5432/postgres", f"postgresql://u:{CLAVE}@db.ejemplo.com/x",
                f"postgresql://127.0.0.1:{CLAVE}@evil.com/x", f"mysql://u:{CLAVE}@127.0.0.1/x"):
        with pytest.raises(SystemExit) as e:
            seg.exigir_url_local(url, "base")
        assert CLAVE not in str(e.value) and "evil.com" not in str(e.value) and "10.1.2.3" not in str(e.value)
    assert seg.exigir_url_local(f"postgresql://postgres:{CLAVE}@127.0.0.1:5432/postgres", "base")
    assert seg.exigir_url_local(f"postgresql+psycopg://postgres:{CLAVE}@localhost/postgres", "base")


def test_base_http_de_la_api_debe_ser_loopback():
    seg = _seg()
    assert seg.exigir_base_http_local("http://127.0.0.1:8020")
    for malo in ("http://example.com", "https://127.0.0.1", "http://127.0.0.1@evil.com", "http://10.0.0.1:80"):
        with pytest.raises(SystemExit):
            seg.exigir_base_http_local(malo)


def _correr(args, env=None, **kw):
    e = {**os.environ, **(env or {})}
    return subprocess.run(args, capture_output=True, text=True, timeout=60, env=e, **kw)


def test_carga_no_lee_ni_envia_tokens_a_una_api_no_local(tmp_path):
    tokens = tmp_path / "no-existe.json"  # si se abriera ANTES de validar, fallaría con FileNotFoundError
    p = _correr([sys.executable, str(CARGA / "carga.py"), "--base", "http://example.com:8020", "--tokens", str(tokens), "--salida", str(tmp_path / "r.json")])
    assert p.returncode != 0 and "no se envían tokens" in (p.stderr + p.stdout)
    assert "FileNotFoundError" not in p.stderr


def test_verificador_rechaza_urls_por_argv_y_no_las_imprime():
    p = _correr([sys.executable, str(CARGA / "verificar_restauracion.py"), f"postgresql://postgres:{CLAVE}@127.0.0.1:1/postgres"],
                env={"TOPWEB_VERIF_ORIGEN": f"postgresql://postgres:{CLAVE}@127.0.0.1:1/postgres", "TOPWEB_VERIF_DESTINO": f"postgresql://postgres:{CLAVE}@127.0.0.1:1/postgres"})
    assert p.returncode != 0 and "variables de entorno" in (p.stderr + p.stdout)
    assert CLAVE not in p.stdout + p.stderr


def test_verificador_rechaza_bases_remotas_y_variables_ausentes():
    env = {"TOPWEB_VERIF_ORIGEN": f"postgresql://postgres:{CLAVE}@203.0.113.7:5432/postgres", "TOPWEB_VERIF_DESTINO": f"postgresql://postgres:{CLAVE}@127.0.0.1:1/postgres"}
    p = _correr([sys.executable, str(CARGA / "verificar_restauracion.py")], env=env)
    assert p.returncode != 0 and "no es local" in (p.stderr + p.stdout) and CLAVE not in p.stdout + p.stderr and "203.0.113.7" not in p.stdout + p.stderr
    limpio = {k: v for k, v in os.environ.items() if not k.startswith("TOPWEB_VERIF")}
    p = subprocess.run([sys.executable, str(CARGA / "verificar_restauracion.py")], capture_output=True, text=True, timeout=60, env=limpio)
    assert p.returncode != 0 and "TOPWEB_VERIF_ORIGEN" in (p.stderr + p.stdout)


def test_servidor_de_carga_rechaza_una_base_no_local(tmp_path):
    p = _correr([sys.executable, str(CARGA / "servidor.py")],
                env={"TOPWEB_CARGA_DB": f"postgresql://postgres:{CLAVE}@198.51.100.20:5432/produccion", "TOPWEB_CARGA_OUT": str(tmp_path)})
    assert p.returncode != 0 and "no es local" in (p.stderr + p.stdout)
    assert CLAVE not in p.stdout + p.stderr and "198.51.100.20" not in p.stdout + p.stderr
    assert not (tmp_path / "tokens.json").exists()  # ningún token se generó


@pytest.mark.parametrize("nombre", RUTAS_RARAS)
def test_escribir_resumen_con_rutas_y_valores_raros_no_ejecuta_nada(tmp_path, nombre):
    d = tmp_path / nombre
    d.mkdir()
    filas = d / "filas.csv"
    filas.write_text("localidades,20\nusuarios,2\n", encoding="utf-8")
    salida = d / "respaldo.json"
    valor_raro = 'v"a\'l$(echo INYECTADO)`x`;\n'
    p = _correr([sys.executable, str(CARGA / "escribir_resumen.py"), str(salida), str(filas), f"nota={valor_raro}", "n=5", "ok=true", "x=1.5"])
    assert p.returncode == 0, p.stderr
    datos = json.loads(salida.read_text(encoding="utf-8"))
    assert datos["nota"] == valor_raro and datos["n"] == 5 and datos["ok"] is True and datos["x"] == 1.5
    assert datos["filas"] == [["localidades", "20"], ["usuarios", "2"]]
    assert "INYECTADO" not in p.stdout  # nada se ejecutó


def test_escribir_resumen_rechaza_argumentos_mal_formados(tmp_path):
    f = tmp_path / "f.csv"
    f.write_text("a,1\n")
    p = _correr([sys.executable, str(CARGA / "escribir_resumen.py"), str(tmp_path / "o.json"), str(f), "sin-igual"])
    assert p.returncode != 0 and not (tmp_path / "o.json").exists()


def test_los_scripts_no_interpolan_ni_pasan_claves_por_argv():
    for nombre in ("respaldo.sh", "ejecutar.sh", "lib.sh"):
        texto = (CARGA / nombre).read_text(encoding="utf-8")
        for m in re.finditer(r"<<-?\s*(['\"]?)([A-Za-z_]+)\1", texto):
            assert m.group(1), f"{nombre}: heredoc sin comillas ({m.group(2)}) interpolaría variables en el código"
        assert not re.search(r"verificar_restauracion\.py\"?\s+\"?\$PG_", texto), f"{nombre}: URL con clave por argv"
        assert 'POSTGRES_PASSWORD="$' not in texto.replace('POSTGRES_PASSWORD="$clave" docker run', ""), f"{nombre}: clave en argv de docker"
        assert "-e POSTGRES_PASSWORD=" not in texto
    assert "-e POSTGRES_PASSWORD " in (CARGA / "lib.sh").read_text(encoding="utf-8")


def _bash(script, *args):
    return subprocess.run(["bash", "-c", script, "bash", *args], capture_output=True, text=True, timeout=30,
                          env={**os.environ, "PY": sys.executable})


@pytest.mark.parametrize("final", ["exit 3", "kill -TERM $$; sleep 5", "kill -INT $$; sleep 5", "kill -HUP $$; sleep 5", "false"])
def test_los_tokens_temporales_se_borran_en_error_e_interrupcion(tmp_path, final):
    d = tmp_path / 'ruta con "comillas" y $(x)'
    d.mkdir()
    script = f'source "{CARGA}/lib.sh"; D="$1"; registrar_temporal "$D/tokens.json"; echo secreto-de-prueba > "$D/tokens.json"; {final}'
    p = _bash(script, str(d))
    assert p.returncode != 0
    assert not (d / "tokens.json").exists(), f"quedó el archivo con '{final}'"


def test_los_tokens_se_borran_tambien_sin_error(tmp_path):
    d = tmp_path / "ok"
    d.mkdir()
    p = _bash(f'source "{CARGA}/lib.sh"; registrar_temporal "$1/tokens.json"; echo x > "$1/tokens.json"; exit 0', str(d))
    assert p.returncode == 0 and not (d / "tokens.json").exists()


def test_el_servidor_escribe_los_tokens_con_permiso_privado():
    texto = (CARGA / "servidor.py").read_text(encoding="utf-8")
    assert "0o600" in texto and "exp_delta=3600" in texto and "exigir_base_vacia" in texto


# --- con Docker real (lento: ~1 min); se activa con TOPWEB_PRUEBAS_DOCKER=1
docker = pytest.mark.skipif(not (shutil.which("docker") and os.environ.get("TOPWEB_PRUEBAS_DOCKER") == "1"),
                            reason="requiere Docker y TOPWEB_PRUEBAS_DOCKER=1")


def _contenedores_t13():
    return subprocess.run(["docker", "ps", "-a", "--format", "{{.Names}}"], capture_output=True, text=True).stdout.split()


@docker
def test_respaldo_con_ruta_de_salida_hostil(tmp_path):
    antes = {c for c in _contenedores_t13() if c.startswith("topweb-t13-")}
    d = tmp_path / 'salida "rara" $(touch INYECTADO) `touch INYECTADO2`; \'x\''
    p = subprocess.run([str(CARGA / "respaldo.sh"), str(d)], capture_output=True, text=True, timeout=300, env={**os.environ, "PY": sys.executable})
    assert p.returncode == 0, p.stderr[-800:]
    r = json.loads((d / "respaldo.json").read_text(encoding="utf-8"))
    assert r["verificacion_exit"] == 0 and r["control_negativo_detectado"] is True and r["origen_sin_cambios"] is True
    assert not list(tmp_path.glob("**/INYECTADO*")) and not (Path.cwd() / "INYECTADO").exists()
    assert CLAVE not in p.stdout + p.stderr
    assert not re.search(r"postgres(?:ql)?://[^\s]*:[^\s@]+@", p.stdout + p.stderr)  # ninguna URL con clave en la salida
    assert {c for c in _contenedores_t13() if c.startswith("topweb-t13-")} == antes  # contenedores retirados


@docker
def test_interrumpir_el_ensayo_de_carga_borra_los_tokens(tmp_path):
    d = tmp_path / "salida con espacios y 'comillas'"
    p = subprocess.Popen([str(CARGA / "ejecutar.sh"), str(d), "20"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         env={**os.environ, "PY": sys.executable}, start_new_session=True)
    tokens = d / "tokens.json"
    try:
        for _ in range(240):
            if tokens.exists() and tokens.stat().st_size > 0:
                break
            time.sleep(0.5)
        assert tokens.exists(), "el servidor no llegó a escribir los tokens"
        assert oct(tokens.stat().st_mode & 0o777) == "0o600"
        time.sleep(3)  # ya hay carga en curso
        os.killpg(p.pid, signal.SIGINT)
        p.wait(timeout=60)
    finally:
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGKILL)
    assert not tokens.exists(), "los tokens sobrevivieron a la interrupción"
    time.sleep(2)
    assert not [c for c in _contenedores_t13() if c.startswith("topweb-t13-")]
