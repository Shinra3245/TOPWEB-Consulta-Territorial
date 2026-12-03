"""Compara una base ORIGEN con una RESTAURADA: filas, contenido, catálogo del esquema, secuencias y respuestas de la API.

Uso: TOPWEB_VERIF_ORIGEN=<url> TOPWEB_VERIF_DESTINO=<url> python verificar_restauracion.py [--esperar-diferencias]
Las URL (con clave) se leen SOLO del entorno, deben ser locales y nunca se imprimen; por argv se rechazan.
Con --esperar-diferencias el éxito es detectar al menos una (control negativo del verificador). Solo lectura sobre ambas bases.
Imprime JSON sin credenciales; sale con 0 si el resultado es el esperado.
"""
import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "backend"), str(RAIZ)]

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.core.auth import FirebaseTokenVerifier, get_token_verifier  # noqa: E402
from app.core.config import normalize_database_url  # noqa: E402
from app.core.database import get_session_factory  # noqa: E402
from app.main import create_app  # noqa: E402
from tests.backend.firebase_helpers import PROJECT_ID, FakeCertificates, make_token  # noqa: E402
from tests.carga import seguridad  # noqa: E402


def huella_tablas(eng):
    out = {}
    with eng.connect() as c:
        tablas = [r[0] for r in c.execute(text("select tablename from pg_tables where schemaname='public' order by 1"))]
        for t in tablas:
            n = c.execute(text(f'select count(*) from "{t}"')).scalar()
            # contenido completo y ordenado por la fila entera: no depende de la clave primaria ni del orden físico
            h = c.execute(text(f'select coalesce(md5(string_agg(x::text, \'|\' order by x::text)), \'\') from "{t}" x')).scalar()
            out[t] = {"filas": n, "md5": h}
    return out


def esquema(eng):
    with eng.connect() as c:
        q = lambda s: [tuple(map(str, r)) for r in c.execute(text(s))]
        return {
            "columnas": q("select table_name,column_name,data_type,is_nullable,coalesce(column_default,'') from information_schema.columns where table_schema='public' order by 1,2"),
            # pg_dump/pg_restore re-serializa el TEXTO de las restricciones CHECK (misma semántica, distinta forma: ARRAY[...]::text[] vs ARRAY[(..)::text]);
            # por eso en CHECK se compara nombre y validación y se prueba aparte que actúan (checks_actuan).
            "restricciones": q("select conrelid::regclass::text,conname,contype,case when contype='c' then '' else pg_get_constraintdef(oid) end,convalidated from pg_constraint where connamespace='public'::regnamespace order by 1,2"),
            "indices": q("select tablename,indexname,indexdef from pg_indexes where schemaname='public' order by 1,2"),
            "secuencias": q("select sequencename,last_value from pg_sequences where schemaname='public' order by 1"),
            "version_alembic": q("select version_num from alembic_version"),
        }


def respuestas_api(url):
    sf = sessionmaker(create_engine(normalize_database_url(url)), expire_on_commit=False)
    app = create_app()
    app.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(PROJECT_ID, FakeCertificates())
    app.dependency_overrides[get_session_factory] = lambda: sf
    c = TestClient(app)
    res = {}
    # el usuario de verificación debe existir en la base (viene del respaldo); se usa el primero registrado
    with sf() as s:
        uid = s.execute(text("select firebase_uid from usuarios order by firebase_uid limit 1")).scalar()
    h = {"Authorization": f"Bearer {make_token(uid)}"}
    cat = c.get("/api/v1/localidades", headers=h)
    res["catalogo"] = (cat.status_code, hashlib.md5(cat.content).hexdigest())
    claves = [l["clave_oficial"] for l in cat.json()["localidades"]]
    det = [c.get(f"/api/v1/localidades/{k}?periodo=2020", headers=h) for k in claves]
    res["detalles"] = (sorted({r.status_code for r in det}), hashlib.md5(b"".join(r.content for r in det)).hexdigest())
    comp = [c.get(f"/api/v1/comparaciones?localidad_a={a}&localidad_b={b}&periodo=2020", headers=h) for a, b in zip(claves, claves[1:])]
    res["comparaciones"] = (sorted({r.status_code for r in comp}), hashlib.md5(b"".join(r.content for r in comp)).hexdigest())
    for nombre, ruta in (("indicadores", "/api/v1/indicadores"), ("fuentes", "/api/v1/fuentes")):
        r = c.get(ruta, headers=h)
        res[nombre] = (r.status_code, hashlib.md5(r.content).hexdigest())
    pdf = c.get(f"/api/v1/fichas/localidades/{claves[0]}/pdf?periodo=2020", headers=h)
    res["pdf_detalle"] = (pdf.status_code, pdf.content[:5] == b"%PDF-")
    return res


