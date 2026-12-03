"""Coordenadas con 7 decimales (ITER publica 7; con 6 se redondeaba el dato fuente).

Revision ID: 0002
Revises: 0001
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("localidades", "latitud", type_=sa.Numeric(10, 7), existing_type=sa.Numeric(9, 6), existing_nullable=True)
    op.alter_column("localidades", "longitud", type_=sa.Numeric(10, 7), existing_type=sa.Numeric(9, 6), existing_nullable=True)


def downgrade() -> None:
    # Reduce la precisión: redondea a 6 decimales (pérdida controlada del séptimo).
    op.alter_column("localidades", "latitud", type_=sa.Numeric(9, 6), existing_type=sa.Numeric(10, 7), existing_nullable=True)
    op.alter_column("localidades", "longitud", type_=sa.Numeric(9, 6), existing_type=sa.Numeric(10, 7), existing_nullable=True)
