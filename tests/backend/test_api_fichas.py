"""T10: fichas PDF individual y comparativa.

Firebase SIMULADO (tokens RSA locales). Base: SQLite en memoria (simulación) o PostgreSQL real
con TEST_DATABASE_URL. Datos ficticios. Los PDF se abren y se extrae su texto con pypdf (y,
si está disponible, con `pdftotext` de poppler como segundo lector independiente).
"""

import datetime as dt
import io
import re
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.core.auth import FirebaseTokenVerifier, get_token_verifier
from app.core.database import get_session_factory
from app.main import create_app
from app.models import Fuente, Indicador, Localidad, Observacion, Usuario
from app.services import fichas

from .firebase_helpers import PROJECT_ID, FakeCertificates, make_token

IND = "/api/v1/fichas/localidades/{}/pdf?periodo={}"
COMP = "/api/v1/fichas/comparacion/pdf?localidad_a={}&localidad_b={}&periodo={}"


@pytest.fixture
def api(session_factory, session):
    app = create_app()
    app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    f1 = Fuente(codigo="F_UNO", institucion="Inst Ficticia", titulo="Fuente ficticia 1", fecha_consulta=dt.date(2026, 1, 2))
    f2 = Fuente(codigo="F_DOS", institucion="Inst Ficticia", titulo="Fuente ficticia 2", enlace="https://ejemplo.invalid", edicion="2020", fecha_consulta=dt.date(2026, 1, 3))
    a = Localidad(clave_oficial="011000001", nombre="Árbol Ñandú Ficticio", municipio="Celaya", latitud=20.5, longitud=-100.8)
    b = Localidad(clave_oficial="011000002", nombre="Zeta & <Ficticia>", municipio="Celaya")
    c = Localidad(clave_oficial="011000003", nombre="Sin Filas", municipio="Celaya")
    i1 = Indicador(clave="IND_A", descripcion="Ind A", unidad="persona", universo="Universo A")
    i2 = Indicador(clave="IND_B", descripcion="Ind B", unidad="vivienda", universo="Universo B")
    i3 = Indicador(clave="IND_C", descripcion="Ind C", unidad="vivienda", universo="Universo C distinto")
    session.add_all([
        Usuario(firebase_uid="u-c", nombre="C", correo="c@e.com", rol="consulta"),
        Usuario(firebase_uid="u-a", nombre="A", correo="a@e.com", rol="administrador"),
        f1, f2, a, b, c, i1, i2, i3])
    session.flush()
    session.add_all([
        Observacion(localidad_id=a.id, indicador_id=i1.id, fuente_id=f1.id, periodo=2020, valor=0, estado="DISPONIBLE"),
        Observacion(localidad_id=a.id, indicador_id=i2.id, fuente_id=f2.id, periodo=2020, valor=None, estado="RESERVADO", nota="Reservado por la fuente"),
        Observacion(localidad_id=b.id, indicador_id=i1.id, fuente_id=f1.id, periodo=2020, valor=1234567, estado="DISPONIBLE"),
        Observacion(localidad_id=b.id, indicador_id=i3.id, fuente_id=f1.id, periodo=2020, valor=7, estado="DISPONIBLE"),
    ])
    session.commit()
    return TestClient(app)


def h(uid="u-c"):
    return {"Authorization": f"Bearer {make_token(uid)}"}


def texto(r) -> str:
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF-") and b"%%EOF" in r.content[-1024:]
    lector = PdfReader(io.BytesIO(r.content))
    return "\n".join(p.extract_text() for p in lector.pages)


def plano(t: str) -> str:
    return " ".join(t.split())


# --- Autorización (401/403) y errores JSON --------------------------------------------------
RUTAS = [IND.format("011000001", 2020), COMP.format("011000001", "011000002", 2020)]


