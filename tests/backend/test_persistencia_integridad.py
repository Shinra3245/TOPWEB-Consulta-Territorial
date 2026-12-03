"""Integridad de datos exigida por la base (CHECK/UNIQUE/FK).

Backend: SQLite en memoria por defecto (simulación; no valida PostgreSQL) o PostgreSQL real
si se define TEST_DATABASE_URL. Los datos son ficticios y no representan cifras de INEGI.
"""

import datetime as dt

import pytest
from sqlalchemy import select
from sqlalchemy.exc import DataError, IntegrityError

from app.models import Fuente, Indicador, Localidad, Observacion, Usuario


@pytest.fixture
def base(session):
    loc = Localidad(clave_oficial="110070001", nombre="Fixture A", municipio="Celaya")
    ind = Indicador(clave="IND_X", descripcion="Ficticio", unidad="Personas", universo="Ficticio")
    fte = Fuente(codigo="FIXTURE", institucion="Prueba", titulo="Fuente ficticia", fecha_consulta=dt.date(2026, 1, 1))
    session.add_all([loc, ind, fte])
    session.commit()
    return loc, ind, fte


def obs(base, **kw):
    loc, ind, fte = base
    d = dict(localidad_id=loc.id, indicador_id=ind.id, fuente_id=fte.id, periodo=2020, valor=5, estado="DISPONIBLE")
    d.update(kw)
    return Observacion(**d)


def rechaza(session, *objs):
    session.add_all(objs)
    # PostgreSQL rechaza el exceso de longitud con DataError (varchar); lo demás, IntegrityError
    with pytest.raises((IntegrityError, DataError)):
        session.commit()
    session.rollback()


# --- CVEGEO ---------------------------------------------------------------------------
def test_cvegeo_conserva_ceros(session):
    session.add(Localidad(clave_oficial="011000001", nombre="Cero inicial", municipio="Celaya"))
    session.commit()
    assert session.scalar(select(Localidad.clave_oficial)) == "011000001"


@pytest.mark.parametrize("clave", ["123", "11007000X", "1100700010", "", "11007 001", "11007000\n"])
def test_cvegeo_invalido_rechazado(session, clave):
    rechaza(session, Localidad(clave_oficial=clave, nombre="X", municipio="Celaya"))


def test_cvegeo_duplicado_rechazado(session, base):
    rechaza(session, Localidad(clave_oficial="110070001", nombre="Otra", municipio="Celaya"))


# --- Coordenadas -----------------------------------------------------------------------
def test_coordenadas_par_o_ambas_nulas(session):
    session.add_all([
        Localidad(clave_oficial="110070010", nombre="Sin", municipio="Celaya"),
        Localidad(clave_oficial="110070011", nombre="Con", municipio="Celaya", latitud=20.5, longitud=-100.8),
    ])
    session.commit()


@pytest.mark.parametrize("kw", [{"latitud": 20.5}, {"longitud": -100.8}, {"latitud": 95, "longitud": 0},
                                {"latitud": 0, "longitud": 181}])
def test_coordenadas_incompletas_o_fuera_de_rango(session, kw):
    rechaza(session, Localidad(clave_oficial="110070012", nombre="X", municipio="Celaya", **kw))


# --- Observaciones ---------------------------------------------------------------------
def test_cero_disponible_es_valido(session, base):
    session.add(obs(base, valor=0))
    session.commit()


@pytest.mark.parametrize("kw", [
    dict(estado="DISPONIBLE", valor=None),
    dict(estado="DISPONIBLE", valor=-1),
    dict(estado="SIN_DATO", valor=0, nota="n"),
    dict(estado="RESERVADO", valor=3, nota="n"),
    dict(estado="NO_APLICA", valor=1, nota="n"),
    dict(estado="SIN_DATO", valor=None, nota=None),
    dict(estado="SIN_DATO", valor=None, nota="   "),
    dict(estado="INVENTADO", valor=None, nota="n"),
    dict(periodo=1899), dict(periodo=2101),
])
def test_observacion_invalida_rechazada(session, base, kw):
    rechaza(session, obs(base, **kw))


@pytest.mark.parametrize("estado", ["SIN_DATO", "RESERVADO", "NO_APLICA"])
def test_estados_no_disponibles_con_null_y_nota(session, base, estado):
    session.add(obs(base, estado=estado, valor=None, nota="Fundamento de la fuente"))
    session.commit()


def test_una_observacion_por_localidad_indicador_periodo(session, base):
    session.add(obs(base))
    session.commit()
    rechaza(session, obs(base, valor=9))
    session.add(obs(base, periodo=2010))  # otro periodo: permitido
    session.commit()


def test_fuente_obligatoria(session, base):
    rechaza(session, obs(base, fuente_id=None))


def test_fk_inexistente_rechazada(session, base):
    rechaza(session, obs(base, localidad_id=9999))


@pytest.mark.parametrize("idx", [0, 1, 2])
def test_no_se_borra_lo_referenciado(session, base, idx):
    session.add(obs(base))
    session.commit()
    session.delete(base[idx])
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


# --- Usuarios --------------------------------------------------------------------------
def test_usuario_valido_y_sin_columnas_de_contrasena():
    cols = {c.name for c in Usuario.__table__.columns}
    assert cols == {"id", "firebase_uid", "nombre", "correo", "rol", "creado_en", "actualizado_en"}


def test_rol_invalido_y_uid_correo_unicos(session):
    rechaza(session, Usuario(firebase_uid="u0", nombre="N", correo="n@e.com", rol="superadmin"))
    session.add(Usuario(firebase_uid="u1", nombre="N", correo="N@e.com", rol="consulta"))
    session.commit()
    rechaza(session, Usuario(firebase_uid="u1", nombre="N", correo="otro@e.com", rol="consulta"))
    rechaza(session, Usuario(firebase_uid="u2", nombre="N", correo="n@E.com", rol="consulta"))
    rechaza(session, Usuario(firebase_uid="", nombre="N", correo="z@e.com", rol="consulta"))
