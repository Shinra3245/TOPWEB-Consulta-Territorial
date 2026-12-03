"""T09: operaciones administrativas e importación CSV atómica.

Firebase SIMULADO (tokens RSA locales; el rol sale de la base por UID). Base: SQLite en
memoria (simulación) o PostgreSQL real con TEST_DATABASE_URL; las pruebas de concurrencia
real solo corren con PostgreSQL. Datos ficticios.
"""

import datetime as dt
import threading

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.auth import FirebaseTokenVerifier, get_token_verifier
from app.core.database import get_session_factory
from app.main import create_app
from app.models import Fuente, Indicador, Localidad, Observacion, Usuario
from app.services import importacion

from .conftest import USING_POSTGRES
from .firebase_helpers import PROJECT_ID, FakeCertificates, make_token

CSV_H = "clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente\n"
OBS = "/api/v1/admin/observaciones"
IMP = "/api/v1/admin/importaciones/observaciones"


@pytest.fixture
def api(session_factory, session):
    app = create_app()
    app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    session.add_all([
        Usuario(firebase_uid="u-c", nombre="C", correo="c@e.com", rol="consulta"),
        Usuario(firebase_uid="u-a", nombre="A", correo="a@e.com", rol="administrador"),
        Fuente(codigo="F1", institucion="Inst", titulo="Fuente 1", fecha_consulta=dt.date(2026, 1, 2)),
        Fuente(codigo="F2", institucion="Inst", titulo="Fuente 2", fecha_consulta=dt.date(2026, 1, 3)),
        Localidad(clave_oficial="011000001", nombre="Árbol", municipio="Celaya"),
        Localidad(clave_oficial="011000002", nombre="Zeta", municipio="Celaya", latitud=20.5, longitud=-100.8),
        Indicador(clave="IND_A", descripcion="A", unidad="persona", universo="U"),
        Indicador(clave="IND_B", descripcion="B", unidad="vivienda", universo="U2"),
    ])
    session.commit()
    return TestClient(app)


def adm():
    return {"Authorization": f"Bearer {make_token('u-a')}"}


def usr(uid):
    return {"Authorization": f"Bearer {make_token(uid)}"}


def n(session, modelo):
    session.expire_all()
    return session.scalar(select(func.count()).select_from(modelo))


LOC = {"clave_oficial": "011000009", "nombre": "Nueva", "municipio": "Celaya"}
OBS_OK = {"localidad": "011000001", "indicador": "IND_A", "periodo": 2020, "valor": 0, "estado": "DISPONIBLE", "fuente": "F1"}
FUE = {"codigo": "F9", "institucion": "I", "titulo": "T", "enlace": None, "edicion": None, "fecha_consulta": "2026-01-05"}
IND = {"clave": "IND_Z", "descripcion": "Z", "unidad": "u", "universo": "U"}

# (método, ruta, cuerpo json válido o None)
OPS = [
    ("post", "/api/v1/admin/localidades", LOC),
    ("patch", "/api/v1/admin/localidades/011000001", {"nombre": "X"}),
    ("delete", "/api/v1/admin/localidades/011000001", None),
    ("post", "/api/v1/admin/indicadores", IND),
    ("patch", "/api/v1/admin/indicadores/IND_A", {"unidad": "x"}),
    ("delete", "/api/v1/admin/indicadores/IND_A", None),
    ("post", "/api/v1/admin/fuentes", FUE),
    ("patch", "/api/v1/admin/fuentes/F1", {"titulo": "x"}),
    ("delete", "/api/v1/admin/fuentes/F1", None),
    ("post", OBS, OBS_OK),
    ("patch", f"{OBS}/011000001/IND_A/2020", {"valor": 1}),
    ("delete", f"{OBS}/011000001/IND_A/2020", None),
    ("post", IMP, None),
]


def llamar(api, op, headers):
    met, ruta, cuerpo = op
    kw = {"headers": headers}
    if cuerpo is not None:
        kw["json"] = cuerpo
    return getattr(api, met)(ruta, **kw)


# --- 401 / 403 (se evalúan antes que 404/409/422) -----------------------------------------
@pytest.mark.parametrize("op", OPS, ids=lambda o: f"{o[0]} {o[1]}")
def test_sin_token_401(api, op):
    r = llamar(api, op, {})
    assert r.status_code == 401 and r.json()["error"] == "AUTH_REQUIRED"


