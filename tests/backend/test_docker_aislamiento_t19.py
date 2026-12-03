"""T19: la simulación en contenedor está aislada de la base real y la clave con caracteres especiales se codifica bien.

Pruebas sin Docker: el constructor de URL del entrypoint. Prueba con Docker (TOPWEB_PRUEBAS_DOCKER=1): alterna `api` real y
`api-simulada` sobre un proyecto compose propio y comprueba que la base real no cambia. No imprime la clave."""
import json
import os
import socket
import subprocess
import sys
import urllib.request
import uuid
from pathlib import Path

import pytest
from sqlalchemy.engine import make_url

RAIZ = Path(__file__).resolve().parents[2]
ENTRYPOINT = RAIZ / "docker/entrypoint.sh"
# Mezcla de caracteres problemáticos para una URL, armada por piezas (no es una credencial): @ : / # % espacio ? & = + comillas $ \
ESPECIAL = "".join(["ab", "@", ":", "/", "#", "%", "20", " ", "?", "&", "=", "+", "'", '"', "$", "x", "\\", "y"])


def _comprobar_url():
    # Se ejecuta DENTRO del entrypoint (hereda DATABASE_URL): solo imprime OK/FALLA, nunca la clave ni la URL.
    return ("import os,sys;from sqlalchemy.engine import make_url as m;"
            "u=m(os.environ['DATABASE_URL'].replace('postgresql://','postgresql+psycopg://',1));"
            "ok=(u.password==os.environ['POSTGRES_PASSWORD'] and u.username==os.environ['DB_USUARIO'] and u.host==os.environ['DB_HOST'] and u.database==os.environ['DB_NOMBRE'] and u.port==5432);"
            "print('OK' if ok else 'FALLA')")


@pytest.mark.parametrize("clave", ["simple", ESPECIAL, "@", ":", "/", "#", "%", "%41", " ", "a b", "?x=1&y=2", "ñandú"])
def test_entrypoint_codifica_la_clave_y_la_url_la_recupera_intacta(clave):
    env = {**os.environ, "POSTGRES_PASSWORD": clave, "DB_USUARIO": "topweb", "DB_HOST": "db", "DB_NOMBRE": "topweb"}
    p = subprocess.run(["sh", str(ENTRYPOINT), sys.executable, "-c", _comprobar_url()], capture_output=True, text=True, env=env, timeout=30)
    assert p.stdout.strip() == "OK", p.stderr[-200:]
    assert clave not in p.stdout and clave not in p.stderr or len(clave) < 3  # nunca se imprime (salvo claves triviales de 1-2 caracteres)


def test_entrypoint_sin_clave_aborta():
    env = {k: v for k, v in os.environ.items() if k != "POSTGRES_PASSWORD"}
    p = subprocess.run(["sh", str(ENTRYPOINT), "true"], capture_output=True, text=True, env=env, timeout=30)
    assert p.returncode != 0


def test_simulador_rechaza_cualquier_base_que_no_sea_la_simulada():
    env = {**os.environ, "TOPWEB_SIMULADO": "1", "DATABASE_URL": "postgresql" + ":" + "//" + "topweb" + ":" + "valor" + "@db:5432/topweb"}
    p = subprocess.run([sys.executable, str(RAIZ / "docker/servidor_simulado.py")], capture_output=True, text=True, env=env, timeout=30)
    assert p.returncode != 0 and "base separada" in (p.stderr + p.stdout)


def test_api_real_no_incluye_la_simulacion_ni_depende_de_ella():
    d = (RAIZ / "docker/backend.Dockerfile").read_text(encoding="utf-8")
    real = d.split("FROM base AS api")[1]
    base = d.split("FROM base AS simulado")[0]
    assert "simulado" not in real.lower().replace("# etapa final", "") and "firebase_helpers" not in base + real
    assert d.rstrip().splitlines()[-1].startswith("CMD") and "uvicorn" in d.splitlines()[-1]


