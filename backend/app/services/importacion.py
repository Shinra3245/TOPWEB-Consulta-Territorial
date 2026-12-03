"""Importación atómica de observaciones desde CSV.

Se valida el archivo completo antes de escribir; si hay un solo error no se inserta nada.
La inserción ocurre en la transacción de la sesión recibida; el commit lo hace quien llama,
de modo que una colisión concurrente detectada por la base revierte todo el lote.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass

from sqlalchemy import select, tuple_
from sqlalchemy.orm import Session

from app.models import Fuente, Indicador, Localidad, Observacion
from app.schemas.admin import BIGINT_MAX

ENCABEZADO = ["clave_localidad", "nombre_localidad", "indicador", "periodo", "unidad", "valor", "estado", "fuente"]
ESTADOS = {"DISPONIBLE", "SIN_DATO", "RESERVADO", "NO_APLICA"}
MAX_FILAS = 20_000
MAX_ERRORES = 100


@dataclass
class ErrorFila:
    fila: int
    columna: str | None
    codigo: str
    mensaje: str

    def a_dict(self) -> dict:
        return {"fila": self.fila, "columna": self.columna, "codigo": self.codigo, "mensaje": self.mensaje}


class ImportacionInvalida(Exception):
    def __init__(self, errores: list[ErrorFila], total: int | None = None) -> None:
        self.errores = errores
        self.total = total if total is not None else len(errores)


def _leer(contenido: bytes) -> list[tuple[int, list[str]]]:
    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ImportacionInvalida([ErrorFila(1, None, "CODIFICACION_INVALIDA", "El archivo debe estar codificado en UTF-8.")])
    lector = csv.reader(io.StringIO(texto, newline=""), strict=True)
    filas: list[tuple[int, list[str]]] = []
    previa = 0
    try:
        for fila in lector:
            inicio, previa = previa + 1, lector.line_num
            if fila:  # las líneas en blanco no son filas
                filas.append((inicio, fila))
    except csv.Error as exc:
        raise ImportacionInvalida([ErrorFila(previa + 1, None, "CSV_MALFORMADO", f"CSV mal formado: {exc}")])
    return filas


def _buscar_existentes(session: Session, claves: list[tuple[int, int, int]]) -> set[tuple[int, int, int]]:
    """Combinaciones (localidad_id, indicador_id, periodo) ya guardadas."""
    existentes: set[tuple[int, int, int]] = set()
    for i in range(0, len(claves), 500):
        lote = claves[i : i + 500]
        stmt = select(Observacion.localidad_id, Observacion.indicador_id, Observacion.periodo).where(
            tuple_(Observacion.localidad_id, Observacion.indicador_id, Observacion.periodo).in_(lote)
        )
        existentes.update(tuple(r) for r in session.execute(stmt))
    return existentes


def importar(session: Session, contenido: bytes) -> int:
    """Valida todo y agrega las observaciones a la sesión (sin commit). Devuelve cuántas."""
    filas = _leer(contenido)
    if not filas or filas[0][1] != ENCABEZADO:
        raise ImportacionInvalida(
            [ErrorFila(1, None, "ENCABEZADO_INVALIDO", "La primera línea debe ser exactamente: " + ",".join(ENCABEZADO))]
        )
    datos = filas[1:]
    if not datos:
        raise ImportacionInvalida([ErrorFila(1, None, "ARCHIVO_SIN_FILAS", "El archivo no contiene filas de datos.")])
    if len(datos) > MAX_FILAS:
        raise ImportacionInvalida([ErrorFila(1, None, "DEMASIADAS_FILAS", f"El archivo excede {MAX_FILAS} filas.")])

    localidades = {l.clave_oficial: l for l in session.scalars(select(Localidad))}
    indicadores = {i.clave: i for i in session.scalars(select(Indicador))}
    fuentes = {f.codigo: f for f in session.scalars(select(Fuente))}

    errores: list[ErrorFila] = []
    validas: list[tuple[int, Localidad, Indicador, Fuente, int, int | None, str]] = []
    vistas: dict[tuple[str, str, int], int] = {}

    def err(n: int, col: str | None, codigo: str, msg: str) -> None:
        errores.append(ErrorFila(n, col, codigo, msg))

    for n, f in datos:
        if len(f) != len(ENCABEZADO):
            err(n, None, "COLUMNAS_INCORRECTAS", f"Se esperaban {len(ENCABEZADO)} columnas y hay {len(f)}.")
            continue
        clave, nombre, ind, per, unidad, valor, estado, fuente = f
        antes = len(errores)

        loc = None
        if not re.fullmatch(r"[0-9]{9}", clave):
            err(n, "clave_localidad", "CLAVE_INVALIDA", "La clave debe tener exactamente nueve dígitos (conserve los ceros iniciales).")
        elif clave not in localidades:
            err(n, "clave_localidad", "LOCALIDAD_INEXISTENTE", f"La clave {clave} no existe en el catálogo.")
        else:
            loc = localidades[clave]
            if nombre != loc.nombre:
                err(n, "nombre_localidad", "NOMBRE_NO_COINCIDE", "El nombre no coincide con el del catálogo para esa clave.")

        indicador = indicadores.get(ind)
        if indicador is None:
            err(n, "indicador", "INDICADOR_INEXISTENTE", f"El indicador {ind!r} no existe en el catálogo.")
        elif unidad != indicador.unidad:
            err(n, "unidad", "UNIDAD_NO_COINCIDE", "La unidad no coincide con la del indicador.")

        periodo = None
        if re.fullmatch(r"[0-9]{4}", per) and 1900 <= int(per) <= 2100:
            periodo = int(per)
        else:
            err(n, "periodo", "PERIODO_INVALIDO", "El periodo debe ser un año entero entre 1900 y 2100.")

        if estado not in ESTADOS:
            err(n, "estado", "ESTADO_INVALIDO", "El estado debe ser DISPONIBLE, SIN_DATO, RESERVADO o NO_APLICA.")
        val = None
        if estado == "DISPONIBLE":
            # longitud acotada ANTES de convertir: int() de miles de dígitos lanza ValueError (límite de Python)
            if not re.fullmatch(r"[0-9]{1,19}", valor) or int(valor) > BIGINT_MAX:
                err(n, "valor", "VALOR_INVALIDO" if valor else "ESTADO_VALOR_INCONSISTENTE",
                    "DISPONIBLE exige un entero mayor o igual a 0, sin separadores ni decimales." if valor
                    else "Estado DISPONIBLE exige un valor (0 es un valor válido).")
            else:
                val = int(valor)
        elif estado in ESTADOS:
            if valor != "":
                err(n, "valor", "ESTADO_VALOR_INCONSISTENTE", f"Estado {estado} exige valor vacío.")
            err(n, "estado", "NOTA_REQUERIDA",
                f"El estado {estado} exige una nota con el fundamento de la fuente y el CSV no tiene columna nota; "
                "registre la observación por la API administrativa.")

        fu = fuentes.get(fuente)
        if fu is None:
            err(n, "fuente", "FUENTE_INEXISTENTE", f"La fuente {fuente!r} no existe.")

        if len(errores) == antes and loc and indicador and periodo is not None and fu:
            clave_nat = (clave, ind, periodo)
            if clave_nat in vistas:
                err(n, None, "DUPLICADO_EN_ARCHIVO", f"Combinación localidad/indicador/periodo repetida (ya en la línea {vistas[clave_nat]}).")
            else:
                vistas[clave_nat] = n
                validas.append((n, loc, indicador, fu, periodo, val, estado))

    if not errores:
        existentes = _buscar_existentes(session, [(l.id, i.id, p) for _, l, i, _, p, _, _ in validas])
        for n, l, i, _, p, _, _ in validas:
            if (l.id, i.id, p) in existentes:
                err(n, None, "DUPLICADO_EN_BD", "Ya existe una observación para esa localidad, indicador y periodo.")
    if errores:
        errores.sort(key=lambda e: e.fila)
        raise ImportacionInvalida(errores[:MAX_ERRORES], total=len(errores))

    session.add_all(
        Observacion(localidad_id=l.id, indicador_id=i.id, fuente_id=f.id, periodo=p, valor=v, estado=e, nota=None)
        for _, l, i, f, p, v, e in validas
    )
    return len(validas)  # el INSERT ocurre en el commit de quien llama (colisión → 409 y rollback)