@pytest.mark.parametrize("op", OPS, ids=lambda o: f"{o[0]} {o[1]}")
def test_token_invalido_401(api, op):
    r = llamar(api, op, {"Authorization": f"Bearer {make_token('u-a', aud='otro')}"})
    assert r.status_code == 401 and r.json()["error"] == "AUTH_INVALID"


@pytest.mark.parametrize("op", OPS, ids=lambda o: f"{o[0]} {o[1]}")
@pytest.mark.parametrize("uid", ["u-c", "u-desconocido"])
def test_no_administrador_403(api, session, op, uid):
    antes = (n(session, Localidad), n(session, Observacion), n(session, Fuente), n(session, Indicador))
    r = llamar(api, op, usr(uid))
    assert r.status_code == 403 and r.json()["error"] == "FORBIDDEN"
    assert antes == (n(session, Localidad), n(session, Observacion), n(session, Fuente), n(session, Indicador))


def test_403_antes_que_422_y_404(api):
    # rol consulta con cuerpo inválido sobre un recurso inexistente: 403, no 422/404
    assert api.post("/api/v1/admin/localidades", json={"x": 1}, headers=usr("u-c")).status_code == 403
    assert api.patch("/api/v1/admin/localidades/999999999", json={}, headers=usr("u-c")).status_code == 403
    assert api.delete("/api/v1/admin/fuentes/NOEXISTE", headers=usr("u-c")).status_code == 403


def test_sin_base_503(session_factory):
    app = create_app()
    app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
    app.dependency_overrides[get_session_factory] = lambda: None
    r = TestClient(app).post("/api/v1/admin/localidades", json=LOC, headers=adm())
    assert r.status_code in (403, 503)  # sin base no hay rol que verificar; nunca éxito


def test_cors_preflight_patch_delete(api):
    for met in ("PATCH", "DELETE"):
        r = api.options("/api/v1/admin/localidades/011000001", headers={
            "Origin": "http://localhost:5188", "Access-Control-Request-Method": met,
            "Access-Control-Request-Headers": "authorization,content-type"})
        assert r.status_code == 200 and met in r.headers["access-control-allow-methods"]


# --- Localidades ----------------------------------------------------------------------------
def test_localidad_crud(api, session):
    r = api.post("/api/v1/admin/localidades", json={**LOC, "latitud": 20.1, "longitud": -100.1}, headers=adm())
    assert r.status_code == 201
    j = r.json()
    assert j["clave_oficial"] == "011000009" and j["latitud"] == 20.1 and j["id"] > 0
    r = api.patch("/api/v1/admin/localidades/011000009", json={"nombre": "Renombrada"}, headers=adm())
    assert r.status_code == 200 and r.json()["nombre"] == "Renombrada" and r.json()["latitud"] == 20.1
    r = api.patch("/api/v1/admin/localidades/011000009", json={"latitud": None, "longitud": None}, headers=adm())
    assert r.json()["latitud"] is None and r.json()["longitud"] is None
    assert api.delete("/api/v1/admin/localidades/011000009", headers=adm()).status_code == 204
    assert api.patch("/api/v1/admin/localidades/011000009", json={"nombre": "x"}, headers=adm()).status_code == 404


@pytest.mark.parametrize("cuerpo", [
    {**LOC, "clave_oficial": "11000009"}, {**LOC, "clave_oficial": "01100000X"}, {**LOC, "nombre": "   "},
    {**LOC, "latitud": 20.0}, {**LOC, "latitud": 91, "longitud": 0}, {**LOC, "latitud": 0, "longitud": 181},
    {**LOC, "extra": 1}, {**LOC, "latitud": "20", "longitud": "x"}, {"nombre": "x"},
])
def test_localidad_422(api, session, cuerpo):
    antes = n(session, Localidad)
    r = api.post("/api/v1/admin/localidades", json=cuerpo, headers=adm())
    assert r.status_code == 422 and r.json()["error"] == "VALIDATION_ERROR"
    assert n(session, Localidad) == antes


