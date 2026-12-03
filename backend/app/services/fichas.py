"""Fichas PDF (individual y comparativa) generadas en el servidor con reportlab.

Solo presentan lo que la API de consulta ya devuelve: valores tal cual, con unidad, universo,
estado, fuente y nota; los indicadores sin observación se listan como «Sin observación
registrada». No hay porcentajes, diferencias, totales ni ganador entre localidades.
Fuente tipográfica estándar (Helvetica, WinAnsi): los caracteres fuera de ese conjunto se
sustituyen por «?» (limitación documentada; no se incrusta ninguna fuente).
"""

from __future__ import annotations

import datetime as dt
import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas.consulta import IndicadorRead, ObservacionDetalle
from app.schemas.fuente import FuenteRead
from app.schemas.localidad import LocalidadRead

SIN_OBS = "Sin observación registrada"
_ESTILOS = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=_ESTILOS["Title"], fontSize=16, leading=19, alignment=0)
H2 = ParagraphStyle("h2", parent=_ESTILOS["Heading2"], fontSize=12, spaceBefore=10)
TXT = ParagraphStyle("txt", parent=_ESTILOS["BodyText"], fontSize=9, leading=11)
CEL = ParagraphStyle("cel", parent=TXT, fontSize=8, leading=9.5)
CEL_B = ParagraphStyle("celb", parent=CEL, fontName="Helvetica-Bold")


def _t(valor) -> str:
    """Texto seguro para Paragraph: escapado y limitado a lo que Helvetica (WinAnsi) puede dibujar."""
    texto = "" if valor is None else str(valor)
    limpio = "".join(c if c == "\n" or c.isprintable() else " " for c in texto)
    limpio = limpio.encode("cp1252", errors="replace").decode("cp1252")
    return escape(limpio).replace("\n", "<br/>")


def _p(valor, estilo=CEL) -> Paragraph:
    return Paragraph(_t(valor), estilo)


def _num(valor: int | None) -> str:
    return "—" if valor is None else f"{valor:,}".replace(",", " ")


def _celda_valor(o: ObservacionDetalle | None) -> str:
    """Cero se muestra como 0; no disponible, como guion con su estado; fila ausente, explícita."""
    if o is None:
        return SIN_OBS
    return f"{_num(o.valor)} ({o.estado.value})"


