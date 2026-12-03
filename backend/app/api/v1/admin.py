"""Operaciones administrativas (rol `administrador`, validado en el servidor por UID en la base)."""

from __future__ import annotations

from decimal import Decimal
from typing import Annotated, Iterator

from fastapi import APIRouter, Depends, Path, Request, Response
from pydantic import AfterValidator
from sqlalchemy import func, select
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from starlette.formparsers import MultiPartParser

from app.api.v1.consulta_deps import RESPUESTAS_AUTH
from app.core.auth import CurrentUser, require_role
from app.core.database import get_session_factory
from app.core.errors import APIError
from app.models import Fuente, Indicador, Localidad, Observacion
from app.repositories import consulta as repo
from app.schemas import admin as s
from app.schemas.common import ErrorResponse
from app.schemas.consulta import IndicadorRead
from app.schemas.fuente import FuenteRead
from app.schemas.localidad import LocalidadRead
from app.services import importacion

admin = require_role("administrador")
MAX_BYTES = 2 * 1024 * 1024

router = APIRouter(prefix="/admin", tags=["administracion"])

R_404 = {404: {"model": ErrorResponse, "description": "El recurso no existe (NOT_FOUND)."}}
R_409 = {409: {"model": ErrorResponse, "description": "Duplicado o recurso referenciado (CONFLICT)."}}
R_400 = {
    400: {"model": ErrorResponse, "description": "JSON malformado (BAD_REQUEST)."},
    413: {"model": ErrorResponse, "description": "Cuerpo mayor al límite configurado, contado en streaming (PAYLOAD_TOO_LARGE)."},
}
RESP = {**RESPUESTAS_AUTH}

CvegeoP = Annotated[str, Path(pattern=r"^[0-9]{9}$")]
ClaveP = Annotated[str, Path(min_length=1, max_length=50), AfterValidator(s.sin_nul)]
PeriodoP = Annotated[int, Path(ge=1900, le=2100)]


def get_admin_session(
    _user: CurrentUser = Depends(admin),
    factory: "sessionmaker[Session] | None" = Depends(get_session_factory),
) -> Iterator[Session]:
    """Sesión de escritura; se abre solo tras autenticar y autorizar como administrador."""
    if factory is None:
        raise APIError(503, "DEPENDENCY_UNAVAILABLE", "La base de datos no está configurada.")
    with factory() as session:
        yield session


def _commit(session: Session, conflicto: str = "Conflicto con datos existentes.") -> None:
    """Confirma; unique/FK de la base (también bajo concurrencia) → 409, el resto de datos → 422."""
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        texto = str(exc.orig).lower()
        if "unique" in texto or "foreign key" in texto or "duplicate" in texto:
            raise APIError(409, "CONFLICT", conflicto) from None
        raise APIError(422, "VALIDATION_ERROR", "Los datos violan una restricción de la base.") from None
    except DataError:
        session.rollback()
        raise APIError(422, "VALIDATION_ERROR", "Un valor no es representable en la base.") from None


def _bloquear(stmt):
    return stmt.with_for_update()


def _loc(session: Session, cvegeo: str, bloquear: bool = False) -> Localidad:
    stmt = select(Localidad).where(Localidad.clave_oficial == cvegeo)
    loc = session.scalar(_bloquear(stmt) if bloquear else stmt)
    if loc is None:
        raise APIError(404, "NOT_FOUND", "La localidad no existe.")
    return loc


def _ind(session: Session, clave: str, bloquear: bool = False) -> Indicador:
    stmt = select(Indicador).where(Indicador.clave == clave)
    ind = session.scalar(_bloquear(stmt) if bloquear else stmt)
    if ind is None:
        raise APIError(404, "NOT_FOUND", "El indicador no existe.")
    return ind


def _fue(session: Session, codigo: str, bloquear: bool = False) -> Fuente:
    stmt = select(Fuente).where(Fuente.codigo == codigo)
    fue = session.scalar(_bloquear(stmt) if bloquear else stmt)
    if fue is None:
        raise APIError(404, "NOT_FOUND", "La fuente no existe.")
    return fue


def _n_obs(session: Session, columna, valor) -> int:
    return session.scalar(select(func.count()).select_from(Observacion).where(columna == valor))


def _dec(v: float | None) -> Decimal | None:
    return None if v is None else Decimal(str(v))


