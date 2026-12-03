"""Cuerpos de las operaciones administrativas (T09). Estrictos: campos desconocidos → 422."""

from __future__ import annotations

import datetime as dt
from typing import Annotated, Optional

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.schemas.consulta import ObservacionDetalle
from app.schemas.observacion import EstadoObservacion

def sin_nul(valor: str) -> str:
    """PostgreSQL no admite NUL en texto: sin este rechazo la consulta falla en la base (y se vería como 503)."""
    if "\x00" in valor:
        raise ValueError("El texto no puede contener el carácter NUL.")
    return valor


Texto = lambda n: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=n), AfterValidator(sin_nul)]  # noqa: E731
Cvegeo = Annotated[str, Field(pattern=r"^[0-9]{9}$")]
BIGINT_MAX = 9223372036854775807
MAX_TEXTO_LARGO = 10_000  # nota, descripción y universo: acotados para que la ficha PDF siga siendo razonable


class _Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _coordenadas(lat, lon):
    if (lat is None) != (lon is None):
        raise ValueError("Las coordenadas deben enviarse como par (ambas con valor o ambas null).")
    if lat is not None and not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Coordenadas fuera de rango (latitud -90..90, longitud -180..180).")


class LocalidadEntrada(_Estricto):
    clave_oficial: Cvegeo
    nombre: Texto(200)
    municipio: Texto(100)
    latitud: Optional[float] = Field(default=None, allow_inf_nan=False)
    longitud: Optional[float] = Field(default=None, allow_inf_nan=False)

    @model_validator(mode="after")
    def _par(self):
        _coordenadas(self.latitud, self.longitud)
        return self


class LocalidadCambio(_Estricto):
    nombre: Optional[Texto(200)] = None
    municipio: Optional[Texto(100)] = None
    latitud: Optional[float] = Field(default=None, allow_inf_nan=False)
    longitud: Optional[float] = Field(default=None, allow_inf_nan=False)

    @model_validator(mode="after")
    def _validar(self):
        enviados = self.model_fields_set
        if not enviados:
            raise ValueError("Se requiere al menos un campo a modificar.")
        for campo in ("nombre", "municipio"):
            if campo in enviados and getattr(self, campo) is None:
                raise ValueError(f"{campo} no puede ser null.")
        if ("latitud" in enviados) != ("longitud" in enviados):
            raise ValueError("Las coordenadas se modifican siempre como par (latitud y longitud juntas).")
        _coordenadas(self.latitud, self.longitud)
        return self


class IndicadorEntrada(_Estricto):
    clave: Texto(50)
    descripcion: Texto(MAX_TEXTO_LARGO)
    unidad: Texto(100)
    universo: Texto(MAX_TEXTO_LARGO)


class IndicadorCambio(_Estricto):
    descripcion: Optional[Texto(MAX_TEXTO_LARGO)] = None
    unidad: Optional[Texto(100)] = None
    universo: Optional[Texto(MAX_TEXTO_LARGO)] = None

    @model_validator(mode="after")
    def _validar(self):
        if not self.model_fields_set:
            raise ValueError("Se requiere al menos un campo a modificar.")
        if any(getattr(self, c) is None for c in self.model_fields_set):
            raise ValueError("Los campos enviados no pueden ser null.")
        return self


def _fecha(v):
    if v is None:
        return v
    if isinstance(v, dt.date):
        f = v
    else:
        try:
            if not (isinstance(v, str) and len(v) == 10):
                raise ValueError
            f = dt.date.fromisoformat(v)
        except ValueError:
            raise ValueError("fecha_consulta debe ser una fecha ISO AAAA-MM-DD.") from None
    if f > dt.date.today():
        raise ValueError("fecha_consulta no puede ser futura: es la fecha real de consulta.")
    return f


class FuenteEntrada(_Estricto):
    codigo: Texto(50)
    institucion: Texto(200)
    titulo: Texto(255)
    enlace: Optional[Texto(2000)] = None
    edicion: Optional[Texto(100)] = None
    fecha_consulta: dt.date

    @model_validator(mode="before")
    @classmethod
    def _f(cls, d):
        if isinstance(d, dict) and "fecha_consulta" in d:
            d = {**d, "fecha_consulta": _fecha(d["fecha_consulta"])}
        return d


class FuenteCambio(_Estricto):
    institucion: Optional[Texto(200)] = None
    titulo: Optional[Texto(255)] = None
    enlace: Optional[Texto(2000)] = None
    edicion: Optional[Texto(100)] = None
    fecha_consulta: Optional[dt.date] = None

    @model_validator(mode="before")
    @classmethod
    def _f(cls, d):
        if isinstance(d, dict) and d.get("fecha_consulta") is not None:
            d = {**d, "fecha_consulta": _fecha(d["fecha_consulta"])}
        return d

    @model_validator(mode="after")
    def _validar(self):
        if not self.model_fields_set:
            raise ValueError("Se requiere al menos un campo a modificar.")
        for c in ("institucion", "titulo", "fecha_consulta"):
            if c in self.model_fields_set and getattr(self, c) is None:
                raise ValueError(f"{c} no puede ser null.")
        return self


def regla_estado_valor(estado: str, valor: Optional[int], nota: Optional[str]) -> None:
    """Misma regla que la base: DISPONIBLE ⇒ valor ≥ 0; otro estado ⇒ valor null y nota."""
    if estado == "DISPONIBLE":
        if valor is None or valor < 0:
            raise ValueError("El estado DISPONIBLE exige un valor entero mayor o igual a 0.")
    else:
        if valor is not None:
            raise ValueError(f"El estado {estado} exige valor null (cero no es faltante, pero tampoco se rellena).")
        if nota is None or not nota.strip():
            raise ValueError(f"El estado {estado} exige una nota con el fundamento de la fuente.")
    if valor is not None and valor > BIGINT_MAX:
        raise ValueError("valor excede el máximo representable.")


class ObservacionEntrada(_Estricto):
    localidad: Cvegeo
    indicador: Texto(50)
    unidad: Optional[Texto(100)] = None
    periodo: int = Field(ge=1900, le=2100, strict=True)
    valor: Optional[int] = Field(default=None, strict=True)
    estado: EstadoObservacion
    fuente: Texto(100)
    nota: Optional[Annotated[str, AfterValidator(sin_nul)]] = Field(default=None, max_length=MAX_TEXTO_LARGO)

    @model_validator(mode="after")
    def _regla(self):
        if self.nota is not None and not self.nota.strip():
            self.nota = None
        regla_estado_valor(self.estado.value, self.valor, self.nota)
        return self


class ObservacionCambio(_Estricto):
    valor: Optional[int] = Field(default=None, strict=True)
    estado: Optional[EstadoObservacion] = None
    fuente: Optional[Texto(100)] = None
    nota: Optional[Annotated[str, AfterValidator(sin_nul)]] = Field(default=None, max_length=MAX_TEXTO_LARGO)

    @model_validator(mode="after")
    def _validar(self):
        e = self.model_fields_set
        if not e:
            raise ValueError("Se requiere al menos un campo a modificar.")
        if "estado" in e and (self.estado is None or "valor" not in e):
            raise ValueError("Al modificar `estado` debe enviarse también `valor` (null si no es DISPONIBLE).")
        if "fuente" in e and self.fuente is None:
            raise ValueError("fuente no puede ser null.")
        return self


class ObservacionAdmin(ObservacionDetalle):
    localidad: Cvegeo


class ImportacionResultado(_Estricto):
    insertadas: int = Field(ge=0)