def integridad_destino(eng):
    with eng.connect() as c:
        huerfanas = {}
        for tabla, col, ref in (("observaciones", "localidad_id", "localidades"), ("observaciones", "indicador_id", "indicadores"), ("observaciones", "fuente_id", "fuentes")):
            huerfanas[f"{tabla}.{col}"] = c.execute(text(f"select count(*) from {tabla} t left join {ref} r on r.id=t.{col} where r.id is null")).scalar()
        no_validadas = c.execute(text("select count(*) from pg_constraint where connamespace='public'::regnamespace and not convalidated")).scalar()
    return {"observaciones_huerfanas": huerfanas, "restricciones_no_validadas": no_validadas}


def checks_actuan(eng):
    """Las restricciones CHECK de la base restaurada rechazan lo inválido (cada intento se revierte)."""
    intentos = {
        "rol_invalido": "insert into usuarios(firebase_uid,nombre,correo,rol) values ('chk','x','chk@example.com','otro')",
        "estado_invalido": "insert into observaciones(localidad_id,indicador_id,fuente_id,periodo,valor,estado) select l.id,i.id,f.id,2099,1,'MALO' from localidades l, indicadores i, fuentes f limit 1",
        "disponible_sin_valor": "insert into observaciones(localidad_id,indicador_id,fuente_id,periodo,valor,estado) select l.id,i.id,f.id,2098,null,'DISPONIBLE' from localidades l, indicadores i, fuentes f limit 1",
        "valor_negativo": "insert into observaciones(localidad_id,indicador_id,fuente_id,periodo,valor,estado) select l.id,i.id,f.id,2097,-1,'DISPONIBLE' from localidades l, indicadores i, fuentes f limit 1",
        "coordenada_fuera_de_rango": "insert into localidades(clave_oficial,nombre,municipio,latitud,longitud) values ('999999998','x','y',95,0)",
        "cvegeo_duplicada": "insert into localidades(clave_oficial,nombre,municipio) select clave_oficial,'x','y' from localidades limit 1",
    }
    out = {}
    for nombre, sql in intentos.items():
        with eng.connect() as c:
            t = c.begin()
            try:
                c.execute(text(sql)); out[nombre] = False  # NO debió insertar
            except Exception:
                out[nombre] = True
            finally:
                t.rollback()
    return out


def main():
    seguridad.rechazar_urls_en_argv()
    origen = seguridad.url_desde_entorno("TOPWEB_VERIF_ORIGEN", "base de origen")
    destino = seguridad.url_desde_entorno("TOPWEB_VERIF_DESTINO", "base restaurada")
    esperar_dif = "--esperar-diferencias" in sys.argv
    eo, ed = (create_engine(normalize_database_url(u)) for u in (origen, destino))
    r = {"tablas_origen": huella_tablas(eo), "tablas_restaurada": huella_tablas(ed)}
    r["tablas_iguales"] = r["tablas_origen"] == r["tablas_restaurada"]
    so, sd = esquema(eo), esquema(ed)
    r["esquema_igual"] = {k: so[k] == sd[k] for k in so}
    ao, ad = respuestas_api(origen), respuestas_api(destino)
    r["api_igual"] = {k: ao[k] == ad[k] for k in ao}
    r["api_origen"] = {k: ao[k][0] for k in ao}
    r["integridad_restaurada"] = integridad_destino(ed)
    r["checks_actuan_en_restaurada"] = checks_actuan(ed)
    iguales = r["tablas_iguales"] and all(r["esquema_igual"].values()) and all(r["api_igual"].values())
    r["resultado"] = "IGUALES" if iguales else "DIFERENTES"
    print(json.dumps(r, indent=1, ensure_ascii=False))
    ok = (not iguales) if esperar_dif else (iguales and not any(r["integridad_restaurada"]["observaciones_huerfanas"].values()) and r["integridad_restaurada"]["restricciones_no_validadas"] == 0 and all(r["checks_actuan_en_restaurada"].values()))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
