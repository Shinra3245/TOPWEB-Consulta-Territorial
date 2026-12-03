"""API de consulta T07: permisos (401/403), catálogo, fuentes, detalle y comparación.

Firebase SIMULADO (tokens firmados con RSA local; sin proyecto ni red). Base: SQLite en
memoria (simulación) o PostgreSQL real con TEST_DATABASE_URL. Datos de prueba ficticios,
más la carga real del dataset T02 donde se indica.
"""

import datetime as dt
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from app.core.auth import FirebaseTokenVerifier, get_token_verifier
from app.core.database import get_session_factory
from app.main import create_app
from app.models import Fuente, Indicador, Localidad, Observacion, Usuario
from app.services.carga_dataset import cargar, leer_dataset

from .conftest import BACKEND_DIR, USING_POSTGRES
from .firebase_helpers import PROJECT_ID, FakeCertificates, make_token

RUTAS = ["/api/v1/localidades", "/api/v1/fuentes", "/api/v1/indicadores",
         "/api/v1/localidades/011000001?periodo=2020",
         "/api/v1/comparaciones?localidad_a=011000001&localidad_b=011000002&periodo=2020"]


@pytest.fixture
def api(session_factory, session):
    app = create_app()
    app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    session.add_all([
        Usuario(firebase_uid="u-c", nombre="C", correo="c@e.com", rol="consulta"),
        Usuario(firebase_uid="u-a", nombre="A", correo="a@e.com", rol="administrador"),
    ])
    session.commit()
    return TestClient(app)


def auth(uid="u-c"):
    return {"Authorization": f"Bearer {make_token(uid)}"}


@pytest.fixture
def ficticio(session):
    """Datos ficticios: ceros, reservado, faltante de fila, coordenadas nulas, ceros a la izquierda."""
    f1 = Fuente(codigo="F_UNO", institucion="Inst Ficticia", titulo="Fuente ficticia 1", fecha_consulta=dt.date(2026, 1, 2))
    f2 = Fuente(codigo="F_DOS", institucion="Inst Ficticia", titulo="Fuente ficticia 2", enlace="https://ejemplo.invalid", edicion="2020", fecha_consulta=dt.date(2026, 1, 3))
    a = Localidad(clave_oficial="011000001", nombre="Árbol Ficticio", municipio="Celaya", latitud=20.5, longitud=-100.8)
    b = Localidad(clave_oficial="011000002", nombre="Zeta Ficticia", municipio="Celaya")
    c = Localidad(clave_oficial="011000003", nombre="Sin Filas", municipio="Celaya")
    i1 = Indicador(clave="IND_A", descripcion="Ind A", unidad="persona", universo="Universo A")
    i2 = Indicador(clave="IND_B", descripcion="Ind B", unidad="vivienda", universo="Universo B")
    i3 = Indicador(clave="IND_C", descripcion="Ind C", unidad="vivienda", universo="Universo C distinto")
    session.add_all([f1, f2, a, b, c, i1, i2, i3])
    session.flush()
    session.add_all([
        Observacion(localidad_id=a.id, indicador_id=i1.id, fuente_id=f1.id, periodo=2020, valor=0, estado="DISPONIBLE"),
        Observacion(localidad_id=a.id, indicador_id=i2.id, fuente_id=f2.id, periodo=2020, valor=None, estado="RESERVADO", nota="Reservado por la fuente"),
        Observacion(localidad_id=b.id, indicador_id=i1.id, fuente_id=f1.id, periodo=2020, valor=1234, estado="DISPONIBLE"),
        Observacion(localidad_id=b.id, indicador_id=i3.id, fuente_id=f1.id, periodo=2020, valor=7, estado="DISPONIBLE"),
        Observacion(localidad_id=a.id, indicador_id=i1.id, fuente_id=f1.id, periodo=2010, valor=5, estado="DISPONIBLE"),
    ])
    session.commit()


# --- 401 / 403 -------------------------------------------------------------------------
@pytest.mark.parametrize("ruta", RUTAS)
def test_sin_token_401(api, ruta):
    r = api.get(ruta)
    assert r.status_code == 401 and r.json()["error"] == "AUTH_REQUIRED"


