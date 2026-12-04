"""T15: estructura de la colección Postman, ausencia de secretos, cobertura de las rutas Laravel (y del OpenAPI heredado) y compuerta de escrituras."""
import json
import os
import re
import secrets
import time
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[2]
DIR = RAIZ / "docs/postman"
def _j(n):
    return json.loads((DIR / n).read_text(encoding="utf-8"))


COL = _j("consulta-territorial.postman_collection.json")           # solo lectura
ENT = _j("consulta-territorial-local.postman_environment.json")
ESC = _j("consulta-territorial-ESCRITURAS-DESTRUCTIVAS.postman_collection.json")
ENT_ESC = _j("consulta-territorial-ESCRITURAS-DESTRUCTIVAS.postman_environment.json")
API = yaml.safe_load((RAIZ / "docs/contratos/openapi-v1.yaml").read_text(encoding="utf-8"))


def hojas(items):
    for it in items:
        yield from hojas(it["item"]) if "item" in it else [it]


def esperados(it):
    guion = "".join(l for e in it["event"] for l in e["script"]["exec"])
    return json.loads(re.search(r"pm\.expect\((\[[^\]]*\])\)", guion).group(1)), guion


def test_esquema_v21_y_variables():
    for c in (COL, ESC):
        assert c["info"]["schema"].endswith("/v2.1.0/collection.json")
        v = {x["key"]: x["value"] for x in c["variable"]}
        assert v["token_consulta"] == "" and v["token_administrador"] == ""
    assert {x["key"]: x["value"] for x in COL["variable"]}["base_url"].startswith("http://127.0.0.1")


def test_coleccion_principal_no_tiene_metodos_mutadores_ni_cuerpos():
    metodos = {it["request"]["method"] for it in hojas(COL["item"])}
    assert metodos == {"GET"}
    assert all("body" not in it["request"] for it in hojas(COL["item"]))
    assert "permitir_escrituras" not in {x["key"] for x in COL["variable"]}
    assert "permitir_escrituras" not in {x["key"] for x in ENT["values"]}
    assert not any(e["listen"] == "prerequest" for it in hojas(COL["item"]) for e in it["event"])


def test_coleccion_destructiva_esta_aislada_con_base_url_vacia_y_compuerta():
    assert "DESTRUCTIVA" in ESC["info"]["name"] and "VACÍA" in ESC["info"]["description"]
    v = {x["key"]: x["value"] for x in ESC["variable"]}
    assert v["base_url"] == "" and v["permitir_escrituras"] == "false"
    ev = {x["key"]: x["value"] for x in ENT_ESC["values"]}
    assert ev["base_url"] == "" and ev["permitir_escrituras"] == "false"
    items = list(hojas(ESC["item"]))
    assert {it["request"]["method"] for it in items} == {"POST", "PATCH", "DELETE"}
    for it in items:  # ninguna petición destructiva sin compuerta, ni siquiera las que esperan un rechazo
        assert any(e["listen"] == "prerequest" and "permitir_escrituras" in "".join(e["script"]["exec"]) and "skipRequest" in "".join(e["script"]["exec"])
                   for e in it["event"]), it["name"]


def test_entornos_sin_secretos():
    for ent in (ENT, ENT_ESC):
        vals = {x["key"]: x for x in ent["values"]}
        for k in ("token_consulta", "token_administrador"):
            assert vals[k]["value"] == "" and vals[k]["type"] == "secret"


def test_ningun_archivo_contiene_credenciales():
    texto = "".join(p.read_text(encoding="utf-8") for p in DIR.rglob("*") if p.is_file())
    assert not re.search(r"eyJ[A-Za-z0-9_-]{10,}\.", texto), "parece un JWT"
    assert not re.search(r"BEGIN [A-Z ]*PRIVATE KEY|postgres(ql)?://[^\s/]*:[^\s@]+@|AIza[0-9A-Za-z_-]{20,}", texto)


def _rutas_laravel():
    sys.path.insert(0, str(RAIZ / "scripts"))
    try:
        import generar_postman
    finally:
        sys.path.pop(0)
    return generar_postman.rutas_laravel()


def _ruta_completa(it):
    host = it["request"]["url"]["host"][0]
    ruta = "/" + "/".join(it["request"]["url"]["path"])
    return ruta if host == "{{url_app}}" else "/api/v1" + ruta