# ── Localidades ────────────────────────────────────────────────────────────
@router.post("/localidades", status_code=201, response_model=LocalidadRead, responses={**RESP, **R_400, **R_409})
def create_localidad(body: s.LocalidadEntrada, session: Session = Depends(get_admin_session)):
    if repo.localidad_por_cvegeo(session, body.clave_oficial):
        raise APIError(409, "CONFLICT", "Ya existe una localidad con esa clave oficial.")
    loc = Localidad(
        clave_oficial=body.clave_oficial, nombre=body.nombre, municipio=body.municipio,
        latitud=_dec(body.latitud), longitud=_dec(body.longitud),
    )
    session.add(loc)
    _commit(session, "Ya existe una localidad con esa clave oficial.")
    return repo.localidad_a_schema(loc)


@router.patch("/localidades/{cvegeo}", response_model=LocalidadRead, responses={**RESP, **R_400, **R_404})
def update_localidad(cvegeo: CvegeoP, body: s.LocalidadCambio, session: Session = Depends(get_admin_session)):
    loc = _loc(session, cvegeo, bloquear=True)
    for campo in body.model_fields_set:
        valor = getattr(body, campo)
        setattr(loc, campo, _dec(valor) if campo in ("latitud", "longitud") else valor)
    _commit(session)
    return repo.localidad_a_schema(loc)


@router.delete("/localidades/{cvegeo}", status_code=204, responses={**RESP, **R_404, **R_409})
def delete_localidad(cvegeo: CvegeoP, session: Session = Depends(get_admin_session)):
    loc = _loc(session, cvegeo, bloquear=True)
    if _n_obs(session, Observacion.localidad_id, loc.id):
        raise APIError(409, "CONFLICT", "La localidad tiene observaciones y no puede eliminarse.")
    session.delete(loc)
    _commit(session, "La localidad está referenciada y no puede eliminarse.")
    return Response(status_code=204)


# ── Indicadores ────────────────────────────────────────────────────────────
@router.post("/indicadores", status_code=201, response_model=IndicadorRead, responses={**RESP, **R_400, **R_409})
def create_indicador(body: s.IndicadorEntrada, session: Session = Depends(get_admin_session)):
    if session.scalar(select(Indicador).where(Indicador.clave == body.clave)):
        raise APIError(409, "CONFLICT", "Ya existe un indicador con esa clave.")
    ind = Indicador(**body.model_dump())
    session.add(ind)
    _commit(session, "Ya existe un indicador con esa clave.")
    return repo.indicador_a_schema(ind)


@router.patch("/indicadores/{clave}", response_model=IndicadorRead, responses={**RESP, **R_400, **R_404})
def update_indicador(clave: ClaveP, body: s.IndicadorCambio, session: Session = Depends(get_admin_session)):
    ind = _ind(session, clave, bloquear=True)
    for campo in body.model_fields_set:
        setattr(ind, campo, getattr(body, campo))
    _commit(session)
    return repo.indicador_a_schema(ind)


@router.delete("/indicadores/{clave}", status_code=204, responses={**RESP, **R_404, **R_409})
def delete_indicador(clave: ClaveP, session: Session = Depends(get_admin_session)):
    ind = _ind(session, clave, bloquear=True)
    if _n_obs(session, Observacion.indicador_id, ind.id):
        raise APIError(409, "CONFLICT", "El indicador tiene observaciones y no puede eliminarse.")
    session.delete(ind)
    _commit(session, "El indicador está referenciado y no puede eliminarse.")
    return Response(status_code=204)


# ── Fuentes ────────────────────────────────────────────────────────────────
@router.post("/fuentes", status_code=201, response_model=FuenteRead, responses={**RESP, **R_400, **R_409})
def create_fuente(body: s.FuenteEntrada, session: Session = Depends(get_admin_session)):
    if session.scalar(select(Fuente).where(Fuente.codigo == body.codigo)):
        raise APIError(409, "CONFLICT", "Ya existe una fuente con ese código.")
    fue = Fuente(**body.model_dump())
    session.add(fue)
    _commit(session, "Ya existe una fuente con ese código.")
    return repo.fuente_a_schema(fue)


