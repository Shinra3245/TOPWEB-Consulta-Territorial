"""Contrato de integración frontend <-> backend T07, con el cliente REAL del frontend.

Incluye el ciclo login/logout del módulo real `sesionFirebase.mjs` con un SDK Firebase simulado.
Levanta la API (uvicorn, 127.0.0.1, puerto libre) con Firebase SIMULADO y la base de pruebas, y ejecuta
`tests/integracion/cliente_contrato.mjs` con Node contra el código de `FRONTEND_DIR` (por defecto
`frontend/` de este checkout; apuntar a otro worktree, p. ej. feature/t06-firebase-cliente, para compararlo).
NO demuestra un recorrido funcional: no hay login Firebase real ni navegador, solo el contrato HTTP.
"""

import json
import os
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

import pytest
import uvicorn

from app.core.auth import FirebaseTokenVerifier, get_token_verifier
from app.core.database import get_session_factory
from app.main import create_app
from app.models import Usuario
from app.services.carga_dataset import cargar, leer_dataset

from .conftest import BACKEND_DIR
from .firebase_helpers import PROJECT_ID, FakeCertificates, make_token

RAIZ = BACKEND_DIR.parent
FRONTEND_DIR = Path(os.environ.get("FRONTEND_DIR", RAIZ / "frontend")).resolve()
SCRIPT = RAIZ / "tests/integracion/cliente_contrato.mjs"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="requiere Node")


@pytest.fixture
def servidor(session_factory, session, monkeypatch):
    # La prueba espera /ready = 503 (sin FIREBASE_PROJECT_ID). Si el shell que lanza pytest lo exporta junto con DATABASE_URL a una base
    # migrada, /ready daría 200 y la prueba fallaba (T14: causa de la falla aislada). Se aísla del entorno del llamador.
    monkeypatch.delenv("FIREBASE_PROJECT_ID", raising=False)
    session.add(Usuario(firebase_uid="u-c", nombre="C", correo="c@e.com", rol="consulta"))
    session.add(Usuario(firebase_uid="u-a", nombre="A", correo="a@e.com", rol="administrador"))
    session.commit()
    with session.begin():
        cargar(session, leer_dataset())
    app = create_app()
    app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=puerto, log_level="warning"))
    hilo = threading.Thread(target=server.run, daemon=True)
    hilo.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{puerto}", app
    server.should_exit = True
    hilo.join(timeout=5)


def ejecutar(base):
    p = subprocess.run(
        ["node", str(SCRIPT), str(FRONTEND_DIR), base, make_token("u-c"), make_token("u-sin-registro")],
        capture_output=True, text=True, timeout=60,
    )
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout.strip().splitlines()[-1])


def test_contrato_con_cliente_real_del_frontend(servidor):
    base, _ = servidor
    r = ejecutar(base)
    print("\nRESULTADO_CONTRATO " + json.dumps({"frontend": str(FRONTEND_DIR), **r}, ensure_ascii=False))
    assert r["health"]["estado"] == "ok"
    # /ready: la base de pruebas no tiene DATABASE_URL de PostgreSQL ni FIREBASE_PROJECT_ID en el proceso -> 503 controlado
    assert r["ready"]["http"] == 503
    # sin sesión: 401 -> «requiere acceso» (ya no 503 NOT_CONFIGURED)
    assert r["sin_token_localidades"]["estado"] == "auth_required" and r["sin_token_localidades"]["http"] == 401
    assert r["sin_token_fuentes"]["estado"] == "auth_required"
    # con token simulado de usuario registrado: datos reales cargados
    assert r["con_token_localidades"] == {"estado": "ok", "items": 20}
    assert r["con_token_fuentes"]["estado"] == "ok" and r["con_token_fuentes"]["items"] == 2
    assert r["localidades_formato"] == {"claves_texto_9": True, "ids_positivos": True, "coordenadas_par": True}
    assert r["fuentes_codigos"] == ["INEGI_CENSO_2020", "INEGI_ITER_2020_GUANAJUATO"]
    assert r["detalle"]["estado"] == "ok" and r["comparacion"]["estado"] == "ok"
    assert all(len(o) == 5 and o[4] == "string" and o[3] == "INEGI_CENSO_2020" for o in r["detalle_campos"]["observaciones"])
    assert r["comparacion_campos"] == ["fuentes", "indicadores", "localidad_a", "localidad_b", "periodo"]
    assert r["comparacion_misma"]["codigo"] == "INVALID_COMPARISON" and r["comparacion_misma"]["http"] == 400
    assert r["detalle_periodo_inexistente"]["codigo"] == "PERIODO_NOT_FOUND"
    assert r["token_invalido"]["http"] == 401
    assert r["sin_registro"]["http"] == 403 and r["sin_registro"]["estado"] == "forbidden"
    # ciclo de sesión con el módulo real y un SDK Firebase simulado: sin sesión no hay Bearer ni red
    c = r["ciclo_sesion"]
    assert c["antes_de_entrar"] == {"estado": "auth_required", "codigo": "AUTH_REQUIRED"}
    assert c["sesion_iniciada"] == "ok"
    assert c["tras_cerrar"] == {"estado": "auth_required", "codigo": "AUTH_REQUIRED"}
    assert c["sin_red_sin_token"] is True
    assert r["sin_configuracion"] == {"configurada": False, "rechaza": "FIREBASE_NOT_CONFIGURED"}


