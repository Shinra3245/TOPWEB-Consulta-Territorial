"""Revisa los enlaces locales de los .md del repositorio (sin red).

Comprueba que cada enlace relativo apunte a un archivo existente dentro del
repositorio y, si lleva ancla, que el encabezado exista. Los enlaces
http/https no se visitan: se listan aparte como no verificados.
Uso: python -I scripts/verificar_enlaces_docs.py [RAIZ]   (sale con 1 si hay rotos)
"""
import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OMITIR = {"node_modules", ".git", ".venv", "dist", "__pycache__", "vendor"}
ENLACE = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
ENLACE_IMG = re.compile(r"\!\[[^\]]*\]\(([^)\s]+)\)")


def ancla(titulo: str) -> str:
    t = re.sub(r"[`*_]", "", titulo.strip().lower())
    t = re.sub(r"[^\w\- áéíóúñü]", "", t)
    return t.replace(" ", "-")


def anclas(ruta: Path) -> set[str]:
    out = set()
    en_codigo = False
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if linea.startswith("```"):
            en_codigo = not en_codigo
        if not en_codigo and (m := re.match(r"#{1,6}\s+(.*)", linea)):
            out.add(ancla(m.group(1)))
    return out


def main() -> int:
    mds = [p for p in RAIZ.rglob("*.md") if not OMITIR & set(p.relative_to(RAIZ).parts)]
    rotos, externos, total = [], set(), 0
    for md in sorted(mds):
        texto = md.read_text(encoding="utf-8")
        sin_codigo = re.sub(r"```.*?```", "", texto, flags=re.S)
        for destino in ENLACE.findall(sin_codigo) + ENLACE_IMG.findall(sin_codigo):
            if destino.startswith(("http://", "https://")):
                externos.add(destino)
                continue
            if destino.startswith(("mailto:", "#")) and not destino.startswith("#"):
                continue
            total += 1
            ruta_txt, _, frag = destino.partition("#")
            objetivo = md if not ruta_txt else (md.parent / ruta_txt).resolve()
            rel = md.relative_to(RAIZ)
            try:
                objetivo.relative_to(RAIZ)
            except ValueError:
                rotos.append(f"{rel}: {destino} (fuera del repositorio)")
                continue
            if not objetivo.exists():
                rotos.append(f"{rel}: {destino} (no existe)")
            elif frag and objetivo.suffix == ".md" and frag not in anclas(objetivo):
                rotos.append(f"{rel}: {destino} (ancla inexistente)")
    print(f"{len(mds)} archivos .md; {total} enlaces locales revisados; "
          f"{len(externos)} URL externas NO visitadas.")
    for r in rotos:
        print("ROTO", r)
    return 1 if rotos else 0


if __name__ == "__main__":
    sys.exit(main())