@router.patch("/fuentes/{codigo}", response_model=FuenteRead, responses={**RESP, **R_400, **R_404})
def update_fuente(codigo: ClaveP, body: s.FuenteCambio, session: Session = Depends(get_admin_session)):
    fue = _fue(session, codigo, bloquear=True)
    for campo in body.model_fields_set:
        setattr(fue, campo, getattr(body, campo))
    _commit(session)
    return repo.fuente_a_schema(fue)


@router.delete("/fuentes/{codigo}", status_code=204, responses={**RESP, **R_404, **R_409})
def delete_fuente(codigo: ClaveP, session: Session = Depends(get_admin_session)):
    fue = _fue(session, codigo, bloquear=True)
    if _n_obs(session, Observacion.fuente_id, fue.id):
        raise APIError(409, "CONFLICT", "La fuente tiene observaciones y no puede eliminarse.")
    session.delete(fue)
    _commit(session, "La fuente está referenciada y no puede eliminarse.")
    return Response(status_code=204)


# ── Observaciones ──────────────────────────────────────────────────────────
def _obs_admin(cvegeo: str, o: Observacion, i: Indicador, f: Fuente) -> s.ObservacionAdmin:
    return s.ObservacionAdmin(**repo.observacion_a_schema(o, i, f).model_dump(), localidad=cvegeo)


def _obs_actual(session: Session, cvegeo: str, indicador: str, periodo: int):
    stmt = (
        select(Observacion, Indicador, Fuente)
        .join(Localidad, Observacion.localidad_id == Localidad.id)
        .join(Indicador, Observacion.indicador_id == Indicador.id)
        .join(Fuente, Observacion.fuente_id == Fuente.id)
        .where(Localidad.clave_oficial == cvegeo, Indicador.clave == indicador, Observacion.periodo == periodo)
        .with_for_update(of=Observacion)
    )
    fila = session.execute(stmt).first()
    if fila is None:
        raise APIError(404, "NOT_FOUND", "La observación no existe.")
    return tuple(fila)


def _invalido(campo: str, mensaje: str) -> APIError:
    return APIError(422, "VALIDATION_ERROR", "La solicitud no cumple con el esquema establecido.",
                    details=[{"loc": ["body", campo], "msg": mensaje, "type": "value_error"}])


@router.post("/observaciones", status_code=201, response_model=s.ObservacionAdmin, responses={**RESP, **R_400, **R_409})
def create_observacion(body: s.ObservacionEntrada, session: Session = Depends(get_admin_session)):
    loc = repo.localidad_por_cvegeo(session, body.localidad)
    if loc is None:
        raise _invalido("localidad", "La localidad no existe en el catálogo.")
    ind = session.scalar(select(Indicador).where(Indicador.clave == body.indicador))
    if ind is None:
        raise _invalido("indicador", "El indicador no existe en el catálogo.")
    if body.unidad is not None and body.unidad != ind.unidad:
        raise _invalido("unidad", "La unidad no coincide con la del indicador.")
    fue = session.scalar(select(Fuente).where(Fuente.codigo == body.fuente))
    if fue is None:
        raise _invalido("fuente", "La fuente no existe.")
    existe = session.scalar(
        select(func.count()).select_from(Observacion).where(
            Observacion.localidad_id == loc.id, Observacion.indicador_id == ind.id, Observacion.periodo == body.periodo
        )
    )
    msg = "Ya existe una observación para esa localidad, indicador y periodo."
    if existe:
        raise APIError(409, "CONFLICT", msg)
    obs = Observacion(
        localidad_id=loc.id, indicador_id=ind.id, fuente_id=fue.id, periodo=body.periodo,
        valor=body.valor, estado=body.estado.value, nota=body.nota,
    )
    session.add(obs)
    _commit(session, msg)
    return _obs_admin(loc.clave_oficial, obs, ind, fue)