@pytest.mark.parametrize("ruta", RUTAS)
def test_token_invalido_401(api, ruta):
    for h in ({"Authorization": "Basic x"}, {"Authorization": "Bearer a.b.c"},
              {"Authorization": f"Bearer {make_token('u-a', aud='otro')}"}):
        r = api.get(ruta, headers=h)
        assert r.status_code == 401 and r.json()["error"] == "AUTH_INVALID"


@pytest.mark.parametrize("ruta", RUTAS)
def test_uid_sin_registro_403(api, ruta):
    r = api.get(ruta, headers=auth("u-desconocido"))
    assert r.status_code == 403 and r.json()["error"] == "FORBIDDEN"


def test_rol_invalido_en_bd_no_existe_por_check(session):
    from sqlalchemy.exc import IntegrityError

    session.add(Usuario(firebase_uid="x", nombre="n", correo="x@e.com", rol="otro"))
    with pytest.raises(IntegrityError):
        session.commit()


def test_claim_de_rol_no_concede_acceso(api):
    t = make_token("u-desconocido", extra={"rol": "administrador", "admin": True})
    assert api.get("/api/v1/localidades", headers={"Authorization": f"Bearer {t}"}).status_code == 403


def test_401_antes_que_422_y_403_antes_que_404(api, ficticio):
    assert api.get("/api/v1/localidades/ABC?periodo=1").status_code == 401
    assert api.get("/api/v1/localidades/999999999?periodo=2020", headers=auth("zzz")).status_code == 403


@pytest.mark.parametrize("uid", ["u-c", "u-a"])
def test_ambos_roles_leen(api, ficticio, uid):
    for ruta in RUTAS:
        assert api.get(ruta, headers=auth(uid)).status_code == 200, ruta


def test_bd_no_configurada_503_tras_autenticar(session_factory):
    app = create_app()
    app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
    app.dependency_overrides[get_session_factory] = lambda: None
    c = TestClient(app)
    assert c.get("/api/v1/fuentes").status_code == 401
    r = c.get("/api/v1/fuentes", headers=auth())
    assert r.status_code == 503 and r.json()["error"] == "DEPENDENCY_UNAVAILABLE"


# --- Catálogo y fuentes -----------------------------------------------------------------
def test_catalogo_orden_q_y_coordenadas_nulas(api, ficticio):
    r = api.get("/api/v1/localidades", headers=auth())
    ls = r.json()["localidades"]
    assert [l["clave_oficial"] for l in ls] == ["011000001", "011000003", "011000002"]  # Árbol, Sin Filas, Zeta
    assert ls[0]["latitud"] == 20.5 and ls[2]["latitud"] is None and ls[2]["longitud"] is None
    assert all(isinstance(l["clave_oficial"], str) for l in ls)
    q = lambda v: [l["nombre"] for l in api.get("/api/v1/localidades", params={"q": v}, headers=auth()).json()["localidades"]]
    assert q("arbol") == ["Árbol Ficticio"] and q("ÁRBOL") == ["Árbol Ficticio"] and q("011000002") == ["Zeta Ficticia"]
    assert q("zzz-nada") == []
    assert api.get("/api/v1/localidades?q=", headers=auth()).status_code == 422


def test_catalogo_vacio_es_200_lista_vacia(api):
    r = api.get("/api/v1/localidades", headers=auth())
    assert r.status_code == 200 and r.json() == {"localidades": []}
    assert api.get("/api/v1/fuentes", headers=auth()).json() == {"fuentes": []}


def test_fuentes(api, ficticio):
    fs = api.get("/api/v1/fuentes", headers=auth()).json()["fuentes"]
    assert [f["codigo"] for f in fs] == ["F_DOS", "F_UNO"]
    assert fs[0] == {"codigo": "F_DOS", "institucion": "Inst Ficticia", "titulo": "Fuente ficticia 2",
                     "enlace": "https://ejemplo.invalid", "edicion": "2020", "fecha_consulta": "2026-01-03"}
    assert fs[1]["enlace"] is None and fs[1]["edicion"] is None