def test_localidad_cero_a_la_izquierda_y_duplicado(api, session):
    assert api.post("/api/v1/admin/localidades", json=LOC, headers=adm()).status_code == 201
    r = api.post("/api/v1/admin/localidades", json=LOC, headers=adm())
    assert r.status_code == 409 and r.json()["error"] == "CONFLICT"
    session.expire_all()
    assert session.scalar(select(Localidad.clave_oficial).where(Localidad.nombre == "Nueva")) == "011000009"


@pytest.mark.parametrize("cuerpo", [
    {}, {"clave_oficial": "011000005"}, {"nombre": None}, {"latitud": 20.0}, {"latitud": 20.0, "longitud": 500},
])
def test_localidad_patch_422(api, cuerpo):
    r = api.patch("/api/v1/admin/localidades/011000001", json=cuerpo, headers=adm())
    assert r.status_code == 422


def test_localidad_patch_malformado_400_y_ruta_invalida(api):
    r = api.patch("/api/v1/admin/localidades/011000001", content=b"{", headers={**adm(), "content-type": "application/json"})
    assert r.status_code == 400
    assert api.patch("/api/v1/admin/localidades/abc", json={"nombre": "x"}, headers=adm()).status_code == 422


def test_localidad_delete_con_observaciones_409(api, session):
    assert api.post(OBS, json=OBS_OK, headers=adm()).status_code == 201
    r = api.delete("/api/v1/admin/localidades/011000001", headers=adm())
    assert r.status_code == 409 and r.json()["error"] == "CONFLICT"
    assert n(session, Localidad) == 2


def test_delete_inexistente_404(api):
    for ruta in ("/api/v1/admin/localidades/011000777", "/api/v1/admin/indicadores/NO", "/api/v1/admin/fuentes/NO",
                 f"{OBS}/011000001/IND_A/1999"):
        assert api.delete(ruta, headers=adm()).status_code == 404


# --- Indicadores y fuentes ----------------------------------------------------------------
def test_indicador_crud_y_conflictos(api):
    assert api.post("/api/v1/admin/indicadores", json=IND, headers=adm()).status_code == 201
    assert api.post("/api/v1/admin/indicadores", json=IND, headers=adm()).status_code == 409
    r = api.patch("/api/v1/admin/indicadores/IND_Z", json={"universo": "Otro universo"}, headers=adm())
    assert r.status_code == 200 and r.json()["universo"] == "Otro universo" and r.json()["clave"] == "IND_Z"
    assert api.patch("/api/v1/admin/indicadores/IND_Z", json={"clave": "OTRA"}, headers=adm()).status_code == 422
    assert api.patch("/api/v1/admin/indicadores/IND_Z", json={}, headers=adm()).status_code == 422
    assert api.post("/api/v1/admin/indicadores", json={**IND, "clave": "K", "unidad": " "}, headers=adm()).status_code == 422
    assert api.delete("/api/v1/admin/indicadores/IND_Z", headers=adm()).status_code == 204


def test_indicador_y_fuente_referenciados_409(api):
    assert api.post(OBS, json=OBS_OK, headers=adm()).status_code == 201
    assert api.delete("/api/v1/admin/indicadores/IND_A", headers=adm()).status_code == 409
    assert api.delete("/api/v1/admin/fuentes/F1", headers=adm()).status_code == 409
    assert api.delete("/api/v1/admin/fuentes/F2", headers=adm()).status_code == 204


def test_fuente_crud_y_validaciones(api):
    r = api.post("/api/v1/admin/fuentes", json=FUE, headers=adm())
    assert r.status_code == 201 and r.json()["fecha_consulta"] == "2026-01-05"
    assert api.post("/api/v1/admin/fuentes", json=FUE, headers=adm()).status_code == 409
    futura = (dt.date.today() + dt.timedelta(days=2)).isoformat()
    for malo in ({"fecha_consulta": futura}, {"fecha_consulta": "05/01/2026"}, {"fecha_consulta": None}, {"codigo": ""}):
        assert api.post("/api/v1/admin/fuentes", json={**FUE, "codigo": "F10", **malo}, headers=adm()).status_code == 422
    r = api.patch("/api/v1/admin/fuentes/F9", json={"edicion": "2020", "enlace": "https://ejemplo.invalid"}, headers=adm())
    assert r.status_code == 200 and r.json()["edicion"] == "2020"
    assert api.patch("/api/v1/admin/fuentes/F9", json={"codigo": "X"}, headers=adm()).status_code == 422
    assert api.patch("/api/v1/admin/fuentes/F9", json={"fecha_consulta": futura}, headers=adm()).status_code == 422
    assert api.patch("/api/v1/admin/fuentes/NO", json={"titulo": "x"}, headers=adm()).status_code == 404