@router.patch(
    "/observaciones/{cvegeo}/{indicador}/{periodo}",
    response_model=s.ObservacionAdmin,
    responses={**RESP, **R_400, **R_404},
)
def update_observacion(
    cvegeo: CvegeoP, indicador: ClaveP, periodo: PeriodoP, body: s.ObservacionCambio,
    session: Session = Depends(get_admin_session),
):
    obs, ind, fue = _obs_actual(session, cvegeo, indicador, periodo)
    e = body.model_fields_set
    if "fuente" in e:
        fue = session.scalar(select(Fuente).where(Fuente.codigo == body.fuente))
        if fue is None:
            raise _invalido("fuente", "La fuente no existe.")
    estado = body.estado.value if "estado" in e else obs.estado
    valor = body.valor if "valor" in e else obs.valor
    nota = (body.nota if "nota" in e else obs.nota)
    nota = nota if nota and nota.strip() else None
    try:
        s.regla_estado_valor(estado, valor, nota)
    except ValueError as exc:
        raise _invalido("estado" if "estado" in e else "valor", str(exc)) from None
    obs.estado, obs.valor, obs.nota, obs.fuente_id = estado, valor, nota, fue.id
    _commit(session)
    return _obs_admin(cvegeo, obs, ind, fue)


@router.delete("/observaciones/{cvegeo}/{indicador}/{periodo}", status_code=204, responses={**RESP, **R_404})
def delete_observacion(cvegeo: CvegeoP, indicador: ClaveP, periodo: PeriodoP, session: Session = Depends(get_admin_session)):
    obs, _, _ = _obs_actual(session, cvegeo, indicador, periodo)
    session.delete(obs)
    _commit(session)
    return Response(status_code=204)


# ── Importación CSV ────────────────────────────────────────────────────────
async def _cuerpo_limitado(request: Request):
    total = 0
    async for trozo in request.stream():
        total += len(trozo)
        if total > MAX_BYTES:
            raise APIError(413, "FILE_TOO_LARGE", "El archivo excede el tamaño permitido.")
        yield trozo


@router.post(
    "/importaciones/observaciones",
    status_code=201,
    response_model=s.ImportacionResultado,
    responses={
        **RESP,
        **R_409,
        413: {"model": ErrorResponse, "description": "Archivo mayor al límite (FILE_TOO_LARGE)."},
        415: {"model": ErrorResponse, "description": "No es multipart/form-data con un CSV (UNSUPPORTED_MEDIA_TYPE)."},
        422: {"model": ErrorResponse, "description": "Estructura o filas inválidas; no se escribió nada."},
    },
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object", "required": ["archivo"],
                        "properties": {"archivo": {"type": "string", "format": "binary"}},
                    },
                    "encoding": {"archivo": {"contentType": "text/csv"}},
                }
            },
        }
    },
)
async def import_observaciones(request: Request, session: Session = Depends(get_admin_session)):
    tipo = request.headers.get("content-type", "")
    if not tipo.lower().startswith("multipart/form-data"):
        raise APIError(415, "UNSUPPORTED_MEDIA_TYPE", "Se requiere multipart/form-data con un archivo CSV.")
    declarado = request.headers.get("content-length")
    if declarado and declarado.isdigit() and int(declarado) > MAX_BYTES:
        raise APIError(413, "FILE_TOO_LARGE", "El archivo excede el tamaño permitido.")
    try:
        form = await MultiPartParser(request.headers, _cuerpo_limitado(request)).parse()
    except APIError:
        raise
    except Exception:
        raise APIError(415, "UNSUPPORTED_MEDIA_TYPE", "Se requiere multipart/form-data con un archivo CSV.") from None
    try:
        archivo = form.get("archivo")
        if archivo is None or not hasattr(archivo, "read"):
            raise APIError(415, "UNSUPPORTED_MEDIA_TYPE", "Falta la parte `archivo` con el CSV.")
        ctype = (archivo.content_type or "").split(";")[0].strip().lower()
        if ctype not in ("text/csv", "application/csv", "application/vnd.ms-excel"):
            raise APIError(415, "UNSUPPORTED_MEDIA_TYPE", "La parte `archivo` debe ser text/csv.")
        contenido = await archivo.read()
        try:
            insertadas = importacion.importar(session, contenido)
        except importacion.ImportacionInvalida as exc:
            session.rollback()
            msg = "El archivo contiene errores; no se guardó ninguna fila."
            if exc.total > len(exc.errores):
                msg += f" Se muestran {len(exc.errores)} de {exc.total} errores."
            raise APIError(422, "VALIDATION_ERROR", msg, details=[e.a_dict() for e in exc.errores]) from None
        _commit(session, "Una observación del lote ya existe (colisión concurrente); no se guardó ninguna fila.")
    finally:
        await form.close()  # cierra los archivos temporales en éxito y en error
    return {"insertadas": insertadas}