def test_503_de_dependencias_segun_el_frontend(servidor):
    """Registra cómo el frontend interpreta 503 DEPENDENCY_UNAVAILABLE (hallazgo de integración)."""
    base, app = servidor
    app.dependency_overrides[get_session_factory] = lambda: None
    r = ejecutar(base)
    print("\nRESULTADO_503 " + json.dumps({"frontend": str(FRONTEND_DIR), "con_token_localidades": r["con_token_localidades"]}))
    assert r["con_token_localidades"]["http"] == 503 and r["con_token_localidades"]["codigo"] == "DEPENDENCY_UNAVAILABLE"
    assert r["con_token_localidades"]["estado"] == "dependency_unavailable"


def test_fichas_t08_con_modulos_reales_del_frontend(servidor, tmp_path):
    """T08: detalle, comparación y descarga de PDF con los módulos reales de la interfaz (tokens SIMULADOS)."""
    from io import BytesIO

    from pypdf import PdfReader

    base, _ = servidor
    p = subprocess.run(
        ["node", str(RAIZ / "tests/integracion/fichas_t08.mjs"), str(FRONTEND_DIR), base,
         make_token("u-c"), make_token("u-sin-registro"), str(tmp_path)],
        capture_output=True, text=True, timeout=120,
    )
    assert p.returncode == 0, p.stderr
    r = json.loads(p.stdout.strip().splitlines()[-1])
    print("\nRESULTADO_T08 " + json.dumps({"frontend": str(FRONTEND_DIR), **r}, ensure_ascii=False))
    a, b = r["claves"]
    # detalle: periodo explícito, cero/faltantes tal cual, unidad/universo/fuente
    assert r["detalle"]["periodo"] == 2020 and sorted(r["detalle"]["indicadores"]) == ["POBTOT", "VIVPAR_HAB", "VPH_C_ELEC"]
    assert all(f[3] == "INEGI_CENSO_2020" and f[5] == "string" for f in r["detalle"]["filas"])
    assert r["detalle"]["fuentes"] == [["INEGI_CENSO_2020", r["detalle"]["fuentes"][0][1]]]
    assert [i[0] for i in r["comparacion"]["indicadores"]] == ["POBTOT", "VIVPAR_HAB", "VPH_C_ELEC"]
    # gestor: con sesión carga; al salir se borra y no hay datos
    assert r["gestor"] == {"con_sesion": "ok", "tras_salir": "inactiva", "datos_tras_salir": None}
    assert r["errores"] == {"sin_token": {"http": 401, "codigo": "AUTH_REQUIRED"}, "sin_registro": "forbidden",
                            "localidad_inexistente": "no_encontrada", "periodo_sin_datos": "periodo_sin_datos",
                            "comparacion_igual": "comparacion_invalida"}
    # descarga: PDF real con nombre del contrato
    d = r["descarga"]
    assert d["individual"]["tipo"] == "application/pdf" and d["individual"]["archivo"] == f"ficha-{a}-2020.pdf"
    assert d["comparativo"]["archivo"] == f"ficha-comparacion-{a}-{b}-2020.pdf" and d["comparativo"]["bytes"] > 1000
    ti = " ".join(" ".join(pg.extract_text().split()) for pg in PdfReader(BytesIO((tmp_path / "individual.pdf").read_bytes())).pages)
    tc = " ".join(" ".join(pg.extract_text().split()) for pg in PdfReader(BytesIO((tmp_path / "comparativo.pdf").read_bytes())).pages)
    assert a in ti and "Periodo de los datos: 2020" in ti and "POBTOT" in ti and "INEGI_CENSO_2020" in ti.replace(" ", "")
    assert f"A: {a}" in tc and f"B: {b}" in tc and "no se calculan porcentajes" in tc
    e = r["descarga_errores"]
    assert e["sin_token"] == {"http": 401, "codigo": "AUTH_REQUIRED"}
    assert e["sin_registro"]["http"] == 403 and e["inexistente"]["http"] == 404 and e["periodo"]["codigo"] == "PERIODO_NOT_FOUND"
    assert e["mismas"]["codigo"] == "INVALID_COMPARISON" and e["periodo_ausente"] == "ApiError"  # sin periodo la API responde 422; nunca se asume un periodo