# --- Observaciones ---------------------------------------------------------------------------
def test_observacion_crud_cero_es_valor(api, session):
    r = api.post(OBS, json={**OBS_OK, "unidad": "persona"}, headers=adm())
    assert r.status_code == 201
    j = r.json()
    assert j["valor"] == 0 and j["estado"] == "DISPONIBLE" and j["localidad"] == "011000001" and j["universo"] == "U"
    assert api.post(OBS, json=OBS_OK, headers=adm()).status_code == 409
    ruta = f"{OBS}/011000001/IND_A/2020"
    r = api.patch(ruta, json={"estado": "SIN_DATO", "valor": None, "nota": "La fuente no publica el dato"}, headers=adm())
    assert r.status_code == 200 and r.json()["valor"] is None and r.json()["estado"] == "SIN_DATO"
    # valor sin estado se valida contra el estado persistido (SIN_DATO)
    assert api.patch(ruta, json={"valor": 5}, headers=adm()).status_code == 422
    r = api.patch(ruta, json={"estado": "DISPONIBLE", "valor": 7, "fuente": "F2"}, headers=adm())
    assert r.status_code == 200 and r.json()["valor"] == 7 and r.json()["fuente"] == "F2"
    assert api.delete(ruta, headers=adm()).status_code == 204
    assert n(session, Observacion) == 0


@pytest.mark.parametrize("cambio", [
    {"valor": 1.5}, {"valor": "3"}, {"valor": -1}, {"valor": True}, {"estado": "DISPONIBLE", "valor": None},
    {"estado": "RESERVADO", "valor": 0, "nota": "n"}, {"estado": "RESERVADO", "valor": None},
    {"estado": "RESERVADO", "valor": None, "nota": "  "}, {"estado": "ZZZ", "valor": None},
    {"periodo": 2021}, {"localidad": "011000002"}, {"unidad": "x"}, {"estado": "NO_APLICA"}, {"fuente": "NO"}, {}, {"valor": 2 ** 70},
])
def test_observacion_patch_422(api, session, cambio):
    api.post(OBS, json=OBS_OK, headers=adm())
    r = api.patch(f"{OBS}/011000001/IND_A/2020", json=cambio, headers=adm())
    assert r.status_code == 422
    session.expire_all()
    o = session.scalar(select(Observacion))
    assert (o.valor, o.estado) == (0, "DISPONIBLE")  # sin cambios parciales


@pytest.mark.parametrize("cambio", [
    {"valor": None}, {"valor": 1.0}, {"valor": "1"}, {"valor": -5}, {"valor": 2 ** 70}, {"estado": "SIN_DATO"},
    {"estado": "SIN_DATO", "valor": 3, "nota": "x"}, {"estado": "SIN_DATO", "valor": None},
    {"localidad": "11"}, {"localidad": "011999999"}, {"indicador": "NO"}, {"fuente": "NO"}, {"periodo": 1800},
    {"periodo": "2020"}, {"unidad": "otra"}, {"extra": 1},
])
def test_observacion_post_422(api, session, cambio):
    r = api.post(OBS, json={**OBS_OK, **cambio}, headers=adm())
    assert r.status_code == 422 and r.json()["error"] == "VALIDATION_ERROR"
    assert n(session, Observacion) == 0


def test_observacion_no_disponible_con_nota(api):
    r = api.post(OBS, json={**OBS_OK, "estado": "RESERVADO", "valor": None, "nota": "Reservado por confidencialidad"}, headers=adm())
    assert r.status_code == 201 and r.json()["valor"] is None and r.json()["nota"].startswith("Reservado")


def test_observacion_patch_404(api):
    assert api.patch(f"{OBS}/011000001/IND_A/2020", json={"valor": 1}, headers=adm()).status_code == 404


# --- Importación CSV -------------------------------------------------------------------------
def csv_post(api, texto, headers=None, ctype="text/csv", nombre="archivo"):
    datos = texto if isinstance(texto, bytes) else texto.encode("utf-8")
    return api.post(IMP, files={nombre: ("o.csv", datos, ctype)}, headers=headers or adm())