@pytest.mark.parametrize("ruta", RUTAS)
def test_401_403_json(api, ruta):
    r = api.get(ruta)
    assert r.status_code == 401 and r.json()["error"] == "AUTH_REQUIRED" and r.headers["content-type"].startswith("application/json")
    r = api.get(ruta, headers={"Authorization": f"Bearer {make_token('u-a', aud='otro')}"})
    assert r.status_code == 401 and r.json()["error"] == "AUTH_INVALID"
    r = api.get(ruta, headers=h("u-desconocido"))
    assert r.status_code == 403 and r.json()["error"] == "FORBIDDEN" and r.headers["content-type"].startswith("application/json")


@pytest.mark.parametrize("uid", ["u-c", "u-a"])
def test_ambos_roles_descargan(api, uid):
    for ruta in RUTAS:
        r = api.get(ruta, headers=h(uid))
        assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]


def test_404_400_422_son_json(api):
    for ruta, st, cod in [
        (IND.format("011000099", 2020), 404, "NOT_FOUND"),
        (IND.format("011000001", 1999), 404, "PERIODO_NOT_FOUND"),
        (COMP.format("011000001", "011000099", 2020), 404, "NOT_FOUND"),
        (COMP.format("011000001", "011000002", 1999), 404, "PERIODO_NOT_FOUND"),
        (COMP.format("011000001", "011000001", 2020), 400, "INVALID_COMPARISON"),
        (IND.format("abc", 2020), 422, "VALIDATION_ERROR"),
        (IND.format("011000001", "x"), 422, "VALIDATION_ERROR"),
        ("/api/v1/fichas/localidades/011000001/pdf", 422, "VALIDATION_ERROR"),
        (COMP.format("011000001", "11", 2020), 422, "VALIDATION_ERROR"),
    ]:
        r = api.get(ruta, headers=h())
        assert r.status_code == st and r.json()["error"] == cod, (ruta, r.status_code, r.text[:100])
        assert r.headers["content-type"].startswith("application/json")


# --- Contenido ---------------------------------------------------------------------------
def test_ficha_individual_contenido(api):
    r = api.get(IND.format("011000001", 2020), headers=h())
    assert r.headers["content-disposition"] == 'attachment; filename="ficha-011000001-2020.pdf"'
    t = plano(texto(r))
    assert "011000001" in t and "Árbol Ñandú Ficticio" in t and "Celaya" in t  # CVEGEO con cero inicial, acentos
    assert "Periodo de los datos: 2020" in t and f"Fecha de emisión de este documento: {dt.date.today().isoformat()}" in t
    assert "20.5, -100.8" in t
    assert "IND_A" in t and "persona" in t and "Universo A" in t and "0 (DISPONIBLE)" in t  # cero ≠ faltante
    assert "— (RESERVADO)" in t and "Reservado por la fuente" in t and "F_DOS" in t
    assert "IND_C" in t and "Sin observación registrada" in t  # faltante explícito (A no tiene IND_C)
    assert "Fuentes" in t and "Inst Ficticia" in t and "https://ejemplo.invalid" in t and "2026-01-03" in t
    assert "no se calculan porcentajes" in t
    for prohibido in ("ganador", "%", "mayor que", "diferencia:"):
        assert prohibido not in t.replace("no se calculan porcentajes, diferencias ni totales", "")


def test_ficha_localidad_sin_filas_en_el_periodo(api):
    """Localidad existente y periodo existente (hay datos de otras): todo explícito y sin fuentes."""
    t = plano(texto(api.get(IND.format("011000003", 2020), headers=h())))
    assert t.count("Sin observación registrada") == 3
    assert "No hay fuentes" in t and "Coordenadas: sin dato" in t