class _Numerado(canvas.Canvas):
    """Pie «Página x de y» (segunda pasada para conocer el total)."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._paginas: list[dict] = []

    def showPage(self):
        self._paginas.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._paginas)
        for estado in self._paginas:
            self.__dict__.update(estado)
            self.setFont("Helvetica", 8)
            self.drawRightString(A4[0] - 15 * mm, 10 * mm, f"Página {self._pageNumber} de {total}")
            super().showPage()
        super().save()


def _tabla(filas, anchos, repetir=1) -> Table:
    t = Table(filas, colWidths=anchos, repeatRows=repetir)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, repetir - 1), colors.HexColor("#e5e7eb")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9ca3af")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def _coords(l: LocalidadRead) -> str:
    if l.latitud is None or l.longitud is None:
        return "Coordenadas: sin dato"
    return f"Coordenadas (WGS84): {l.latitud}, {l.longitud}"


def _fuentes(fuentes: list[FuenteRead]):
    if not fuentes:
        return [Paragraph("Fuentes", H2), _p("No hay fuentes: no existen observaciones para citar.", TXT)]
    filas = [[_p(h, CEL_B) for h in ("Código", "Institución", "Título", "Edición", "Enlace", "Fecha de consulta")]]
    for f in fuentes:
        filas.append([_p(f.codigo), _p(f.institucion), _p(f.titulo), _p(f.edicion or "sin dato"),
                      _p(f.enlace or "sin dato"), _p(f.fecha_consulta or "sin dato")])
    return [Paragraph("Fuentes", H2), _tabla(filas, [24 * mm, 32 * mm, 45 * mm, 18 * mm, 38 * mm, 23 * mm])]


def _documento(titulo: str, historia: list, emision: dt.date) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=18 * mm,
        title=titulo, author="Consulta Territorial", subject="Ficha de consulta territorial",
    )
    doc.build(historia, canvasmaker=_Numerado)
    return buf.getvalue()


def _cabecera(titulo: str, periodo: int, emision: dt.date) -> list:
    return [
        Paragraph(_t(titulo), H1),
        _p(f"Periodo de los datos: {periodo}. Fecha de emisión de este documento: {emision.isoformat()}. "
           "El periodo es el año al que corresponden los datos; la fecha de emisión es el día en que se generó el PDF.", TXT),
        Spacer(1, 4),
    ]


def _aviso() -> Paragraph:
    return _p("Los valores se reproducen tal como están registrados, cada uno con su universo; no se calculan porcentajes, "
              "diferencias ni totales, y no se compara entre universos distintos. «—» indica que el dato no está disponible "
              "(ver el estado y la nota); 0 es un valor registrado.", TXT)


def ficha_localidad(detalle: dict, catalogo: list[IndicadorRead], emision: dt.date | None = None) -> bytes:
    emision = emision or dt.date.today()
    loc: LocalidadRead = detalle["localidad"]
    periodo: int = detalle["periodo"]
    obs = {o.indicador: o for o in detalle["observaciones"]}
    h = _cabecera(f"Ficha de localidad: {loc.nombre}", periodo, emision)
    h += [_p(f"CVEGEO: {loc.clave_oficial} · Municipio: {loc.municipio} · {_coords(loc)}", TXT), Spacer(1, 4), _aviso()]
    filas = [[_p(x, CEL_B) for x in ("Indicador", "Unidad", "Universo", "Valor (estado)", "Fuente", "Nota")]]
    claves = [i.clave for i in catalogo]
    for i in catalogo:
        o = obs.get(i.clave)
        filas.append([_p(f"{i.clave}\n{i.descripcion}"), _p(i.unidad), _p(i.universo), _p(_celda_valor(o)),
                      _p(o.fuente if o else "—"), _p(o.nota if o and o.nota else "—")])
    for o in detalle["observaciones"]:  # observaciones de indicadores fuera del catálogo listado (no debería ocurrir)
        if o.indicador not in claves:
            filas.append([_p(o.indicador), _p(o.unidad), _p(o.universo), _p(_celda_valor(o)), _p(o.fuente), _p(o.nota or "—")])
    h += [Paragraph("Indicadores", H2), _tabla(filas, [30 * mm, 20 * mm, 45 * mm, 28 * mm, 22 * mm, 35 * mm])]
    h += _fuentes(detalle["fuentes"])
    return _documento(f"Ficha {loc.clave_oficial} {periodo}", h, emision)


def ficha_comparacion(comp: dict, emision: dt.date | None = None) -> bytes:
    emision = emision or dt.date.today()
    a: LocalidadRead = comp["localidad_a"]
    b: LocalidadRead = comp["localidad_b"]
    periodo: int = comp["periodo"]
    h = _cabecera(f"Ficha comparativa: {a.nombre} y {b.nombre}", periodo, emision)
    h += [_p(f"A: {a.nombre} (CVEGEO {a.clave_oficial}, {a.municipio}) · {_coords(a)}", TXT),
          _p(f"B: {b.nombre} (CVEGEO {b.clave_oficial}, {b.municipio}) · {_coords(b)}", TXT),
          Spacer(1, 4), _aviso(), _p("Los valores de A y B se muestran lado a lado sin ordenar ni elegir una localidad.", TXT)]
    filas = [[_p(x, CEL_B) for x in ("Indicador", "Unidad", "Universo", f"A: {a.clave_oficial}", f"B: {b.clave_oficial}")]]
    for c in comp["indicadores"]:
        i = c.indicador

        def lado(o):
            if o is None:
                return SIN_OBS
            extra = f"\nFuente: {o.fuente}" + (f"\nNota: {o.nota}" if o.nota else "")
            return _celda_valor(o) + extra

        filas.append([_p(f"{i.clave}\n{i.descripcion}"), _p(i.unidad), _p(i.universo), _p(lado(c.a)), _p(lado(c.b))])
    h += [Paragraph("Indicadores", H2), _tabla(filas, [34 * mm, 22 * mm, 46 * mm, 39 * mm, 39 * mm])]
    h += _fuentes(comp["fuentes"])
    return _documento(f"Ficha comparativa {a.clave_oficial} {b.clave_oficial} {periodo}", h, emision)