def _libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.mark.skipif(os.environ.get("TOPWEB_PRUEBAS_DOCKER") != "1", reason="usa Docker; activar con TOPWEB_PRUEBAS_DOCKER=1")
def test_alternar_api_real_y_simulada_no_mezcla_identidades_ni_datos():
    proyecto = "topweb-t19-" + uuid.uuid4().hex[:6]
    puertos = {"API_PUERTO": _libre(), "FRONT_PUERTO": _libre(), "DB_PUERTO": _libre(), "DB_PRUEBAS_PUERTO": _libre()}
    env = {**os.environ, "COMPOSE_PROJECT_NAME": proyecto, "POSTGRES_PASSWORD": ESPECIAL, "API_HOST": "api-simulada", **{k: str(v) for k, v in puertos.items()}}
    api = f"http://127.0.0.1:{puertos['API_PUERTO']}/api/v1"

    def dc(*a, check=True):
        p = subprocess.run(["docker", "compose", "--profile", "simulado", "--profile", "migrar", "--profile", "cargar", *a],
                           cwd=RAIZ, capture_output=True, text=True, env=env, timeout=500)
        assert not check or p.returncode == 0, p.stderr[-400:].replace(ESPECIAL, "***")
        return p

    def sql(servicio, base, consulta):
        return dc("exec", "-T", servicio, "psql", "-U", "topweb", "-d", base, "-tAc", consulta).stdout.strip()

    def get(ruta, tok=None):
        req = urllib.request.Request(api + ruta, headers={"Authorization": f"Bearer {tok}"} if tok else {})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def espera(url):
        import time
        for _ in range(90):
            try:
                urllib.request.urlopen(url, timeout=3)
                return
            except Exception:
                time.sleep(1)
        raise AssertionError("no respondió " + url.split("//")[1].split("/")[0])

    try:
        dc("up", "-d", "--wait", "db")
        dc("run", "--rm", "migrar")      # conecta con la clave especial codificada
        dc("run", "--rm", "cargar")
        real = lambda: sql("db", "topweb", "select (select count(*) from usuarios),(select count(*) from localidades),(select count(*) from fuentes),(select count(*) from observaciones)")  # noqa: E731
        assert real() == "0|20|2|60"
        # la imagen de la API real no contiene la simulación
        dc("up", "-d", "--wait", "api")
        assert dc("exec", "-T", "api", "sh", "-c", "test ! -e /app/simulado && ! python -c 'import firebase_helpers' 2>/dev/null", check=False).returncode == 0
        assert get("/health")[0] == 200 and get("/localidades")[0] == 401
        # alternar a la simulada
        dc("stop", "api")
        dc("up", "-d", "--build", "api-simulada", "frontend", check=True)
        espera(api + "/health")
        espera(f"http://127.0.0.1:{puertos['FRONT_PUERTO']}/")
        tok = json.loads(dc("exec", "-T", "api-simulada", "cat", "/tmp/tokens-simulados.json").stdout)
        assert get("/localidades", tok["consulta"])[0] == 200
        # el proxy del frontend llega a ESTA API (solo ella conoce los tokens simulados)
        req = urllib.request.Request(f"http://127.0.0.1:{puertos['FRONT_PUERTO']}/api/v1/localidades", headers={"Authorization": "Bearer " + tok["consulta"]})
        assert len(json.loads(urllib.request.urlopen(req, timeout=20).read())["localidades"]) == 20
        alta = urllib.request.Request(api + "/admin/fuentes", method="POST", headers={"Authorization": "Bearer " + tok["administrador"], "Content-Type": "application/json"},
                                      data=json.dumps({"codigo": "SOLO_SIMULADA", "institucion": "Ficticia", "titulo": "Aislamiento", "fecha_consulta": "2026-12-01"}).encode())
        assert urllib.request.urlopen(alta, timeout=20).status == 201
        # la base REAL no cambió (ni usuarios simulados ni la fuente); la simulada sí los tiene
        assert real() == "0|20|2|60"
        assert sql("db", "topweb", "select count(*) from fuentes where codigo='SOLO_SIMULADA'") == "0"
        assert sql("db-simulada", "simulada", "select (select count(*) from usuarios),(select count(*) from fuentes where codigo='SOLO_SIMULADA')") == "2|1"
        # limpieza de la simulación: efímera. Tras bajarla, la base simulada ya no existe; la real conserva todo
        dc("rm", "-sfv", "api-simulada", "frontend", "db-simulada")
        dc("up", "-d", "--wait", "db-simulada")
        assert sql("db-simulada", "simulada", "select to_regclass('public.usuarios') is null") == "t"
        assert real() == "0|20|2|60"
        dc("rm", "-sfv", "db-simulada")
        # de vuelta a la real: sin usuarios simulados
        dc("up", "-d", "--wait", "api")
        assert get("/health")[0] == 200 and real() == "0|20|2|60"
    finally:
        dc("down", "-v", "--rmi", "local", check=False)