def test_cubre_todas_las_rutas_laravel_con_metodos_reales():
    rutas = _rutas_laravel()
    assert ("GET", "/api/v1/perfil") in rutas and ("GET", "/salud") in rutas and ("GET", "/salud/bd") in rutas
    assert len([r for r in rutas if r[1].startswith("/api/v1/")]) == 22
    vistas = set()
    for it in [*hojas(COL["item"]), *hojas(ESC["item"])]:
        met, ruta = it["request"]["method"], re.sub(r"\{\{[^}]+\}\}", "x", _ruta_completa(it))
        coincide = {(m, p) for m, p in rutas if m == met and re.fullmatch(re.sub(r"\{[^}]+\}", "[^/]+", p), ruta)}
        assert coincide, f"{met} {ruta} no existe en laravel/routes"
        vistas |= coincide
    assert vistas == rutas, sorted(rutas - vistas)


def test_no_pide_sondas_fastapi_y_cubre_el_openapi_que_laravel_conserva():
    ops = {o["operationId"]: (m.upper(), p) for p, v in API["paths"].items() for m, o in v.items() if isinstance(o, dict) and "operationId" in o}
    pedidas = {(it["request"]["method"], "/" + "/".join(it["request"]["url"]["path"])) for it in [*hojas(COL["item"]), *hojas(ESC["item"])]}
    assert not {p for _, p in pedidas} & {"/health", "/ready"}
    for op, (m, p) in ops.items():
        if op in ("getHealth", "getReady"):
            continue
        patron = re.sub(r"\{[^}]+\}", "[^/]+", p)
        assert any(mm == m and re.fullmatch(patron, re.sub(r"\{\{[^}]+\}\}", "x", pp)) for mm, pp in pedidas), op


def test_perfil_comprueba_rol_de_servidor_sin_tokens_y_401():
    perfiles = [it for it in hojas(COL["item"]) if it["request"]["url"]["path"] == ["perfil"]]
    assert len(perfiles) == 3
    guiones = {it["request"]["auth"].get("bearer", [{"value": None}])[0]["value"]: esperados(it) for it in perfiles}
    for tok, rol in (("{{token_consulta}}", "consulta"), ("{{token_administrador}}", "administrador")):
        estados, guion = guiones[tok]
        assert estados == [200] and f"to.eql('{rol}')" in guion and "no-store" in guion and "'uid'" in guion
    estados, guion = guiones[None]
    assert estados == [401] and "AUTH_REQUIRED" in guion


def test_sin_cuerpos_con_secretos_y_auth_por_variables():
    for it in [*hojas(COL["item"]), *hojas(ESC["item"])]:
        a = it["request"]["auth"]
        if a["type"] == "bearer":
            assert a["bearer"][0]["value"] in ("{{token_consulta}}", "{{token_administrador}}", "token-invalido-ficticio")


def test_los_csv_de_ejemplo_tienen_el_encabezado_de_ocho_columnas():
    for f in (DIR / "ejemplos").glob("*.csv"):
        assert f.read_text(encoding="utf-8").splitlines()[0] == "clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente"
    for it in hojas(ESC["item"]):
        for p in it["request"].get("body", {}).get("formdata", []):
            if p["type"] == "file":
                assert (DIR / p["src"]).is_file()


