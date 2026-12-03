"""Migración Alembic 0001.

- Siempre: generación SQL offline con dialecto PostgreSQL (no se conecta a ninguna BD).
- Solo con TEST_DATABASE_URL (PostgreSQL real): upgrade/downgrade y ausencia de deriva
  entre los modelos y el esquema migrado.
"""

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import inspect

from app.models import Base

from .conftest import USING_POSTGRES, alembic_config

pg = pytest.mark.skipif(not USING_POSTGRES, reason="requiere TEST_DATABASE_URL (PostgreSQL real)")

TABLAS = {"usuarios", "localidades", "indicadores", "fuentes", "observaciones"}


def test_sql_offline_postgresql(monkeypatch, capsys):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@localhost/db")
    command.upgrade(alembic_config(), "head", sql=True)
    sql = capsys.readouterr().out
    for t in TABLAS:
        assert f"CREATE TABLE {t}" in sql
    assert "~ '^[0-9]{9}$'" in sql
    assert "ON DELETE RESTRICT" in sql


@pg
def test_migracion_sin_deriva_y_reversible(db_engine):
    assert TABLAS <= set(inspect(db_engine).get_table_names())
    with db_engine.connect() as conn:
        diffs = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert diffs == []
    command.downgrade(alembic_config(), "base")
    assert not (TABLAS & set(inspect(db_engine).get_table_names()))
    command.upgrade(alembic_config(), "head")
