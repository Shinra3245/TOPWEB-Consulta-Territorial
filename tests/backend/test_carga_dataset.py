"""Carga del dataset T02: validación previa, atomicidad, idempotencia y seguridad.

SQLite en memoria por defecto (simulación) o PostgreSQL real con TEST_DATABASE_URL.
"""

import csv
import shutil
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.models import Fuente, Indicador, Localidad, Observacion
from app.services import carga_dataset as cd
from app.services.carga_dataset import CargaConflicto, DatasetInvalido, cargar, host_es_local, leer_dataset

from .conftest import USING_POSTGRES


@pytest.fixture
def csvs(tmp_path):
    cat, coo = tmp_path / "cat.csv", tmp_path / "coo.csv"
    shutil.copy(cd.CATALOGO_POR_DEFECTO, cat)
    shutil.copy(cd.COORDENADAS_POR_DEFECTO, coo)
    return cat, coo


def reescribir(path: Path, fn):
    with path.open(encoding="utf-8-sig", newline="") as f:
        filas = list(csv.reader(f))
    filas = fn(filas)
    with path.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(filas)


def errores(csvs):
    with pytest.raises(DatasetInvalido) as e:
        leer_dataset(*csvs)
    return "\n".join(e.value.errores)


# --- Validación -------------------------------------------------------------------------
def test_dataset_real_valido():
    ds = leer_dataset()
    assert len(ds.localidades) == 20 and len(ds.observaciones) == 60
    assert all(k.startswith("11007") and len(k) == 9 for k in ds.localidades)
    assert all(v["latitud"] is not None for v in ds.localidades.values())


def test_conserva_ceros_y_texto_de_clave(csvs):
    reescribir(csvs[0], lambda f: [f[0]] + [["011000001", "Cero", "POBTOT", "2020", "persona", "0", "DISPONIBLE", "INEGI_CENSO_2020"]])
    reescribir(csvs[1], lambda f: [f[0]])
    with pytest.raises(DatasetInvalido) as e:  # fuera del municipio: se rechaza, no se "arregla"
        leer_dataset(*csvs)
    assert "no pertenece al municipio" in "\n".join(e.value.errores)


@pytest.mark.parametrize("mutar,texto", [
    (lambda f: [f[0][:-1]] + f[1:], "encabezado inválido"),
    (lambda f: f + [f[1]], "duplicado"),
    (lambda f: [f[0], f[1][:5] + ["-1"] + f[1][6:]] + f[2:], "valor debe ser un entero"),
    (lambda f: [f[0], f[1][:5] + ["12.0"] + f[1][6:]] + f[2:], "valor debe ser un entero"),
    (lambda f: [f[0], f[1][:5] + [""] + f[1][6:]] + f[2:], "valor debe ser un entero"),
    (lambda f: [f[0], f[1][:5] + ["", "SIN_DATO"] + f[1][7:]] + f[2:], "no admitido"),
    (lambda f: [f[0], f[1][:5] + ["5", "RESERVADO"] + f[1][7:]] + f[2:], "no admitido"),
    (lambda f: [f[0], f[1][:2] + ["INVENTADO"] + f[1][3:]] + f[2:], "indicador desconocido"),
    (lambda f: [f[0], f[1][:4] + ["kg"] + f[1][5:]] + f[2:], "unidad"),
    (lambda f: [f[0], f[1][:3] + ["20x0"] + f[1][4:]] + f[2:], "periodo inválido"),
    (lambda f: [f[0], f[1][:7] + ["OTRA"]] + f[2:], "fuente"),
    (lambda f: [f[0], ["1100700"] + f[1][1:]] + f[2:], "nueve dígitos"),
    (lambda f: [f[0], f[1][:1] + [" "] + f[1][2:]] + f[2:], "nombre_localidad vacío"),
])
def test_catalogo_invalido_rechazado(csvs, mutar, texto):
    reescribir(csvs[0], mutar)
    assert texto in errores(csvs)


@pytest.mark.parametrize("mutar,texto", [
    (lambda f: [f[0], f[1][:2] + ["NaN", "-100.8"] + f[1][4:]] + f[2:], "fuera del rango"),
    (lambda f: [f[0], f[1][:2] + ["Infinity", "-100.8"] + f[1][4:]] + f[2:], "fuera del rango"),
    (lambda f: [f[0], f[1][:2] + ["20.5", "100.8"] + f[1][4:]] + f[2:], "fuera del rango"),   # signo invertido
    (lambda f: [f[0], f[1][:2] + ["-100.8", "20.5"] + f[1][4:]] + f[2:], "fuera del rango"),   # ejes invertidos
    (lambda f: [f[0], f[1][:2] + ["abc", "-100.8"] + f[1][4:]] + f[2:], "no numéricas"),
    (lambda f: [f[0], ["110079999"] + f[1][1:]] + f[2:], "no está en el catálogo"),
    (lambda f: f + [f[1]], "duplicadas"),
    (lambda f: [f[0], f[1][:1] + ["Otro nombre"] + f[1][2:]] + f[2:], "nombre distinto"),
])
def test_coordenadas_invalidas_rechazadas(csvs, mutar, texto):
    reescribir(csvs[1], mutar)
    assert texto in errores(csvs)


