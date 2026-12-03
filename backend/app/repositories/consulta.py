"""Lecturas de solo consulta. Sin cálculos derivados: los valores se devuelven tal cual."""

from __future__ import annotations

import unicodedata

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Fuente, Indicador, Localidad, Observacion
from app.schemas.consulta import IndicadorRead, ObservacionDetalle
from app.schemas.fuente import FuenteRead
from app.schemas.localidad import LocalidadRead


def _plano(texto: str) -> str:
    sin_acentos = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in sin_acentos if not unicodedata.combining(c)).casefold()


def localidad_a_schema(l: Localidad) -> LocalidadRead:
    return LocalidadRead(
        id=l.id,
        clave_oficial=l.clave_oficial,
        nombre=l.nombre,
        municipio=l.municipio,
        latitud=float(l.latitud) if l.latitud is not None else None,
        longitud=float(l.longitud) if l.longitud is not None else None,
    )


def fuente_a_schema(f: Fuente) -> FuenteRead:
    return FuenteRead(
        codigo=f.codigo,
        institucion=f.institucion,
        titulo=f.titulo,
        enlace=f.enlace,
        edicion=f.edicion,
        fecha_consulta=f.fecha_consulta.isoformat(),
    )


def listar_localidades(session: Session, q: str | None) -> list[LocalidadRead]:
    filas = session.scalars(select(Localidad).order_by(Localidad.nombre, Localidad.clave_oficial)).all()
    if q:
        needle = _plano(q.strip())
        filas = [l for l in filas if needle in _plano(l.nombre) or needle in l.clave_oficial]
    return [localidad_a_schema(l) for l in sorted(filas, key=lambda l: (_plano(l.nombre), l.clave_oficial))]


def listar_fuentes(session: Session) -> list[FuenteRead]:
    return [fuente_a_schema(f) for f in session.scalars(select(Fuente).order_by(Fuente.codigo))]


def localidad_por_cvegeo(session: Session, cvegeo: str) -> Localidad | None:
    return session.scalar(select(Localidad).where(Localidad.clave_oficial == cvegeo))


def periodo_existe(session: Session, periodo: int) -> bool:
    return session.scalar(select(func.count()).select_from(Observacion).where(Observacion.periodo == periodo)) > 0


def listar_indicadores(session: Session) -> list[Indicador]:
    return list(session.scalars(select(Indicador).order_by(Indicador.clave)))


def observaciones_de(session: Session, localidad_id: int, periodo: int) -> list[tuple[Observacion, Indicador, Fuente]]:
    stmt = (
        select(Observacion, Indicador, Fuente)
        .join(Indicador, Observacion.indicador_id == Indicador.id)
        .join(Fuente, Observacion.fuente_id == Fuente.id)
        .where(Observacion.localidad_id == localidad_id, Observacion.periodo == periodo)
        .order_by(Indicador.clave)
    )
    return [tuple(r) for r in session.execute(stmt)]


def observacion_a_schema(o: Observacion, i: Indicador, f: Fuente) -> ObservacionDetalle:
    return ObservacionDetalle(
        indicador=i.clave, unidad=i.unidad, universo=i.universo, periodo=o.periodo,
        valor=o.valor, estado=o.estado, fuente=f.codigo, nota=o.nota,
    )


def indicador_a_schema(i: Indicador) -> IndicadorRead:
    return IndicadorRead(clave=i.clave, descripcion=i.descripcion, unidad=i.unidad, universo=i.universo)