OK2 = CSV_H + "011000001,Árbol,IND_A,2020,persona,10,DISPONIBLE,F1\n011000002,Zeta,IND_A,2020,persona,0,DISPONIBLE,F1\n"


def test_import_ok_con_cero_y_bom(api, session):
    r = csv_post(api, b"\xef\xbb\xbf" + OK2.encode())
    assert r.status_code == 201 and r.json() == {"insertadas": 2}
    session.expire_all()
    vals = sorted(session.scalars(select(Observacion.valor)))
    assert vals == [0, 10]
    # idempotencia negativa: reimportar el mismo archivo es DUPLICADO_EN_BD y no cambia nada
    r = csv_post(api, OK2)
    assert r.status_code == 422 and {e["codigo"] for e in r.json()["details"]} == {"DUPLICADO_EN_BD"}
    assert n(session, Observacion) == 2


def codigos(r):
    return [(e["fila"], e["columna"], e["codigo"]) for e in r.json()["details"]]


def test_import_errores_filas_y_rollback_total(api, session):
    texto = CSV_H + "\n".join([
        "011000001,Árbol,IND_A,2020,persona,10,DISPONIBLE,F1",   # válida (línea 2)
        "011000001,Árbol,IND_A,2020,persona,11,DISPONIBLE,F1",   # 3 duplicado en archivo
        "011000009,Nada,IND_A,2020,persona,1,DISPONIBLE,F1",     # 4 localidad inexistente
        "011000002,Mal,IND_A,2020,persona,1,DISPONIBLE,F1",      # 5 nombre
        "011000002,Zeta,IND_Q,2020,persona,1,DISPONIBLE,F1",     # 6 indicador
        "011000002,Zeta,IND_A,2020,vivienda,1,DISPONIBLE,F1",    # 7 unidad
        "011000002,Zeta,IND_A,20x0,persona,1,DISPONIBLE,F1",     # 8 periodo
        "011000002,Zeta,IND_B,2020,vivienda,1.5,DISPONIBLE,F1",  # 9 valor decimal
        "011000002,Zeta,IND_B,2020,vivienda,,DISPONIBLE,F1",     # 10 disponible sin valor
        "011000002,Zeta,IND_B,2021,vivienda,5,RESERVADO,F1",     # 11 reservado con valor (+ nota)
        "011000002,Zeta,IND_B,2022,vivienda,,SIN_DATO,F1",       # 12 sin nota posible
        "011000002,Zeta,IND_B,2023,vivienda,3,DISPONIBLE,NOF",   # 13 fuente
        "011000002,Zeta,IND_B,2023,vivienda,3,XX,F1",            # 14 estado
        "11000002,Zeta,IND_B,2023,vivienda,3,DISPONIBLE,F1",     # 15 clave corta
        "011000002,Zeta,IND_B",                                    # 16 columnas
    ]) + "\n"
    r = csv_post(api, texto)
    assert r.status_code == 422 and r.json()["error"] == "VALIDATION_ERROR"
    c = codigos(r)
    esperado = {
        (3, None, "DUPLICADO_EN_ARCHIVO"), (4, "clave_localidad", "LOCALIDAD_INEXISTENTE"),
        (5, "nombre_localidad", "NOMBRE_NO_COINCIDE"), (6, "indicador", "INDICADOR_INEXISTENTE"),
        (7, "unidad", "UNIDAD_NO_COINCIDE"), (8, "periodo", "PERIODO_INVALIDO"), (9, "valor", "VALOR_INVALIDO"),
        (10, "valor", "ESTADO_VALOR_INCONSISTENTE"), (11, "valor", "ESTADO_VALOR_INCONSISTENTE"),
        (11, "estado", "NOTA_REQUERIDA"), (12, "estado", "NOTA_REQUERIDA"), (13, "fuente", "FUENTE_INEXISTENTE"),
        (14, "estado", "ESTADO_INVALIDO"), (15, "clave_localidad", "CLAVE_INVALIDA"), (16, None, "COLUMNAS_INCORRECTAS"),
    }
    assert esperado <= set(c) and all(f != 2 for f, _, _ in c)
    assert n(session, Observacion) == 0  # la fila 2 válida tampoco se guardó