# --- Detalle ---------------------------------------------------------------------------
def test_detalle_conserva_cero_reservado_universo_y_solo_filas_existentes(api, ficticio):
    d = api.get("/api/v1/localidades/011000001?periodo=2020", headers=auth()).json()
    assert d["periodo"] == 2020 and d["localidad"]["clave_oficial"] == "011000001"
    obs = {o["indicador"]: o for o in d["observaciones"]}
    assert set(obs) == {"IND_A", "IND_B"}  # IND_C sin fila: no se materializa
    assert obs["IND_A"]["valor"] == 0 and obs["IND_A"]["estado"] == "DISPONIBLE"  # cero ≠ faltante
    assert obs["IND_B"]["valor"] is None and obs["IND_B"]["estado"] == "RESERVADO" and obs["IND_B"]["nota"] == "Reservado por la fuente"
    assert obs["IND_A"]["unidad"] == "persona" and obs["IND_A"]["universo"] == "Universo A" and obs["IND_A"]["periodo"] == 2020
    assert obs["IND_A"]["fuente"] == "F_UNO" and obs["IND_B"]["fuente"] == "F_DOS"
    assert [f["codigo"] for f in d["fuentes"]] == ["F_DOS", "F_UNO"]


def test_detalle_respeta_periodo_y_localidad_sin_filas(api, ficticio):
    d = api.get("/api/v1/localidades/011000001?periodo=2010", headers=auth()).json()
    assert [o["valor"] for o in d["observaciones"]] == [5]
    d = api.get("/api/v1/localidades/011000003?periodo=2020", headers=auth()).json()
    assert d["observaciones"] == [] and d["fuentes"] == []


def test_detalle_errores(api, ficticio):
    h = auth()
    r = api.get("/api/v1/localidades/011000009?periodo=2020", headers=h)
    assert r.status_code == 404 and r.json()["error"] == "NOT_FOUND"
    r = api.get("/api/v1/localidades/011000001?periodo=1999", headers=h)
    assert r.status_code == 404 and r.json()["error"] == "PERIODO_NOT_FOUND"
    for ruta in ("/api/v1/localidades/1234?periodo=2020", "/api/v1/localidades/11000000x?periodo=2020",
                 "/api/v1/localidades/011000001", "/api/v1/localidades/011000001?periodo=1899",
                 "/api/v1/localidades/011000001?periodo=2101", "/api/v1/localidades/011000001?periodo=abc"):
        r = api.get(ruta, headers=h)
        assert r.status_code == 422 and r.json()["error"] == "VALIDATION_ERROR", ruta


# --- Comparación -----------------------------------------------------------------------
def test_comparacion_lado_a_lado_sin_derivados(api, ficticio):
    r = api.get("/api/v1/comparaciones?localidad_a=011000001&localidad_b=011000002&periodo=2020", headers=auth())
    assert r.status_code == 200
    d = r.json()
    assert set(d) == {"periodo", "localidad_a", "localidad_b", "indicadores", "fuentes"}  # sin ganador/porcentajes
    ind = {x["indicador"]["clave"]: x for x in d["indicadores"]}
    assert list(ind) == ["IND_A", "IND_B", "IND_C"]
    assert ind["IND_A"]["a"]["valor"] == 0 and ind["IND_A"]["b"]["valor"] == 1234
    assert ind["IND_B"]["a"]["estado"] == "RESERVADO" and ind["IND_B"]["a"]["valor"] is None and ind["IND_B"]["b"] is None
    assert ind["IND_C"]["a"] is None and ind["IND_C"]["b"]["valor"] == 7
    assert ind["IND_C"]["indicador"]["universo"] == "Universo C distinto"  # universos distintos, sin mezclar
    assert set(ind["IND_A"]) == {"indicador", "a", "b"}
    assert [f["codigo"] for f in d["fuentes"]] == ["F_DOS", "F_UNO"]
    assert d["localidad_a"]["clave_oficial"] == "011000001" and d["localidad_b"]["latitud"] is None


def test_comparacion_errores(api, ficticio):
    h, base = auth(), "/api/v1/comparaciones"
    r = api.get(f"{base}?localidad_a=011000001&localidad_b=011000001&periodo=2020", headers=h)
    assert r.status_code == 400 and r.json()["error"] == "INVALID_COMPARISON"
    r = api.get(f"{base}?localidad_a=011000001&localidad_b=011000009&periodo=2020", headers=h)
    assert r.status_code == 404 and r.json()["error"] == "NOT_FOUND"
    r = api.get(f"{base}?localidad_a=011000001&localidad_b=011000002&periodo=1999", headers=h)
    assert r.status_code == 404 and r.json()["error"] == "PERIODO_NOT_FOUND"
    for q in ("localidad_a=1&localidad_b=011000002&periodo=2020", "localidad_a=011000001&periodo=2020",
              "localidad_a=011000001&localidad_b=011000002"):
        r = api.get(f"{base}?{q}", headers=h)
        assert r.status_code == 422 and r.json()["error"] == "VALIDATION_ERROR", q


