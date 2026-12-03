"""Esquema inicial: usuarios, localidades, indicadores, fuentes y observaciones (PostgreSQL).

Revision ID: 0001
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

NOW = sa.text("now()")


def upgrade() -> None:
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("firebase_uid", sa.String(128), nullable=False),
        sa.Column("nombre", sa.String(200), nullable=False),
        sa.Column("correo", sa.String(320), nullable=False),
        sa.Column("rol", sa.String(20), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_usuarios"),
        sa.UniqueConstraint("firebase_uid", name="uq_usuarios_firebase_uid"),
        sa.CheckConstraint("rol IN ('consulta', 'administrador')", name="ck_usuarios_rol_valido"),
        sa.CheckConstraint("length(firebase_uid) BETWEEN 1 AND 128", name="ck_usuarios_uid_longitud"),
        sa.CheckConstraint("length(trim(nombre)) > 0", name="ck_usuarios_nombre_no_vacio"),
        sa.CheckConstraint("length(trim(correo)) > 0", name="ck_usuarios_correo_no_vacio"),
    )
    op.create_index("uq_usuarios_correo_lower", "usuarios", [sa.text("lower(correo)")], unique=True)

    op.create_table(
        "localidades",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("clave_oficial", sa.String(9), nullable=False),
        sa.Column("nombre", sa.String(200), nullable=False),
        sa.Column("municipio", sa.String(100), nullable=False),
        sa.Column("latitud", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitud", sa.Numeric(9, 6), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_localidades"),
        sa.UniqueConstraint("clave_oficial", name="uq_localidades_clave_oficial"),
        sa.CheckConstraint("clave_oficial ~ '^[0-9]{9}$'", name="ck_localidades_cvegeo_nueve_digitos"),
        sa.CheckConstraint("length(trim(nombre)) > 0", name="ck_localidades_nombre_no_vacio"),
        sa.CheckConstraint("length(trim(municipio)) > 0", name="ck_localidades_municipio_no_vacio"),
        sa.CheckConstraint("(latitud IS NULL) = (longitud IS NULL)", name="ck_localidades_coordenadas_par_completo"),
        sa.CheckConstraint("latitud IS NULL OR latitud BETWEEN -90 AND 90", name="ck_localidades_latitud_rango"),
        sa.CheckConstraint("longitud IS NULL OR longitud BETWEEN -180 AND 180", name="ck_localidades_longitud_rango"),
    )

    op.create_table(
        "indicadores",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("clave", sa.String(50), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("unidad", sa.String(100), nullable=False),
        sa.Column("universo", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_indicadores"),
        sa.UniqueConstraint("clave", name="uq_indicadores_clave"),
        sa.CheckConstraint("length(trim(clave)) > 0", name="ck_indicadores_clave_no_vacia"),
        sa.CheckConstraint("length(trim(descripcion)) > 0", name="ck_indicadores_descripcion_no_vacia"),
        sa.CheckConstraint("length(trim(unidad)) > 0", name="ck_indicadores_unidad_no_vacia"),
        sa.CheckConstraint("length(trim(universo)) > 0", name="ck_indicadores_universo_no_vacio"),
    )

    op.create_table(
        "fuentes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("codigo", sa.String(50), nullable=False),
        sa.Column("institucion", sa.String(200), nullable=False),
        sa.Column("titulo", sa.Text(), nullable=False),
        sa.Column("enlace", sa.Text(), nullable=True),
        sa.Column("edicion", sa.String(100), nullable=True),
        sa.Column("fecha_consulta", sa.Date(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_fuentes"),
        sa.UniqueConstraint("codigo", name="uq_fuentes_codigo"),
        sa.CheckConstraint("length(trim(codigo)) > 0", name="ck_fuentes_codigo_no_vacio"),
        sa.CheckConstraint("length(trim(institucion)) > 0", name="ck_fuentes_institucion_no_vacia"),
        sa.CheckConstraint("length(trim(titulo)) > 0", name="ck_fuentes_titulo_no_vacio"),
    )

    op.create_table(
        "observaciones",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("localidad_id", sa.Integer(), nullable=False),
        sa.Column("indicador_id", sa.Integer(), nullable=False),
        sa.Column("fuente_id", sa.Integer(), nullable=False),
        sa.Column("periodo", sa.Integer(), nullable=False),
        sa.Column("valor", sa.BigInteger(), nullable=True),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column("nota", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_observaciones"),
        sa.ForeignKeyConstraint(["localidad_id"], ["localidades.id"], name="fk_observaciones_localidad_id_localidades", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["indicador_id"], ["indicadores.id"], name="fk_observaciones_indicador_id_indicadores", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["fuente_id"], ["fuentes.id"], name="fk_observaciones_fuente_id_fuentes", ondelete="RESTRICT"),
        sa.UniqueConstraint("localidad_id", "indicador_id", "periodo", name="uq_observaciones_localidad_indicador_periodo"),
        sa.CheckConstraint("periodo BETWEEN 1900 AND 2100", name="ck_observaciones_periodo_rango"),
        sa.CheckConstraint("estado IN ('DISPONIBLE', 'SIN_DATO', 'RESERVADO', 'NO_APLICA')", name="ck_observaciones_estado_valido"),
        sa.CheckConstraint(
            "(estado = 'DISPONIBLE' AND valor IS NOT NULL AND valor >= 0) OR (estado <> 'DISPONIBLE' AND valor IS NULL)",
            name="ck_observaciones_valor_segun_estado",
        ),
        sa.CheckConstraint(
            "estado = 'DISPONIBLE' OR (nota IS NOT NULL AND length(trim(nota)) > 0)",
            name="ck_observaciones_nota_si_no_disponible",
        ),
    )
    op.create_index("ix_observaciones_indicador_id", "observaciones", ["indicador_id"])
    op.create_index("ix_observaciones_fuente_id", "observaciones", ["fuente_id"])


def downgrade() -> None:
    op.drop_table("observaciones")
    op.drop_table("fuentes")
    op.drop_table("indicadores")
    op.drop_table("localidades")
    op.drop_index("uq_usuarios_correo_lower", table_name="usuarios")
    op.drop_table("usuarios")