@pytest.mark.parametrize("texto,codigo", [
    ("", "ENCABEZADO_INVALIDO"),
    ("a,b,c\n1,2,3\n", "ENCABEZADO_INVALIDO"),
    ("clave_localidad,indicador,nombre_localidad,periodo,unidad,valor,estado,fuente\n", "ENCABEZADO_INVALIDO"),
    (CSV_H, "ARCHIVO_SIN_FILAS"),
    (CSV_H + '011000001,"Árbol,IND_A,2020,persona,1,DISPONIBLE,F1\n', "CSV_MALFORMADO"),
])
def test_import_estructura(api, session, texto, codigo):
    r = csv_post(api, texto)
    assert r.status_code == 422 and r.json()["details"][0]["codigo"] == codigo and r.json()["details"][0]["fila"] >= 1
    assert n(session, Observacion) == 0


def test_import_no_utf8(api, session):
    r = csv_post(api, CSV_H.encode() + "011000001,Árbol,IND_A,2020,persona,1,DISPONIBLE,F1\n".encode("latin-1"))
    assert r.status_code == 422 and r.json()["details"][0]["codigo"] == "CODIFICACION_INVALIDA"


def test_import_duplicado_en_bd(api, session):
    assert api.post(OBS, json=OBS_OK, headers=adm()).status_code == 201
    texto = CSV_H + "011000002,Zeta,IND_A,2020,persona,5,DISPONIBLE,F1\n011000001,Árbol,IND_A,2020,persona,5,DISPONIBLE,F1\n"
    r = csv_post(api, texto)
    assert r.status_code == 422 and codigos(r) == [(3, None, "DUPLICADO_EN_BD")]
    assert n(session, Observacion) == 1


def test_import_tope_de_errores(api):
    filas = "".join(f"011000009,X,IND_A,2020,persona,1,DISPONIBLE,F1\n" for _ in range(150))
    r = csv_post(api, CSV_H + filas)
    assert r.status_code == 422 and len(r.json()["details"]) == importacion.MAX_ERRORES
    assert "150" in r.json()["message"]


def test_import_media_type_y_tamano(api, session):
    assert api.post(IMP, json={"a": 1}, headers=adm()).status_code == 415
    assert api.post(IMP, content=OK2, headers={**adm(), "content-type": "text/csv"}).status_code == 415
    assert csv_post(api, OK2, nombre="otro").status_code == 415
    assert csv_post(api, OK2, ctype="image/png").status_code == 415
    grande = CSV_H + ("011000001,Árbol,IND_A,2020,persona,1,DISPONIBLE,F1\n" * 60_000)
    r = csv_post(api, grande)
    assert r.status_code == 413 and r.json()["error"] == "FILE_TOO_LARGE"
    assert n(session, Observacion) == 0


def test_import_colision_en_commit_409_sin_filas_parciales(api, session, session_factory, monkeypatch):
    """Otro administrador inserta una fila del lote DESPUÉS de la validación y ANTES del commit."""
    original = importacion._buscar_existentes

    def con_carrera(sess, claves):
        res = original(sess, claves)
        with session_factory() as otra:
            loc = otra.scalar(select(Localidad).where(Localidad.clave_oficial == "011000002"))
            ind = otra.scalar(select(Indicador).where(Indicador.clave == "IND_A"))
            fue = otra.scalar(select(Fuente).where(Fuente.codigo == "F1"))
            otra.add(Observacion(localidad_id=loc.id, indicador_id=ind.id, fuente_id=fue.id, periodo=2020, valor=99, estado="DISPONIBLE"))
            otra.commit()
        return res

    monkeypatch.setattr(importacion, "_buscar_existentes", con_carrera)
    if not USING_POSTGRES:
        pytest.skip("SQLite serializa escritores: la colisión entre sesiones solo se ejercita en PostgreSQL")
    r = csv_post(api, OK2)
    assert r.status_code == 409 and r.json()["error"] == "CONFLICT"
    session.expire_all()
    assert sorted(session.scalars(select(Observacion.valor))) == [99]  # solo la fila ajena, nada del lote


