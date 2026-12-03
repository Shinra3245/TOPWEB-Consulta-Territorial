"""Carga reproducible e idempotente del dataset T02 (ITER 2020, 20 localidades de Celaya).

Uso (desde `backend/`, con `DATABASE_URL` de un PostgreSQL LOCAL ya migrado):

    python -m app.services.carga_dataset                 # carga
    python -m app.services.carga_dataset --solo-validar  # valida los CSV sin base de datos

Garantías:
- Valida TODO el dataset antes de escribir y escribe en una única transacción.
- Idempotente: repetirla no duplica ni cambia nada. Si una fila existente difiere de la
  fuente, aborta (no pisa ediciones) salvo `--sobrescribir`.
- No toca bases externas: rechaza hosts que no sean locales salvo `--permitir-host-remoto`.
- No imprime la URL ni credenciales. Los CSV no traen `nota`, por lo que solo admite
  estado DISPONIBLE (el resto exige fundamento documentado y se rechaza explícitamente).
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
import sys
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

from sqlalchemy import select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.models import Fuente, Indicador, Localidad, Observacion

RAIZ = Path(__file__).resolve().parents[3]
CATALOGO_POR_DEFECTO = RAIZ / "docs/semana-1/catalogo-20-localidades.csv"
COORDENADAS_POR_DEFECTO = RAIZ / "docs/semana-1/coordenadas-20-localidades.csv"

COLUMNAS_CATALOGO = ["clave_localidad", "nombre_localidad", "indicador", "periodo", "unidad", "valor", "estado", "fuente"]
COLUMNAS_COORDENADAS = ["clave_localidad", "nombre_localidad", "latitud", "longitud", "fuente"]
MUNICIPIO = ("11007", "Celaya")  # prefijo CVEGEO y nombre del alcance del dataset T02
# Caja holgada del estado de Guanajuato: detecta signos o ejes invertidos, no valida el punto.
LAT_RANGO = (Decimal("19.8"), Decimal("21.9"))
LON_RANGO = (Decimal("-102.2"), Decimal("-99.5"))

# Fecha de la consulta de la fuente efectivamente usada: la descarga y el contraste del ZIP ITER Guanajuato,
# registrados en docs/semana-1/04-fuentes-calidad.md §7 (SHA-256 d8e060db…2179c). Ese mismo SHA-256 se
# reverificó el 2026-12-02 (ver docs/semana-1/04-fuentes-calidad.md §8); no se atribuye otra fecha.
FECHA_CONSULTA = dt.date(2026, 11, 23)
# Metadatos del ZIP: «modified: 2022-05-19»; diccionario «Cuarta edición».
EDICION = "Datos oportunos; diccionario cuarta edición; metadatos modificados el 2022-05-19"
INSTITUCION = "Instituto Nacional de Estadística y Geografía, INEGI"
ENLACE = "https://www.inegi.org.mx/contenidos/programas/ccpv/2020/datosabiertos/iter/iter_11_cpv2020_csv.zip"

FUENTES = {
    "INEGI_CENSO_2020": dict(
        institucion=INSTITUCION,
        titulo="Principales resultados por localidad (ITER) del Censo de Población y Vivienda 2020. Datos oportunos. Guanajuato",
        enlace=ENLACE, edicion=EDICION, fecha_consulta=FECHA_CONSULTA,
    ),
    "INEGI_ITER_2020_GUANAJUATO": dict(
        institucion=INSTITUCION,
        titulo="ITER 2020 Guanajuato: LATITUD y LONGITUD de localidad (grados, minutos y segundos del ITER convertidos a grados decimales)",
        enlace=ENLACE, edicion=EDICION, fecha_consulta=FECHA_CONSULTA,
    ),
}
# Descripción y universo: TEXTO LITERAL del diccionario de datos oficial del ZIP
# (iter_11_cpv2020/diccionario_datos/diccionario_datos_iter_11CSV20.csv, columnas «Indicador» y «Descripción»,
# filas Núm. 1, 227 y 242). `scripts/datos/verificar_diccionario_iter.py` lo compara contra el ZIP.
# La unidad (persona/vivienda) no figura en el diccionario: se deduce del conteo y la fijó el equipo.
INDICADORES = {
    "POBTOT": dict(
        descripcion='Población total',
        unidad="persona",
        universo='Total de personas que residen habitualmente en el país, la entidad federativa, el municipio o la demarcación territorial y la localidad. Incluye la estimación del número de personas en viviendas particulares sin información de ocupantes. Incluye a la población que no especificó su edad.',
    ),
    "VIVPAR_HAB": dict(
        descripcion='Viviendas particulares habitadas',
        unidad="vivienda",
        universo='Viviendas particulares habitadas de cualquier clase: casa única en el terreno; casa que comparte terreno con otra(s); casa dúplex; departamento en edificio; vivienda en vecindad o cuartería; vivienda en cuarto de azotea de un edificio; local no construido para habitación, vivienda móvil; refugio y no especificado de vivienda particular. Excluye a las viviendas particulares sin información de ocupantes.',
    ),
    "VPH_C_ELEC": dict(
        descripcion='Viviendas particulares habitadas que disponen de energía eléctrica',
        unidad="vivienda",
        universo='Viviendas particulares habitadas que tienen energía eléctrica. Comprende las viviendas particulares para las que se captaron las características de la vivienda, clasificadas como: casa única en el terreno; casa que comparte terreno con otra(s); casa dúplex; departamento en edificio; vivienda en vecindad o cuartería; vivienda en cuarto de azotea de un edificio y no especificado de vivienda particular. Incluye a las viviendas particulares sin información de ocupantes.',
    ),
}
_ENTERO = re.compile(r"^(0|[1-9][0-9]*)$")
_CVEGEO = re.compile(r"^[0-9]{9}$")


class DatasetInvalido(Exception):
    def __init__(self, errores: list[str]) -> None:
        self.errores = errores
        super().__init__(f"{len(errores)} error(es) de validación")


class CargaConflicto(Exception):
    pass


@dataclass
class FilaObs:
    clave: str
    indicador: str
    periodo: int
    valor: int
    fuente: str


@dataclass
class Dataset:
    localidades: dict[str, dict] = field(default_factory=dict)  # clave -> {nombre, latitud, longitud}
    observaciones: list[FilaObs] = field(default_factory=list)


@dataclass
class Resultado:
    insertados: dict[str, int] = field(default_factory=dict)
    sin_cambio: dict[str, int] = field(default_factory=dict)
    actualizados: dict[str, int] = field(default_factory=dict)

    def contar(self, tabla: str, accion: str) -> None:
        d = {"nuevo": self.insertados, "igual": self.sin_cambio, "actualizado": self.actualizados}[accion]
        d[tabla] = d.get(tabla, 0) + 1


def _leer(path: Path, columnas: list[str], errores: list[str]) -> list[tuple[int, dict]]:
    try:
        with path.open(encoding="utf-8-sig", newline="") as fh:
            lector = csv.DictReader(fh)
            if lector.fieldnames != columnas:
                errores.append(f"{path.name}: encabezado inválido; se esperaba {columnas}")
                return []
            return [(n, fila) for n, fila in enumerate(lector, start=2)]
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        errores.append(f"{path.name}: no se pudo leer ({type(exc).__name__})")
        return []


def leer_dataset(catalogo: Path = CATALOGO_POR_DEFECTO, coordenadas: Path = COORDENADAS_POR_DEFECTO) -> Dataset:
    """Valida ambos CSV por completo. Lanza DatasetInvalido con todos los errores encontrados."""
    errores: list[str] = []
    ds = Dataset()
    vistos: set[tuple[str, str, int]] = set()
    for n, f in _leer(catalogo, COLUMNAS_CATALOGO, errores):
        if None in f or any(v is None for v in f.values()):
            errores.append(f"catálogo fila {n}: número de columnas inválido")
            continue
        where = f"catálogo fila {n}"
        clave, nombre, ind = f["clave_localidad"], f["nombre_localidad"].strip(), f["indicador"]
        if not _CVEGEO.match(clave):
            errores.append(f"{where}: clave_localidad debe ser texto de nueve dígitos")
            continue
        if not clave.startswith(MUNICIPIO[0]):
            errores.append(f"{where}: la clave {clave} no pertenece al municipio {MUNICIPIO[0]}")
        if not nombre:
            errores.append(f"{where}: nombre_localidad vacío")
        if ds.localidades.setdefault(clave, {"nombre": nombre, "latitud": None, "longitud": None})["nombre"] != nombre:
            errores.append(f"{where}: nombre distinto para la clave {clave}")
        if ind not in INDICADORES:
            errores.append(f"{where}: indicador desconocido {ind!r}")
            continue
        if f["unidad"] != INDICADORES[ind]["unidad"]:
            errores.append(f"{where}: unidad {f['unidad']!r} no coincide con la del indicador")
        if not f["periodo"].isdigit() or not 1900 <= int(f["periodo"]) <= 2100:
            errores.append(f"{where}: periodo inválido")
            continue
        if f["fuente"] not in FUENTES or f["fuente"] != "INEGI_CENSO_2020":
            errores.append(f"{where}: fuente {f['fuente']!r} no es la fuente de observaciones documentada")
        if f["estado"] != "DISPONIBLE":
            errores.append(f"{where}: estado {f['estado']!r} no admitido: el CSV no incluye el fundamento (nota) que exigen los estados no disponibles")
            continue
        if not _ENTERO.match(f["valor"]):
            errores.append(f"{where}: valor debe ser un entero no negativo sin signo ni decimales")
            continue
        llave = (clave, ind, int(f["periodo"]))
        if llave in vistos:
            errores.append(f"{where}: duplicado de {llave}")
            continue
        vistos.add(llave)
        ds.observaciones.append(FilaObs(clave, ind, int(f["periodo"]), int(f["valor"]), f["fuente"]))

    coords_vistas: set[str] = set()
    for n, f in _leer(coordenadas, COLUMNAS_COORDENADAS, errores):
        where = f"coordenadas fila {n}"
        clave = f["clave_localidad"]
        if clave not in ds.localidades:
            errores.append(f"{where}: la clave {clave!r} no está en el catálogo")
            continue
        if clave in coords_vistas:
            errores.append(f"{where}: coordenadas duplicadas para {clave}")
            continue
        coords_vistas.add(clave)
        if f["nombre_localidad"].strip() != ds.localidades[clave]["nombre"]:
            errores.append(f"{where}: nombre distinto del catálogo")
        if f["fuente"] != "INEGI_ITER_2020_GUANAJUATO":
            errores.append(f"{where}: fuente de coordenadas inesperada")
        try:
            lat, lon = Decimal(f["latitud"]), Decimal(f["longitud"])
        except InvalidOperation:
            errores.append(f"{where}: latitud/longitud no numéricas")
            continue
        if not (lat.is_finite() and lon.is_finite()) or not (LAT_RANGO[0] <= lat <= LAT_RANGO[1]) or not (LON_RANGO[0] <= lon <= LON_RANGO[1]):
            errores.append(f"{where}: coordenadas fuera del rango esperado para Guanajuato")
            continue
        ds.localidades[clave]["latitud"], ds.localidades[clave]["longitud"] = lat, lon
    if not ds.observaciones and not errores:
        errores.append("el catálogo no contiene observaciones")
    if errores:
        raise DatasetInvalido(errores)
    return ds


def _sincronizar(session, tabla, existente, valores, comparar, crear, res, sobrescribir, etiqueta):
    if existente is None:
        obj = crear()
        session.add(obj)
        res.contar(tabla, "nuevo")
        return obj
    difiere = [c for c in comparar if getattr(existente, c) != valores[c]]
    if not difiere:
        res.contar(tabla, "igual")
    elif sobrescribir:
        for c in difiere:
            setattr(existente, c, valores[c])
        res.contar(tabla, "actualizado")
    else:
        raise CargaConflicto(f"{etiqueta} ya existe con datos distintos ({', '.join(difiere)}); use --sobrescribir para reemplazarlos")
    return existente


def cargar(session: Session, ds: Dataset, sobrescribir: bool = False) -> Resultado:
    """Escribe el dataset ya validado. El llamador controla la transacción (commit/rollback)."""
    res = Resultado()
    fuentes: dict[str, Fuente] = {}
    for codigo, v in FUENTES.items():
        ex = session.scalar(select(Fuente).where(Fuente.codigo == codigo))
        fuentes[codigo] = _sincronizar(session, "fuentes", ex, v, tuple(v), lambda: Fuente(codigo=codigo, **v), res, sobrescribir, f"fuente {codigo}")
    inds: dict[str, Indicador] = {}
    for clave, v in INDICADORES.items():
        ex = session.scalar(select(Indicador).where(Indicador.clave == clave))
        inds[clave] = _sincronizar(session, "indicadores", ex, v, tuple(v), lambda: Indicador(clave=clave, **v), res, sobrescribir, f"indicador {clave}")
    locs: dict[str, Localidad] = {}
    for clave, v in sorted(ds.localidades.items()):
        vals = {"nombre": v["nombre"], "municipio": MUNICIPIO[1], "latitud": v["latitud"], "longitud": v["longitud"]}
        ex = session.scalar(select(Localidad).where(Localidad.clave_oficial == clave))
        locs[clave] = _sincronizar(session, "localidades", ex, vals, tuple(vals), lambda: Localidad(clave_oficial=clave, **vals), res, sobrescribir, f"localidad {clave}")
    session.flush()
    for o in ds.observaciones:
        loc, ind, fte = locs[o.clave], inds[o.indicador], fuentes[o.fuente]
        ex = session.scalar(select(Observacion).where(
            Observacion.localidad_id == loc.id, Observacion.indicador_id == ind.id, Observacion.periodo == o.periodo))
        vals = {"valor": o.valor, "estado": "DISPONIBLE", "nota": None, "fuente_id": fte.id}
        _sincronizar(session, "observaciones", ex, vals, tuple(vals),
                     lambda: Observacion(localidad_id=loc.id, indicador_id=ind.id, periodo=o.periodo, **vals),
                     res, sobrescribir, f"observación {o.clave}/{o.indicador}/{o.periodo}")
    return res


def host_es_local(url) -> bool:
    host = url.host
    return host is None or host in {"localhost", "127.0.0.1", "::1"} or host.startswith("/")


def _main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--catalogo", type=Path, default=CATALOGO_POR_DEFECTO)
    ap.add_argument("--coordenadas", type=Path, default=COORDENADAS_POR_DEFECTO)
    ap.add_argument("--solo-validar", action="store_true", help="valida los CSV sin conectarse a la base")
    ap.add_argument("--sobrescribir", action="store_true", help="reemplaza filas existentes que difieran de la fuente")
    ap.add_argument("--permitir-host-remoto", action="store_true", help="permite una base que no esté en localhost (no usar sin autorización)")
    args = ap.parse_args(argv)
    try:
        ds = leer_dataset(args.catalogo, args.coordenadas)
    except DatasetInvalido as exc:
        print("Dataset inválido; no se escribió nada:", file=sys.stderr)
        for e in exc.errores:
            print(f"  - {e}", file=sys.stderr)
        return 2
    print(f"Dataset válido: {len(ds.localidades)} localidades, {len(ds.observaciones)} observaciones.")
    if args.solo_validar:
        return 0

    from app.core.config import get_database_url
    from app.core.database import get_engine
    from app.core.readiness import expected_head

    try:
        url = get_database_url()
    except ValueError:
        print("DATABASE_URL no es una URL PostgreSQL válida.", file=sys.stderr)
        return 2
    if not url:
        print("DATABASE_URL no está configurada.", file=sys.stderr)
        return 2
    if not host_es_local(make_url(url)) and not args.permitir_host_remoto:
        print("La base no es local; se rechaza (use --permitir-host-remoto solo con autorización).", file=sys.stderr)
        return 2
    engine = get_engine()
    try:
        with engine.connect() as conn:
            versiones = {r[0] for r in conn.execute(text("SELECT version_num FROM alembic_version"))}
    except Exception as exc:
        print(f"No se pudo leer el estado de migraciones ({type(exc).__name__}). ¿Ejecutó 'alembic upgrade head'?", file=sys.stderr)
        return 2
    if versiones != {expected_head()}:
        print("El esquema no está migrado a la revisión esperada; ejecute 'alembic upgrade head'.", file=sys.stderr)
        return 2
    try:
        with sessionmaker(engine, expire_on_commit=False)() as session, session.begin():
            res = cargar(session, ds, args.sobrescribir)
    except CargaConflicto as exc:
        print(f"Conflicto; se revirtió todo: {exc}", file=sys.stderr)
        return 3
    print(f"Insertados: {res.insertados}; sin cambio: {res.sin_cambio}; actualizados: {res.actualizados}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