def test_ficha_comparacion_contenido(api):
    r = api.get(COMP.format("011000001", "011000002", 2020), headers=h())
    assert r.headers["content-disposition"] == 'attachment; filename="ficha-comparacion-011000001-011000002-2020.pdf"'
    t = plano(texto(r))
    assert "A: 011000001" in t and "B: 011000002" in t and "Zeta & <Ficticia>" in t  # escapado correcto
    assert "0 (DISPONIBLE)" in t and "1 234 567 (DISPONIBLE)" in t and "7 (DISPONIBLE)" in t
    assert "— (RESERVADO)" in t and "Sin observación registrada" in t
    assert "Universo C distinto" in t and "Universo A" in t  # cada indicador con su universo
    assert "sin ordenar ni elegir" in t
    for prohibido in ("ganador", "%", "mayor que", "menor que", "diferencia:"):
        assert prohibido not in t.replace("no se calculan porcentajes, diferencias ni totales", "")
    assert "Periodo de los datos: 2020" in t and "F_UNO" in t and "F_DOS" in t


def test_comparacion_simetrica_no_ordena_ni_elige(api):
    ab = plano(texto(api.get(COMP.format("011000001", "011000002", 2020), headers=h())))
    ba = plano(texto(api.get(COMP.format("011000002", "011000001", 2020), headers=h())))
    assert ab.index("A: 011000001") < ab.index("B: 011000002")
    assert ba.index("A: 011000002") < ba.index("B: 011000001")


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="poppler no instalado")
def test_segundo_lector_pdftotext(api, tmp_path):
    r = api.get(COMP.format("011000001", "011000002", 2020), headers=h())
    f = tmp_path / "f.pdf"
    f.write_bytes(r.content)
    salida = subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True, text=True, check=True).stdout
    assert "Árbol Ñandú Ficticio" in salida and "1 234 567" in salida
    info = subprocess.run(["pdfinfo", str(f)], capture_output=True, text=True).stdout
    assert "Pages:" in info


def test_metadatos_pdf(api):
    lector = PdfReader(io.BytesIO(api.get(IND.format("011000001", 2020), headers=h()).content))
    assert "011000001" in lector.metadata.title and lector.metadata.author == "Consulta Territorial"


# --- Paginación y texto adverso ------------------------------------------------------------
def test_paginacion_numeracion_y_cabecera_repetida():
    from app.schemas.consulta import IndicadorRead, ObservacionDetalle
    from app.schemas.fuente import FuenteRead
    from app.schemas.localidad import LocalidadRead

    catalogo = [IndicadorRead(clave=f"IND_{i:03d}", descripcion=f"Descripción {i} " + "larga " * 20,
                              unidad="persona", universo="Universo " + "extenso " * 15) for i in range(80)]
    obs = [ObservacionDetalle(indicador=c.clave, unidad=c.unidad, universo=c.universo, periodo=2020,
                              valor=i, estado="DISPONIBLE", fuente="F", nota=None) for i, c in enumerate(catalogo)]
    detalle = {"periodo": 2020, "localidad": LocalidadRead(id=1, clave_oficial="000000001", nombre="L", municipio="M"),
               "observaciones": obs, "fuentes": [FuenteRead(codigo="F", institucion="I", titulo="T", fecha_consulta="2026-01-01")]}
    pdf = fichas.ficha_localidad(detalle, catalogo, emision=dt.date(2026, 12, 3))
    lector = PdfReader(io.BytesIO(pdf))
    assert len(lector.pages) >= 4
    for i, p in enumerate(lector.pages, 1):
        t = plano(p.extract_text())
        assert f"Página {i} de {len(lector.pages)}" in t
        if i > 1:
            assert "Indicador Unidad Universo Valor (estado) Fuente Nota" in t  # cabecera repetida
    todo = plano("\n".join(p.extract_text() for p in lector.pages))
    assert "IND_000" in todo and "IND_079" in todo and "Fecha de emisión de este documento: 2026-12-03" in todo


def test_texto_adverso_no_rompe_el_pdf(api, session):
    session.add(Localidad(clave_oficial="011000004", nombre="日本 <b>negrita</b> & </para> 😀", municipio="Celaya"))
    session.commit()
    r = api.get(COMP.format("011000004", "011000001", 2020), headers=h())
    t = plano(texto(r))
    assert "<b>negrita</b>" in t and "&" in t  # se muestra literal, no se interpreta como marcado
    assert api.get(IND.format("011000004", 2020), headers=h()).status_code == 200


