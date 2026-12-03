"""Fichas PDF (individual y comparativa) generadas en el servidor con reportlab.

Solo presentan lo que la API de consulta ya devuelve: valores tal cual, con unidad, universo,
estado, fuente y nota; los indicadores sin observación se listan como «Sin observación
registrada». No hay porcentajes, diferencias, totales ni ganador entre localidades.
Tipografía: Bitstream Vera (incluida con reportlab, licencia libre; se incrusta el subconjunto
usado). Un carácter que la fuente no dibuja se muestra como `[U+XXXX]` (nunca se sustituye ni se
pierde en silencio). Las celdas más altas que una página se fragmentan en filas consecutivas
marcadas «(cont.)», de modo que ningún texto válido se oculta ni provoca un error.
"""

from __future__ import annotations

import datetime as dt
import io
import os
import unicodedata
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas.consulta import IndicadorRead, ObservacionDetalle
from app.schemas.fuente import FuenteRead
from app.schemas.localidad import LocalidadRead

import reportlab

_FUENTES = os.path.join(os.path.dirname(reportlab.__file__), "fonts")
pdfmetrics.registerFont(TTFont("Vera", os.path.join(_FUENTES, "Vera.ttf")))
pdfmetrics.registerFont(TTFont("Vera-Bold", os.path.join(_FUENTES, "VeraBd.ttf")))
_CARACTERES = pdfmetrics.getFont("Vera").face.charToGlyph  # code point → glyph
ALTO_MAX_CELDA = 200 * mm  # menor que el área útil de una página A4: una celda más alta se fragmenta

SIN_OBS = "Sin observación registrada"
_ESTILOS = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=_ESTILOS["Title"], fontName="Vera-Bold", fontSize=16, leading=19, alignment=0)
H2 = ParagraphStyle("h2", parent=_ESTILOS["Heading2"], fontName="Vera-Bold", fontSize=12, spaceBefore=10)
TXT = ParagraphStyle("txt", parent=_ESTILOS["BodyText"], fontName="Vera", fontSize=8.5, leading=11)
CEL = ParagraphStyle("cel", parent=TXT, fontSize=7.5, leading=9.2)
CEL_B = ParagraphStyle("celb", parent=CEL, fontName="Vera-Bold")


def _t(valor) -> str:
    """Texto seguro para Paragraph: normalizado (NFC), escapado, y sin pérdida silenciosa.

    Saltos de línea y tabuladores se conservan como espacio/salto; todo carácter que la fuente
    no dibuja (controles, CJK, emoji…) se escribe `[U+XXXX]` para que el dato siga siendo legible.
    """
    texto = unicodedata.normalize("NFC", "" if valor is None else str(valor))
    salida = []
    for c in texto:
        if c == "\n":
            salida.append("\n")
        elif c in "\t\r":
            salida.append(" ")
        elif ord(c) in _CARACTERES and c.isprintable():
            salida.append(c)
        else:
            salida.append(f"[U+{ord(c):04X}]")
    return escape("".join(salida)).replace("\n", "<br/>")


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
            self.setFont("Vera", 8)
            self.drawRightString(A4[0] - 15 * mm, 10 * mm, f"Página {self._pageNumber} de {total}")
            super().showPage()
        super().save()


def _filas(textos: list[str], anchos: list[float], clave: str, estilo=CEL) -> list[list[Paragraph]]:
    """Una fila lógica → una o más filas físicas: ninguna celda supera ALTO_MAX_CELDA.

    Cada celda se parte con `Paragraph.split`; las filas de continuación repiten la clave
    seguida de «(cont.)» y dejan vacías las celdas que ya terminaron.
    """
    partes: list[list[Paragraph]] = []
    for texto, ancho in zip(textos, anchos):
        resto, trozos = _p(texto, estilo), []
        while True:
            pedazos = resto.split(ancho - 6, ALTO_MAX_CELDA)
            if len(pedazos) < 2:
                trozos.append(pedazos[0] if pedazos else resto)
                break
            trozos.append(pedazos[0])
            resto = pedazos[1]
        partes.append(trozos)
    n = max(len(t) for t in partes)
    filas = []
    for k in range(n):
        fila = []
        for j, trozos in enumerate(partes):
            if k < len(trozos):
                fila.append(trozos[k])
            else:
                fila.append(_p("", estilo))
        if k > 0:
            fila[0] = _p(f"{clave} (cont.)", estilo) if len(partes[0]) <= k else fila[0]
        filas.append(fila)
    return filas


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


ANCHOS_FUENTES = [24 * mm, 30 * mm, 42 * mm, 24 * mm, 40 * mm, 20 * mm]
ANCHOS_IND = [28 * mm, 18 * mm, 48 * mm, 28 * mm, 22 * mm, 36 * mm]
ANCHOS_COMP = [32 * mm, 18 * mm, 48 * mm, 41 * mm, 41 * mm]


def _fuentes(fuentes: list[FuenteRead]):
    if not fuentes:
        return [Paragraph("Fuentes", H2), _p("No hay fuentes: no existen observaciones para citar.", TXT)]
    filas = [[_p(h, CEL_B) for h in ("Código", "Institución", "Título", "Edición", "Enlace", "Fecha de consulta")]]
    for f in fuentes:
        filas += _filas([f.codigo, f.institucion, f.titulo, f.edicion or "sin dato", f.enlace or "sin dato",
                         f.fecha_consulta or "sin dato"], ANCHOS_FUENTES, f.codigo)
    return [Paragraph("Fuentes", H2), _tabla(filas, ANCHOS_FUENTES)]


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
        filas += _filas([f"{i.clave}\n{i.descripcion}", i.unidad, i.universo, _celda_valor(o),
                         o.fuente if o else "—", o.nota if o and o.nota else "—"], ANCHOS_IND, i.clave)
    for o in detalle["observaciones"]:  # observaciones de indicadores fuera del catálogo listado (no debería ocurrir)
        if o.indicador not in claves:
            filas += _filas([o.indicador, o.unidad, o.universo, _celda_valor(o), o.fuente, o.nota or "—"], ANCHOS_IND, o.indicador)
    h += [Paragraph("Indicadores", H2), _tabla(filas, ANCHOS_IND)]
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

        filas += _filas([f"{i.clave}\n{i.descripcion}", i.unidad, i.universo, lado(c.a), lado(c.b)], ANCHOS_COMP, i.clave)
    h += [Paragraph("Indicadores", H2), _tabla(filas, ANCHOS_COMP)]
    h += _fuentes(comp["fuentes"])
    return _documento(f"Ficha comparativa {a.clave_oficial} {b.clave_oficial} {periodo}", h, emision)