def test_administracion_t11_con_modulos_reales_del_frontend(servidor):
    """T11: alta/cambio/baja de observaciones e importación CSV con los módulos reales (tokens SIMULADOS)."""
    base, _ = servidor
    p = subprocess.run(
        ["node", str(RAIZ / "tests/integracion/admin_t11.mjs"), str(FRONTEND_DIR), base,
         make_token("u-a"), make_token("u-c"), make_token("u-sin-registro")],
        capture_output=True, text=True, timeout=120,
    )
    assert p.returncode == 0, p.stderr
    r = json.loads(p.stdout.strip().splitlines()[-1])
    print("\nRESULTADO_T11 " + json.dumps({"frontend": str(FRONTEND_DIR), **r}, ensure_ascii=False))
    assert r["alta"] == {"fase": "ok", "valor": 0}  # el cero es un valor
    assert r["formulario_leido"]["valor"] == "0" and r["formulario_leido"]["estado"] == "DISPONIBLE"
    assert r["cambio"] == {"fase": "ok", "valor": None, "estado": "RESERVADO"}
    assert r["duplicado"] == {"fase": "error", "tipo": "conflicto", "status": 409} and "No se guardó nada" in r["mensaje_409"]
    assert r["validacion"]["tipo"] == "validacion" and r["validacion"]["status"] == 422
    assert {"valor", "periodo"} <= set(r["validacion"]["campos"])
    assert r["sin_token"]["tipo"] == "sesion" and r["sin_token"]["status"] == 401
    assert r["consulta_403"]["tipo"] == "prohibido" and r["sin_registro_403"]["tipo"] == "prohibido"
    assert "no tiene el rol de administrador" in r["mensaje_403"]
    assert r["baja"] == {"fase": "ok"}
    assert r["baja_inexistente"]["status"] == 404
    assert r["csv_ok"] == {"fase": "ok", "insertadas": 2, "en_bd": [[0], [7]]}
    e = r["csv_errores"]
    assert e["tipo"] == "filas" and e["status"] == 422 and e["rollback"] is True and e["sin_cambios"] is True
    assert [f[0] for f in e["filas"]] == [3, 4] and all(f[2] for f in e["filas"])
    assert r["csv_consulta_403"]["tipo"] == "prohibido"
    assert r["csv_sin_nota"]["filas"][0][2] == "NOTA_REQUERIDA"
    assert r["csv_no_csv"]["status"] == 415
    # cerrar sesión con la operación en vuelo o con un error mostrado borra todo
    assert r["logout_en_vuelo"] == {"fase": "reposo", "clave": None, "resultado": None, "error": None}
    assert r["logout_tras_error"]["antes"] == "error"
    assert r["logout_tras_error"]["despues"]["error"] is None and r["logout_tras_error"]["despues"]["fase"] == "reposo"