def test_caida_de_bd_503_sin_fugas(api, monkeypatch):
    from sqlalchemy.exc import OperationalError
    from sqlalchemy.orm import Session
    originales = {k: getattr(Session, k) for k in ("scalars", "scalar", "execute")}
    n = {"v": 0}

    def envolver(nombre):
        def f(self, *a, **k):
            n["v"] += 1
            if n["v"] >= 2:  # la 1.ª consulta es la del rol; las siguientes, la ficha
                raise OperationalError("SELECT s", {}, Exception("password=hunter2 host=db.interno"))
            return originales[nombre](self, *a, **k)
        return f

    for k in originales:
        monkeypatch.setattr(Session, k, envolver(k))
    for ruta in RUTAS:
        n["v"] = 0
        r = api.get(ruta, headers=h())
        assert r.status_code in (503,) and r.json()["error"] == "DEPENDENCY_UNAVAILABLE"
        assert "hunter2" not in r.text and "db.interno" not in r.text


def test_cors_expone_content_disposition(api):
    r = api.get(RUTAS[0], headers={**h(), "Origin": "http://localhost:5188"})
    assert "content-disposition" in r.headers["access-control-expose-headers"].lower()


def test_t_sin_perdida_silenciosa():
    assert fichas._t("a\x00b\x07c") == "a[U+0000]b[U+0007]c"  # controles visibles, no descartados
    assert fichas._t("日😀") == "[U+65E5][U+1F600]"
    assert fichas._t("<b>&") == "&lt;b&gt;&amp;"
    assert fichas._t("e\u0301") == "é"  # NFC: la marca combinante se compone, no se pierde
    assert fichas._t("áéíóúñÑüÜ¿¡€–“”…") == "áéíóúñÑüÜ¿¡€–“”…"  # Latin-1 y puntuación habitual: tal cual


def _tokens(n: int, pref: str) -> str:
    return " ".join(f"{pref}{i:05d}" for i in range(n))


def _todo(r) -> str:
    return plano(texto(r))


def test_filas_mas_altas_que_una_pagina_no_ocultan_nada(api, session):
    """Nota, descripción y universo de 10 000 caracteres (el máximo): sin 500 y con todos los fragmentos presentes."""
    nota, desc, univ = _tokens(1400, "NOTA")[:10000], _tokens(1400, "DESC")[:10000], _tokens(1400, "UNIV")[:10000]
    enlace = "https://ejemplo.invalid/" + "x" * 1976
    assert len(nota) == len(desc) == len(univ) == 10000 and len(enlace) == 2000
    ind = session.query(Indicador).filter_by(clave="IND_A").one()
    ind.descripcion, ind.universo = desc, univ
    fu = session.query(Fuente).filter_by(codigo="F_UNO").one()
    fu.enlace, fu.edicion, fu.institucion, fu.titulo = enlace, "E" * 100, "I" * 200, "T" * 255
    ob = session.query(Observacion).filter_by(valor=1234567).one()
    ob.estado, ob.valor, ob.nota = "SIN_DATO", None, nota
    session.commit()
    for ruta in (RUTAS[0].replace("011000001", "011000002"), RUTAS[1]):
        r = api.get(ruta, headers=h())
        t = _todo(r)
        paginas = len(PdfReader(io.BytesIO(r.content)).pages)
        assert paginas >= 6, paginas
        for prefijo, esperado in (("NOTA", nota), ("DESC", desc), ("UNIV", univ)):
            if prefijo == "NOTA" and "011000002" not in ruta and "comparacion" not in ruta:
                continue
            for tok in esperado.split():
                assert tok in t, (ruta, tok)
        # texto continuo sin espacios (enlace, edición, institución, título): ninguna parte se pierde
        # (se quitan los pies «Página x de y» y las cabeceras repetidas que se intercalan entre páginas)
        limpio = re.sub(r"Página \d+ de \d+|Código Institución Título Edición Enlace Fecha de consulta"
                        r"|Indicador Unidad Universo (?:Valor \(estado\) Fuente Nota|A: \d+ B: \d+)", "", t)
        sin_espacios = limpio.replace(" ", "")
        # el enlace sin espacios cruza páginas: se comprueba que no falte ningún carácter (y su inicio)
        assert "https://ejemplo.invalid/" in sin_espacios and sin_espacios.count("x") >= 1976
        assert "E" * 100 in sin_espacios and "I" * 200 in sin_espacios and "T" * 255 in sin_espacios
        assert "(cont.)" in t