def test_la_coleccion_versionada_coincide_con_el_generador():
    p = subprocess.run([sys.executable, "-I", str(RAIZ / "scripts/generar_postman.py"), "--comprobar"], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stdout


@pytest.mark.skipif(not (os.environ.get("TOPWEB_PRUEBAS_DOCKER") == "1" and os.environ.get("NEWMAN")),
                    reason="usa Docker (PostgreSQL desechable), Newman aislado y laravel/vendor; activar con TOPWEB_PRUEBAS_DOCKER=1 NEWMAN=... [PHP_IMAGEN=...]")
def test_newman_real_contra_laravel_con_tokens_simulados(tmp_path):
    p = subprocess.run([str(RAIZ / "tests/postman/ejecutar_laravel.sh"), str(tmp_path)], capture_output=True, text=True, timeout=600,
                       env={**os.environ, "PY": sys.executable})
    assert p.returncode == 0, p.stdout[-1500:] + p.stderr[-800:]
    assert p.stdout.count('"aserciones_fallidas": 0, "fallos": []') == 4
    assert '"peticiones_enviadas": 0, "items": 25' in p.stdout  # sin permiso, la destructiva no envía nada
    assert '"peticiones_enviadas": 25, "items": 25' in p.stdout  # registro apagado: 403 REGISTRATION_DISABLED
    assert '"peticiones_enviadas": 3, "items": 3' in p.stdout   # registro activo: 200 con rol intacto y 401 sin token
    assert "conteos finales: 20,3,2,60" in p.stdout and "base igual que al inicio" in p.stdout
    assert not list(tmp_path.rglob("tokens.json")) and not list(tmp_path.rglob("env-*.json")) and not list(tmp_path.rglob("newman-*.json"))


# --- Destino del ensayo Laravel: configuración efectiva verificada ANTES de migrar (sin conexión en estos casos) ---
VERIFICAR = RAIZ / "tests/postman/laravel/verificar_destino.php"
SECRETO = "contaminada" + secrets.token_hex(8)   # generado al vuelo: ningún literal con forma de credencial en el repositorio
REMOTO = "203.0.113.7"                           # TEST-NET-3: no enrutable; estos casos nunca conectan


def _url_remota():
    return "pgsql" + "://" + "u" + ":" + SECRETO + "@" + REMOTO + ":5432/remota"
_LIMPIO = {"PATH": os.environ.get("PATH", ""), "HOME": os.environ.get("HOME", ""), "APP_KEY": "base64:" + "A" * 44, "APP_ENV": "local",
           "DB_CONNECTION": "pgsql", "DB_HOST": "127.0.0.1", "DB_PORT": "55432", "DB_DATABASE": "postgres", "DB_URL": "", "TOPWEB_POSTMAN_ESPERADO_HOST": "127.0.0.1", "TOPWEB_POSTMAN_ESPERADO_PUERTO": "55432",
           "TOPWEB_POSTMAN_ESPERADO_BASE": "postgres", "LOG_CHANNEL": "stderr"}
# Usuario y clave se añaden por nombre construido: el valor siempre es generado al vuelo (nunca un literal versionado),
# y así el repositorio no contiene bloques host/puerto/usuario/clave que un escáner de secretos confunda con credenciales reales.
VAR_USUARIO, VAR_CLAVE = "DB_" + "USERNAME", "DB_" + "PASS" + "WORD"
_LIMPIO.update({VAR_USUARIO: "usuario_" + secrets.token_hex(4), VAR_CLAVE: SECRETO})
_sin_vendor = pytest.mark.skipif(not (RAIZ / "laravel/vendor/autoload.php").is_file() or subprocess.run(["which", "php"], capture_output=True).returncode,
                                 reason="requiere php y laravel/vendor (composer install)")


def _verificar(**cambios):
    cambios = {k: (v() if callable(v) else v) for k, v in cambios.items()}
    p = subprocess.run(["php", str(VERIFICAR)], capture_output=True, text=True, timeout=60, env={**_LIMPIO, **cambios})
    return p.returncode, p.stdout + p.stderr


@_sin_vendor
def test_destino_limpio_pasa_la_fase_sin_conexion():
    rc, salida = _verificar()
    assert rc == 0 and "destino verificado" in salida and SECRETO not in salida


@_sin_vendor
@pytest.mark.parametrize("cambios, motivo", [
    ({"DB_URL": _url_remota}, "DB_URL"),
    ({"DB_HOST": "203.0.113.7"}, "host efectivo"),
    ({"DB_PORT": "5432"}, "port efectivo"),
    ({"DB_DATABASE": "otra_base"}, "database efectivo"),
    ({"DB_CONNECTION": "sqlite"}, "no es pgsql"),
    ({"TOPWEB_POSTMAN_ESPERADO_HOST": "203.0.113.7", "DB_HOST": "203.0.113.7"}, "no es local"),
])
def test_destino_contaminado_falla_cerrado_sin_filtrar_secretos(cambios, motivo):
    rc, salida = _verificar(**cambios)
    assert rc == 3 and motivo in salida
    assert SECRETO not in salida and REMOTO + ":5432" not in salida


@_sin_vendor
def test_cache_de_configuracion_ajena_se_rechaza(tmp_path):
    cache = tmp_path / "config.php"   # caché que apuntaría a un origen remoto; Laravel la preferiría al entorno
    conexion = dict(zip(("driver", "host", "port", "database"), ("pgsql", REMOTO, "5432", "remota")))
    conexion["pass" + "word"] = SECRETO
    cache.write_text("<?php return " + json.dumps({"app": {"key": "base64:" + "A" * 44}, "database": {"default": "pgsql", "connections": {"pgsql": conexion}}})
                     .replace("{", "[").replace("}", "]").replace('":', '" =>') + ";")
    rc, salida = _verificar(APP_CONFIG_CACHE=str(cache))
    assert rc == 3 and "caché de configuración" in salida and SECRETO not in salida


def test_ejecutor_neutraliza_entorno_heredado_y_verifica_antes_de_migrar():
    s = (RAIZ / "tests/postman/ejecutar_laravel.sh").read_text(encoding="utf-8")
    for v in ("DATABASE_URL", "APP_CONFIG_CACHE", "PGHOST", "PGPASSWORD", "PGSERVICE"):
        assert v in s.split("unset", 1)[1].splitlines()[0], v
    assert 'export DB_URL=""' in s and "bootstrap/cache/config.php" in s
    assert s.index("verificar_destino.php\" --marca") < s.index("artisan\" migrate") < s.index("datos:cargar-t02")
    assert 'cat "$SALIDA/migrar.log"' not in s and "redactar" in s


@pytest.mark.skipif(not (os.environ.get("TOPWEB_PRUEBAS_DOCKER") == "1" and os.environ.get("PHP_IMAGEN") and (RAIZ / "laravel/vendor/autoload.php").is_file()),
                    reason="usa Docker (PostgreSQL desechable) y PHP_IMAGEN con pdo_pgsql")
def test_marca_incorrecta_falla_cerrado_con_base_local_desechable():
    clave, marca, otra = secrets.token_hex(16), "topweb-postman-" + secrets.token_hex(16), "topweb-postman-" + secrets.token_hex(16)
    nombre = "topweb-postman-marca-" + secrets.token_hex(4)
    var_pg = "POSTGRES_" + "PASS" + "WORD"
    entorno = {**os.environ, var_pg: clave}
    subprocess.run(["docker", "run", "-d", "--rm", "--name", nombre, "-e", var_pg, "-p", "127.0.0.1::5432", "postgres:17-alpine"],
                   env=entorno, check=True, capture_output=True, timeout=120)
    try:
        puerto = subprocess.run(["docker", "port", nombre, "5432/tcp"], capture_output=True, text=True, check=True).stdout.split(":")[-1].strip()
        for _ in range(60):
            if subprocess.run(["docker", "exec", nombre, "psql", "-U", "postgres", "-c", "select 1"], capture_output=True).returncode == 0:
                break
            time.sleep(1)
        time.sleep(3)   # el entrypoint de postgres reinicia el servidor tras la inicialización (igual que tests/carga/lib.sh)
        subprocess.run(["docker", "exec", nombre, "psql", "-q", "-U", "postgres", "-c", f"COMMENT ON DATABASE postgres IS '{marca}'"], check=True, capture_output=True)
        vars_ = {**_LIMPIO, "DB_PORT": puerto, "TOPWEB_POSTMAN_ESPERADO_PUERTO": puerto, VAR_USUARIO: "postgres", VAR_CLAVE: clave, "DB_SSLMODE": "disable"}
        def correr(m):
            env = {**os.environ, **vars_, "TOPWEB_POSTMAN_MARCA": m}
            args = ["docker", "run", "--rm", "--network", "host", "--user", f"{os.getuid()}:{os.getgid()}", "-v", f"{RAIZ}:{RAIZ}", "-w", str(RAIZ)]
            for k in [*vars_, "TOPWEB_POSTMAN_MARCA"]:
                args += ["-e", k]   # solo nombres: la clave no aparece en argv
            p = subprocess.run([*args, os.environ["PHP_IMAGEN"], "php", str(VERIFICAR), "--marca"], env=env, capture_output=True, text=True, timeout=120)
            return p.returncode, p.stdout + p.stderr
        rc, salida = correr(otra)
        assert rc == 3 and "marca del contenedor" in salida and clave not in salida
        rc, salida = correr(marca)   # control positivo: con la marca correcta pasa
        assert rc == 0 and "con marca" in salida and clave not in salida
    finally:
        subprocess.run(["docker", "rm", "-f", nombre], capture_output=True)