# --- Dataset T02 cargado ---------------------------------------------------------------
def test_lectura_del_dataset_cargado(api, session):
    with session.begin():
        cargar(session, leer_dataset())
    h = auth()
    ls = api.get("/api/v1/localidades", headers=h).json()["localidades"]
    assert len(ls) == 20 and all(l["clave_oficial"].startswith("11007") for l in ls)
    assert all(l["latitud"] is not None for l in ls)
    d = api.get("/api/v1/localidades/110070001?periodo=2020", headers=h).json()
    vals = {o["indicador"]: o["valor"] for o in d["observaciones"]}
    assert vals == {"POBTOT": 378143, "VIVPAR_HAB": 102775, "VPH_C_ELEC": 107992}
    assert all(o["fuente"] == "INEGI_CENSO_2020" and o["universo"] for o in d["observaciones"])
    assert [f["codigo"] for f in d["fuentes"]] == ["INEGI_CENSO_2020"]
    cmp = api.get("/api/v1/comparaciones?localidad_a=110070001&localidad_b=110070143&periodo=2020", headers=h).json()
    assert [(x["a"]["valor"], x["b"]["valor"]) for x in cmp["indicadores"]] == [(378143, 11026), (102775, 2918), (107992, 2914)]
    assert {f["codigo"] for f in api.get("/api/v1/fuentes", headers=h).json()["fuentes"]} == {"INEGI_CENSO_2020", "INEGI_ITER_2020_GUANAJUATO"}
    if USING_POSTGRES:
        celaya = next(l for l in ls if l["clave_oficial"] == "110070001")
        assert celaya["latitud"] == 20.5215239 and celaya["longitud"] == -100.8135731


def test_error_de_bd_durante_la_consulta_503_sin_detalles(api, ficticio, session_factory):
    from sqlalchemy import text
    from sqlalchemy.exc import OperationalError

    class Roto:
        def __call__(self):
            raise OperationalError("SELECT secreto", {"p": "clave"}, Exception("detalle interno"))

    api.app.dependency_overrides[get_session_factory] = lambda: Roto()
    r = api.get("/api/v1/fuentes", headers=auth())
    assert r.status_code == 503 and r.json()["error"] == "DEPENDENCY_UNAVAILABLE"
    assert "secreto" not in r.text and "clave" not in r.text


# --- OpenAPI ---------------------------------------------------------------------------
def test_openapi_coincide_con_contrato():
    raiz = BACKEND_DIR.parent
    p = subprocess.run([sys.executable, "-I", str(raiz / "scripts/verificar_contrato.py")], capture_output=True, text=True, cwd=raiz)
    assert p.returncode == 0, p.stderr + p.stdout
    assert "'implementada': 22" in p.stdout


def test_openapi_rutas_y_sin_header_authorization_expuesto(client):
    o = client.get("/openapi.json").json()
    for p in ("/api/v1/localidades", "/api/v1/localidades/{cvegeo}", "/api/v1/comparaciones", "/api/v1/fuentes", "/api/v1/indicadores"):
        assert {"401", "403", "503"} <= set(o["paths"][p]["get"]["responses"]), p


def test_indicadores_lista_ordenada_vacia_y_sin_inventar(api, ficticio):
    r = api.get("/api/v1/indicadores", headers=auth())
    assert r.status_code == 200 and set(r.json()) == {"indicadores"}
    inds = r.json()["indicadores"]
    assert [i["clave"] for i in inds] == ["IND_A", "IND_B", "IND_C"]
    assert inds[0] == {"clave": "IND_A", "descripcion": "Ind A", "unidad": "persona", "universo": "Universo A"}


def test_indicadores_catalogo_vacio_es_200_lista_vacia(api):
    assert api.get("/api/v1/indicadores", headers=auth()).json() == {"indicadores": []}