def test_limites_validados_en_admin_acordes_al_contrato(api):
    ad = {"Authorization": f"Bearer {make_token('u-a')}"}
    base = {"localidad": "011000001", "indicador": "IND_B", "periodo": 2021, "valor": None, "estado": "SIN_DATO", "fuente": "F_UNO"}
    assert api.post("/api/v1/admin/observaciones", json={**base, "nota": "n" * 10001}, headers=ad).status_code == 422
    assert api.post("/api/v1/admin/observaciones", json={**base, "nota": "ñ" * 10000}, headers=ad).status_code == 201
    assert api.patch("/api/v1/admin/observaciones/011000001/IND_B/2021", json={"nota": "n" * 10001}, headers=ad).status_code == 422
    ind = {"clave": "IND_L", "descripcion": "d", "unidad": "u", "universo": "u"}
    assert api.post("/api/v1/admin/indicadores", json={**ind, "descripcion": "d" * 10001}, headers=ad).status_code == 422
    assert api.post("/api/v1/admin/indicadores", json={**ind, "universo": "u" * 10001}, headers=ad).status_code == 422
    fu = {"codigo": "F_L", "institucion": "i", "titulo": "t", "fecha_consulta": "2026-01-05"}
    assert api.post("/api/v1/admin/fuentes", json={**fu, "institucion": "i" * 201}, headers=ad).status_code == 422
    assert api.post("/api/v1/admin/fuentes", json={**fu, "enlace": "e" * 2001}, headers=ad).status_code == 422
    assert api.post("/api/v1/admin/fuentes", json={**fu, "institucion": "i" * 200, "enlace": "e" * 2000, "titulo": "t" * 255, "edicion": "e" * 100}, headers=ad).status_code == 201
    # el valor máximo aceptado por la API se imprime completo


def test_el_maximo_de_la_api_se_imprime_completo(api):
    ad = {"Authorization": f"Bearer {make_token('u-a')}"}
    nota = _tokens(1400, "MAX")[:10000]
    r = api.post("/api/v1/admin/observaciones", json={"localidad": "011000003", "indicador": "IND_A", "periodo": 2020,
                 "valor": None, "estado": "NO_APLICA", "fuente": "F_UNO", "nota": nota}, headers=ad)
    assert r.status_code == 201
    t = _todo(api.get(IND.format("011000003", 2020), headers=h()))
    assert all(tok in t for tok in nota.split()) and "NO_APLICA" in t


def test_cualquier_texto_admitido_genera_pdf(api, session):
    raros = "日本語 😀 \x07 \u202e \u200b e\u0301 ﷽ <para> &amp; </b>"
    session.add(Localidad(clave_oficial="011000005", nombre=raros, municipio=raros))
    session.add(Indicador(clave="IND_R", descripcion=raros * 5, unidad=raros, universo=raros * 5))
    session.commit()
    for ruta in (IND.format("011000005", 2020), COMP.format("011000005", "011000001", 2020)):
        t = _todo(api.get(ruta, headers=h()))
        assert "[U+65E5]" in t and "[U+1F600]" in t and "[U+0007]" in t and "<para>" in t and "&amp;" in t
        assert "?" not in t.replace("¿Qué?", "")  # nada se sustituye por «?»