def test_catalogos_t11b_con_modulos_reales_del_frontend(servidor):
    """T11b: GET /indicadores y administración de localidades, indicadores y fuentes (tokens SIMULADOS)."""
    base, _ = servidor
    p = subprocess.run(
        ["node", str(RAIZ / "tests/integracion/admin_catalogos_t11b.mjs"), str(FRONTEND_DIR), base,
         make_token("u-a"), make_token("u-c"), make_token("u-sin-registro")],
        capture_output=True, text=True, timeout=120,
    )
    assert p.returncode == 0, p.stderr
    r = json.loads(p.stdout.strip().splitlines()[-1])
    print("\nRESULTADO_T11B " + json.dumps({"frontend": str(FRONTEND_DIR), **r}, ensure_ascii=False))
    assert r["indicadores_iniciales"]["fase"] == "ok" and r["indicadores_iniciales"]["claves"] == ["POBTOT", "VIVPAR_HAB", "VPH_C_ELEC"]
    assert r["indicadores_consulta"] == {"fase": "ok"}
    assert r["indicadores_sin_token"]["status"] == 401
    # indicadores
    assert r["ind_alta"] == {"fase": "ok"} and r["ind_dup"]["tipo"] == "conflicto"
    assert r["ind_422"]["tipo"] == "validacion" and {"descripcion", "universo"} <= set(r["ind_422"]["campos"])
    assert "IND_NUEVO" in r["ind_lista"]
    assert r["ind_cambio_cuerpo"] == {"unidad": "viviendas"} and r["ind_cambio"] == {"fase": "ok"} and r["ind_cambio_leido"] == "viviendas"
    assert r["ind_borrar_con_obs_409"]["tipo"] == "conflicto"
    assert r["ind_baja"] == {"fase": "ok"} and r["ind_baja_404"]["status"] == 404 and "IND_NUEVO" not in r["ind_tras_baja"]
    # fuentes
    assert r["fue_alta"] == {"fase": "ok"}
    assert r["fue_enlace"] == {"guardado": "javascript:alert(1)", "hipervinculo": None, "https": "https://www.inegi.org.mx/x"}
    # el servidor valida la fecha antes de armar el campo: el error llega a nivel de cuerpo y la interfaz lo muestra en el aviso general
    assert r["fue_futura_422"]["tipo"] == "validacion" and "futura" in r["fue_futura_mensaje"]
    assert r["fue_dup"]["tipo"] == "conflicto" and r["fue_cambio"] == {"fase": "ok"}
    assert r["fue_vaciar_enlace_local"] == ["enlace"]
    assert r["fue_borrar_con_obs_409"]["tipo"] == "conflicto" and r["fue_baja"] == {"fase": "ok"}
    # localidades
    assert r["loc_alta"] == {"fase": "ok"} and r["loc_nueva"] == {"clave": "001000001", "tipo": "string", "lat": 20.5}
    assert r["loc_422"]["tipo"] == "validacion" and "clave_oficial" in r["loc_422"]["campos"]
    assert r["loc_dup"]["tipo"] == "conflicto"
    assert r["loc_cambio_cuerpo"] == {"latitud": None, "longitud": None} and r["loc_cambio"] == {"fase": "ok"} and r["loc_sin_coord"] == [None, None]
    assert r["loc_solo_una_422"]["status"] == 422
    assert r["loc_borrar_con_obs_409"]["tipo"] == "conflicto"
    assert r["loc_baja"] == {"fase": "ok"} and r["loc_baja_404"]["status"] == 404
    # permisos y sesión
    assert r["consulta_403"] == [403, 403, 403] and r["sin_registro_403"]["tipo"] == "prohibido"
    assert r["sin_token_401"]["status"] == 401
    assert r["salida"]["antes"] == "ok" and r["salida"]["despues"] == {"fase": "reposo", "clave": None, "resultado": None, "error": None}
