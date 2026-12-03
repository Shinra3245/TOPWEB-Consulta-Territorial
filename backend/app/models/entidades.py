"""Entidades relacionales del dominio (PostgreSQL).

Las reglas de integridad viven también en la base (CHECK/UNIQUE/FK), no solo en Pydantic.
La migración `migrations/versions/0001_*.py` es la definición normativa del esquema en
PostgreSQL; estas clases deben coincidir con ella (hay una prueba de deriva).
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql.expression import ColumnElement

from app.models.base import Base

ROLES = ("consulta", "administrador")
ESTADOS = ("DISPONIBLE", "SIN_DATO", "RESERVADO", "NO_APLICA")


class _SoloNueveDigitos(ColumnElement):
    """Expresión CHECK: texto de exactamente nueve dígitos (conserva ceros a la izquierda)."""

    inherit_cache = True
    type = Boolean()
    _traverse_internals: list = []

    def __init__(self, column_name: str) -> None:
        self.column_name = column_name


@compiles(_SoloNueveDigitos)
def _digits_default(element, compiler, **kw):  # PostgreSQL (destino real)
    return f"{element.column_name} ~ '^[0-9]{{9}}$'"


@compiles(_SoloNueveDigitos, "sqlite")
def _digits_sqlite(element, compiler, **kw):  # solo para pruebas rápidas sin PostgreSQL
    return f"({element.column_name} GLOB '[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]' AND length({element.column_name}) = 9)"


class Usuario(Base):
    """Usuario autorizado. La identidad vive en Firebase; aquí solo UID y rol de servidor.

    No hay contraseña ni hash propios.
    """

    __tablename__ = "usuarios"
    __table_args__ = (
        CheckConstraint("rol IN ('consulta', 'administrador')", name="rol_valido"),
        CheckConstraint("length(firebase_uid) BETWEEN 1 AND 128", name="uid_longitud"),
        CheckConstraint("length(trim(nombre)) > 0", name="nombre_no_vacio"),
        CheckConstraint("length(trim(correo)) > 0", name="correo_no_vacio"),
        UniqueConstraint("firebase_uid", name="uq_usuarios_firebase_uid"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    firebase_uid: Mapped[str] = mapped_column(String(128), nullable=False)
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    correo: Mapped[str] = mapped_column(String(320), nullable=False)
    rol: Mapped[str] = mapped_column(String(20), nullable=False)
    creado_en: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    actualizado_en: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


Index("uq_usuarios_correo_lower", func.lower(Usuario.correo), unique=True)


class Localidad(Base):
    __tablename__ = "localidades"
    __table_args__ = (
        UniqueConstraint("clave_oficial", name="uq_localidades_clave_oficial"),
        CheckConstraint(_SoloNueveDigitos("clave_oficial"), name="cvegeo_nueve_digitos"),
        CheckConstraint("length(trim(nombre)) > 0", name="nombre_no_vacio"),
        CheckConstraint("length(trim(municipio)) > 0", name="municipio_no_vacio"),
        CheckConstraint(
            "(latitud IS NULL) = (longitud IS NULL)", name="coordenadas_par_completo"
        ),
        CheckConstraint("latitud IS NULL OR latitud BETWEEN -90 AND 90", name="latitud_rango"),
        CheckConstraint("longitud IS NULL OR longitud BETWEEN -180 AND 180", name="longitud_rango"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    clave_oficial: Mapped[str] = mapped_column(String(9), nullable=False)
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    municipio: Mapped[str] = mapped_column(String(100), nullable=False)
    latitud: Mapped[Decimal | None] = mapped_column(Numeric(10, 7), nullable=True)
    longitud: Mapped[Decimal | None] = mapped_column(Numeric(10, 7), nullable=True)

    observaciones: Mapped[list["Observacion"]] = relationship(back_populates="localidad", passive_deletes=True)


class Indicador(Base):
    __tablename__ = "indicadores"
    __table_args__ = (
        UniqueConstraint("clave", name="uq_indicadores_clave"),
        CheckConstraint("length(trim(clave)) > 0", name="clave_no_vacia"),
        CheckConstraint("length(trim(descripcion)) > 0", name="descripcion_no_vacia"),
        CheckConstraint("length(trim(unidad)) > 0", name="unidad_no_vacia"),
        CheckConstraint("length(trim(universo)) > 0", name="universo_no_vacio"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    clave: Mapped[str] = mapped_column(String(50), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    unidad: Mapped[str] = mapped_column(String(100), nullable=False)
    universo: Mapped[str] = mapped_column(Text, nullable=False)

    observaciones: Mapped[list["Observacion"]] = relationship(back_populates="indicador", passive_deletes=True)


class Fuente(Base):
    __tablename__ = "fuentes"
    __table_args__ = (
        UniqueConstraint("codigo", name="uq_fuentes_codigo"),
        CheckConstraint("length(trim(codigo)) > 0", name="codigo_no_vacio"),
        CheckConstraint("length(trim(institucion)) > 0", name="institucion_no_vacia"),
        CheckConstraint("length(trim(titulo)) > 0", name="titulo_no_vacio"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(50), nullable=False)
    institucion: Mapped[str] = mapped_column(String(200), nullable=False)
    titulo: Mapped[str] = mapped_column(Text, nullable=False)
    enlace: Mapped[str | None] = mapped_column(Text, nullable=True)
    edicion: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fecha_consulta: Mapped[dt.date] = mapped_column(Date, nullable=False)

    observaciones: Mapped[list["Observacion"]] = relationship(back_populates="fuente", passive_deletes=True)


class Observacion(Base):
    __tablename__ = "observaciones"
    __table_args__ = (
        UniqueConstraint(
            "localidad_id", "indicador_id", "periodo", name="uq_observaciones_localidad_indicador_periodo"
        ),
        CheckConstraint("periodo BETWEEN 1900 AND 2100", name="periodo_rango"),
        CheckConstraint(
            "estado IN ('DISPONIBLE', 'SIN_DATO', 'RESERVADO', 'NO_APLICA')", name="estado_valido"
        ),
        CheckConstraint(
            "(estado = 'DISPONIBLE' AND valor IS NOT NULL AND valor >= 0)"
            " OR (estado <> 'DISPONIBLE' AND valor IS NULL)",
            name="valor_segun_estado",
        ),
        CheckConstraint(
            "estado = 'DISPONIBLE' OR (nota IS NOT NULL AND length(trim(nota)) > 0)",
            name="nota_si_no_disponible",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    localidad_id: Mapped[int] = mapped_column(
        ForeignKey("localidades.id", ondelete="RESTRICT"), nullable=False
    )
    indicador_id: Mapped[int] = mapped_column(
        ForeignKey("indicadores.id", ondelete="RESTRICT"), nullable=False
    )
    fuente_id: Mapped[int] = mapped_column(
        ForeignKey("fuentes.id", ondelete="RESTRICT"), nullable=False
    )
    periodo: Mapped[int] = mapped_column(Integer, nullable=False)
    valor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    estado: Mapped[str] = mapped_column(String(20), nullable=False)
    nota: Mapped[str | None] = mapped_column(Text, nullable=True)

    localidad: Mapped[Localidad] = relationship(back_populates="observaciones")
    indicador: Mapped[Indicador] = relationship(back_populates="observaciones")
    fuente: Mapped[Fuente] = relationship(back_populates="observaciones")


Index("ix_observaciones_indicador_id", Observacion.indicador_id)
Index("ix_observaciones_fuente_id", Observacion.fuente_id)