@pytest.mark.skipif(not USING_POSTGRES, reason="concurrencia real solo con PostgreSQL")
def test_concurrencia_importaciones_y_altas_identicas(api, session):
    """Dos importaciones simultáneas del mismo lote: exactamente una gana; sin filas duplicadas ni parciales."""
    barrera = threading.Barrier(2)
    res = []

    def ir():
        barrera.wait()
        res.append(csv_post(api, OK2).status_code)

    hilos = [threading.Thread(target=ir) for _ in range(2)]
    [h.start() for h in hilos]
    [h.join() for h in hilos]
    assert sorted(res)[0] == 201 and sorted(res)[1] in (409, 422), res
    assert n(session, Observacion) == 2

    # altas individuales simultáneas de la misma clave natural
    session.query(Observacion).delete()
    session.commit()
    barrera = threading.Barrier(4)
    res = []

    def alta():
        barrera.wait()
        res.append(api.post(OBS, json=OBS_OK, headers=adm()).status_code)

    hilos = [threading.Thread(target=alta) for _ in range(4)]
    [h.start() for h in hilos]
    [h.join() for h in hilos]
    assert sorted(res) == [201, 409, 409, 409], res
    assert n(session, Observacion) == 1


@pytest.mark.skipif(not USING_POSTGRES, reason="concurrencia real solo con PostgreSQL")
def test_concurrencia_borrar_localidad_vs_alta_observacion(api, session):
    barrera = threading.Barrier(2)
    res = {}

    def borrar():
        barrera.wait()
        res["d"] = api.delete("/api/v1/admin/localidades/011000001", headers=adm()).status_code

    def alta():
        barrera.wait()
        res["p"] = api.post(OBS, json=OBS_OK, headers=adm()).status_code

    hilos = [threading.Thread(target=borrar), threading.Thread(target=alta)]
    [h.start() for h in hilos]
    [h.join() for h in hilos]
    session.expire_all()
    huerfanas = session.scalar(select(func.count()).select_from(Observacion).where(~Observacion.localidad_id.in_(select(Localidad.id))))
    assert huerfanas == 0  # nunca queda una observación sin localidad
    assert (res["d"], res["p"]) in {(204, 422), (204, 409), (409, 201)}, res


# --- Entradas adversas, caída de BD y cierre de archivos (revisión PR #15) -----------------
def test_import_valor_de_miles_de_digitos_422_sin_500(api, session):
    """int() de >4300 dígitos lanza ValueError: la longitud se acota antes de convertir."""
    enorme = "9" * 100_000  # cabe en 2 MiB y cumple [0-9]+
    texto = (CSV_H + f"011000001,Árbol,IND_A,2020,persona,{enorme},DISPONIBLE,F1\n"
             + "011000002,Zeta,IND_A,2020,persona,5,DISPONIBLE,F1\n")
    assert len(texto) < importacion_max()
    r = csv_post(api, texto)
    assert r.status_code == 422, r.text[:200]
    assert codigos(r) == [(2, "valor", "VALOR_INVALIDO")]
    assert n(session, Observacion) == 0  # la fila 3 válida tampoco se guardó
    # justo en el límite: 19 dígitos > BIGINT_MAX y 20 dígitos son 422; BIGINT_MAX exacto es válido
    for v, ok in (("9223372036854775807", True), ("9223372036854775808", False), ("1" * 20, False), ("0" * 25, False)):
        r = csv_post(api, CSV_H + f"011000001,Árbol,IND_A,2020,persona,{v},DISPONIBLE,F1\n")
        assert (r.status_code == 201) == ok, (v, r.status_code)
        if ok:
            session.query(Observacion).delete()
            session.commit()


def importacion_max():
    from app.api.v1.admin import MAX_BYTES
    return MAX_BYTES


def test_import_otras_entradas_adversas(api, session):
    cuerpos = [
        CSV_H + "011000001,Árbol,IND_A,2020,persona,١٢٣,DISPONIBLE,F1\n",   # dígitos no ASCII
        CSV_H + "011000001,Árbol,IND_A,٢٠٢٠,persona,1,DISPONIBLE,F1\n",
        CSV_H + "011000001,Árbol,IND_A,2020,persona,1,DISPONIBLE," + "F" * 200_000 + "\n",
        CSV_H + "\x00,\x00,\x00,\x00,\x00,\x00,\x00,\x00\n",
        CSV_H + "011000001,Árbol,IND_A,2020,persona,-1,DISPONIBLE,F1\n",
    ]
    for t in cuerpos:
        r = csv_post(api, t)
        assert r.status_code == 422, (t[:60], r.status_code, r.text[:120])
    assert n(session, Observacion) == 0