def test_coordenadas_ausentes_quedan_nulas_sin_inventar(csvs):
    reescribir(csvs[1], lambda f: f[:2])  # solo la primera localidad con punto
    ds = leer_dataset(*csvs)
    con = [k for k, v in ds.localidades.items() if v["latitud"] is not None]
    assert len(con) == 1


def test_host_local():
    from sqlalchemy.engine import make_url

    assert host_es_local(make_url("postgresql://u:p@127.0.0.1/db"))
    assert host_es_local(make_url("postgresql://u:p@localhost/db"))
    assert not host_es_local(make_url("postgresql://u:p@db.ejemplo.com/db"))


def test_cli_solo_validar_y_rechazo_de_host_remoto(monkeypatch, capsys, csvs):
    assert cd._main(["--solo-validar", "--catalogo", str(csvs[0]), "--coordenadas", str(csvs[1])]) == 0
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:SECRETO@db.externa.example/db")
    assert cd._main(["--catalogo", str(csvs[0]), "--coordenadas", str(csvs[1])]) == 2
    err = capsys.readouterr().err
    assert "no es local" in err and "SECRETO" not in err and "externa.example" not in err


def test_cli_sin_database_url(monkeypatch, csvs):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert cd._main(["--catalogo", str(csvs[0]), "--coordenadas", str(csvs[1])]) == 2


# --- Carga -----------------------------------------------------------------------------
def tx(session, ds, **kw):
    session.commit()  # cierra la transacción implícita de lecturas previas
    with session.begin():
        return cargar(session, ds, **kw)


def conteos(s):
    return {t: s.scalar(select(func.count()).select_from(m)) for t, m in
            dict(f=Fuente, i=Indicador, l=Localidad, o=Observacion).items()}


def test_carga_completa_e_idempotente(session):
    ds = leer_dataset()
    r1 = tx(session, ds)
    assert conteos(session) == {"f": 2, "i": 3, "l": 20, "o": 60}
    assert r1.insertados == {"fuentes": 2, "indicadores": 3, "localidades": 20, "observaciones": 60}
    r2 = tx(session, ds)
    assert r2.insertados == {} and r2.actualizados == {}
    assert r2.sin_cambio == {"fuentes": 2, "indicadores": 3, "localidades": 20, "observaciones": 60}
    assert conteos(session) == {"f": 2, "i": 3, "l": 20, "o": 60}


def test_valores_fuente_conservados(session):
    tx(session, leer_dataset())
    celaya = session.scalar(select(Localidad).where(Localidad.clave_oficial == "110070001"))
    assert celaya.nombre == "Celaya" and celaya.municipio == "Celaya"
    assert celaya.latitud == Decimal("20.5215239") and celaya.longitud == Decimal("-100.8135731")  # 7 decimales sin redondear
    pob = session.scalar(select(Observacion).join(Indicador).where(Observacion.localidad_id == celaya.id, Indicador.clave == "POBTOT"))
    assert (pob.valor, pob.periodo, pob.estado) == (378143, 2020, "DISPONIBLE")
    assert session.get(Fuente, pob.fuente_id).codigo == "INEGI_CENSO_2020"


def test_conflicto_no_pisa_y_revierte_todo(session):
    tx(session, leer_dataset())
    obs = session.scalar(select(Observacion).limit(1))
    original, oid = obs.valor, obs.id
    obs.valor = original + 1  # edición "administrativa"
    session.commit()
    with pytest.raises(CargaConflicto):
        tx(session, leer_dataset())
    assert session.get(Observacion, oid).valor == original + 1
    r = tx(session, leer_dataset(), sobrescribir=True)
    assert r.actualizados == {"observaciones": 1}
    assert session.get(Observacion, oid).valor == original


def test_carga_atomica_ante_fallo(session):
    ds = leer_dataset()
    ds.observaciones[-1].valor = -5  # viola el CHECK de la base
    with pytest.raises(Exception):
        tx(session, ds)
    assert conteos(session) == {"f": 0, "i": 0, "l": 0, "o": 0}


def test_cli_carga_en_postgresql_local(monkeypatch, db_engine, capsys):
    if not USING_POSTGRES:
        pytest.skip("requiere TEST_DATABASE_URL (PostgreSQL real)")
    assert cd._main([]) == 0
    assert cd._main([]) == 0
    out = capsys.readouterr().out
    assert "'observaciones': 60" in out
    with db_engine.connect() as c:
        assert c.scalar(select(func.count()).select_from(Observacion)) == 60


def test_cli_exige_esquema_migrado(monkeypatch, db_engine, capsys):
    if not USING_POSTGRES:
        pytest.skip("requiere TEST_DATABASE_URL (PostgreSQL real)")
    from sqlalchemy import text

    with db_engine.begin() as c:
        c.execute(text("DROP TABLE alembic_version"))
    assert cd._main([]) == 2
    assert "migraciones" in capsys.readouterr().err