class _Caida(Exception):
    pass


def _operacional():
    from sqlalchemy.exc import OperationalError
    return OperationalError("SELECT secreto", {"p": "contraseña-secreta"}, Exception("host=db.interno user=admin password=hunter2"))


def _sin_fugas(r):
    assert r.status_code == 503 and r.json()["error"] == "DEPENDENCY_UNAVAILABLE", (r.status_code, r.text)
    for pista in ("hunter2", "secret", "db.interno", "SELECT", "password"):
        assert pista.lower() not in r.text.lower()


@pytest.mark.parametrize("op", [o for o in OPS if o[0] != "post" or o[1] != IMP], ids=lambda o: f"{o[0]} {o[1]}")
def test_caida_de_bd_durante_consulta_503(api, monkeypatch, op):
    from sqlalchemy.orm import Session
    originales = {"execute": Session.execute, "scalar": Session.scalar}
    llamadas = {"n": 0}

    def envolver(nombre):
        def f(self, *a, **k):
            llamadas["n"] += 1
            if llamadas["n"] >= 2:  # la 1.ª consulta es la del rol; las siguientes, la operación
                raise _operacional()
            return originales[nombre](self, *a, **k)
        return f

    monkeypatch.setattr(Session, "execute", envolver("execute"))
    monkeypatch.setattr(Session, "scalar", envolver("scalar"))
    _sin_fugas(llamar(api, op, adm()))


def test_caida_de_bd_en_commit_503_y_sin_cambios(api, session, monkeypatch):
    from sqlalchemy.orm import Session
    original = Session.commit

    def commit_falla(self):
        self.rollback()
        raise _operacional()

    antes = n(session, Localidad)
    monkeypatch.setattr(Session, "commit", commit_falla)
    for op in (OPS[0], OPS[3], OPS[6], OPS[9]):
        _sin_fugas(llamar(api, op, adm()))
    _sin_fugas(csv_post(api, OK2))
    monkeypatch.setattr(Session, "commit", original)
    assert n(session, Localidad) == antes and n(session, Observacion) == 0
    # la API se recupera cuando la base vuelve
    assert api.post(OBS, json=OBS_OK, headers=adm()).status_code == 201


def test_caida_de_bd_durante_validacion_de_importacion_503(api, session, monkeypatch):
    def cae(sess, claves):
        raise _operacional()

    monkeypatch.setattr(importacion, "_buscar_existentes", cae)
    _sin_fugas(csv_post(api, OK2))
    assert n(session, Observacion) == 0


def test_multipart_se_cierra_en_exito_y_en_error(api, monkeypatch):
    from starlette.datastructures import FormData, UploadFile
    cerrados = []
    orig_form, orig_up = FormData.close, UploadFile.close

    async def form_close(self):
        cerrados.append("form")
        await orig_form(self)

    async def up_close(self):
        cerrados.append("archivo")
        await orig_up(self)

    monkeypatch.setattr(FormData, "close", form_close)
    monkeypatch.setattr(UploadFile, "close", up_close)
    for texto, estado in ((OK2, 201), (OK2, 422), (CSV_H, 422), ("a,b\n", 422), (b"\xff\xfe", 422)):
        cerrados.clear()
        assert csv_post(api, texto).status_code == estado
        assert "form" in cerrados and "archivo" in cerrados, (estado, cerrados)
    # error por tipo de parte incorrecto (415): también se cierra
    cerrados.clear()
    assert csv_post(api, OK2, ctype="image/png").status_code == 415
    assert "archivo" in cerrados
    # error por colisión/caída en commit
    from sqlalchemy.orm import Session
    cerrados.clear()
    from sqlalchemy import delete
    with api.app.dependency_overrides[get_session_factory]()() as limpia:
        limpia.execute(delete(Observacion))
        limpia.commit()
    monkeypatch.setattr(Session, "commit", lambda self: (_ for _ in ()).throw(_operacional()))
    assert csv_post(api, OK2).status_code == 503
    assert "archivo" in cerrados


def test_json_malformado_sin_credenciales_400_documentado(api):
    """Excepción conocida y documentada: FastAPI lee el cuerpo antes de resolver la autenticación."""
    r = api.post("/api/v1/admin/localidades", content=b"{", headers={"content-type": "application/json"})
    assert r.status_code == 400
