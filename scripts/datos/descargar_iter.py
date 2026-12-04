#!/usr/bin/env python3
"""Descarga y prepara localmente el paquete ITER 2020 de Guanajuato.

El comando no escribe en bases de datos ni publica datos. El lote solo aparece
cuando la fuente y los CSV pasan las comprobaciones existentes del proyecto.
"""

from __future__ import annotations

import argparse
import csv
import ctypes
import errno
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Callable

RAIZ = Path(__file__).resolve().parents[2]
URL_OFICIAL = "https://www.inegi.org.mx/contenidos/programas/ccpv/2020/datosabiertos/iter/iter_11_cpv2020_csv.zip"
ARCHIVO_ZIP = "iter_11_cpv2020_csv.zip"
SHA256_ESPERADO = "d8e060db9a11d7cdf78a761bfd7732c8b7643d592b0a885919baef7a7de2179c"
MAX_DESCARGA = 16 * 1024 * 1024
MAX_MIEMBROS = 32
MAX_EXPANDIDO = 64 * 1024 * 1024
TIPOS_ZIP = {"application/zip", "application/x-zip-compressed", "application/octet-stream"}
MIEMBROS_ESPERADOS = {
    "datos": "conjunto_de_datos_iter_11CSV20.csv",
    "diccionario": "diccionario_datos_iter_11CSV20.csv",
    "metadatos": "metadatos_iter_11_cpv2020.txt",
}
COLUMNAS_OBSERVACIONES = [
    "clave_localidad", "nombre_localidad", "indicador", "periodo",
    "unidad", "valor", "estado", "fuente",
]
COLUMNAS_COORDENADAS = [
    "clave_localidad", "nombre_localidad", "latitud", "longitud", "fuente",
]
CATALOGO = RAIZ / "docs/semana-1/catalogo-20-localidades.csv"
COORDENADAS = RAIZ / "docs/semana-1/coordenadas-20-localidades.csv"


class LoteInvalido(ValueError):
    """El archivo o la salida no cumplen el contrato esperado."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _validar_url_oficial(url: str) -> None:
    try:
        parsed = urllib.parse.urlsplit(url)
        port = parsed.port
    except ValueError as error:
        raise LoteInvalido("La redirección contiene una URL inválida.") from error
    if (
        parsed.scheme != "https"
        or parsed.hostname not in {"inegi.org.mx", "www.inegi.org.mx"}
        or port not in (None, 443)
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise LoteInvalido("La solicitud o redirección sale del dominio oficial HTTPS del INEGI.")


class RedireccionINEGI(urllib.request.HTTPRedirectHandler):
    """Valida cada destino de redirección antes de que urllib lo solicite."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validar_url_oficial(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _abrir_url_oficial(request, timeout: int):
    opener = urllib.request.build_opener(RedireccionINEGI())
    return opener.open(request, timeout=timeout)


def descargar(opener: Callable | None = None) -> tuple[bytes, str, str]:
    _validar_url_oficial(URL_OFICIAL)
    request = urllib.request.Request(URL_OFICIAL, headers={"User-Agent": "TOPWEB-Consulta-Territorial/1.0"})
    try:
        response = (opener or _abrir_url_oficial)(request, timeout=30)
        with response:
            if getattr(response, "status", 200) != 200:
                raise LoteInvalido(f"INEGI respondió HTTP {response.status}.")
            final_url = response.geturl()
            try:
                _validar_url_oficial(final_url)
            except LoteInvalido as error:
                raise LoteInvalido("La respuesta redirigió fuera del dominio oficial HTTPS del INEGI.") from error

            media_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if media_type not in TIPOS_ZIP:
                raise LoteInvalido(f"Tipo de contenido inesperado: {media_type or 'ausente'}.")
            return _leer_respuesta(response), final_url, media_type
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        # Las excepciones de urllib pueden incluir la URL completa, con query temporal.
        raise LoteInvalido(
            f"No se pudo completar la descarga desde INEGI ({type(error).__name__})."
        ) from error


def _leer_respuesta(response) -> bytes:
    declarado = response.headers.get("Content-Length")
    if declarado is not None:
        declarado = declarado.strip()
        if not declarado or not all("0" <= char <= "9" for char in declarado):
            raise LoteInvalido("INEGI devolvió un Content-Length inválido.")
        try:
            longitud = int(declarado)
        except ValueError as error:
            raise LoteInvalido("INEGI devolvió un Content-Length inválido.") from error
        if longitud < 0:
            raise LoteInvalido("INEGI devolvió un Content-Length inválido.")
        if longitud > MAX_DESCARGA:
            raise LoteInvalido("La descarga supera el límite de 16 MiB.")
    chunks: list[bytes] = []
    total = 0
    while chunk := response.read(1024 * 256):
        total += len(chunk)
        if total > MAX_DESCARGA:
            raise LoteInvalido("La descarga supera el límite de 16 MiB.")
        chunks.append(chunk)
    if declarado and longitud != total:
        raise LoteInvalido("El tamaño descargado no coincide con Content-Length.")
    return b"".join(chunks)


def validar_zip(data: bytes, expected_sha256: str = SHA256_ESPERADO) -> dict:
    actual = sha256(data)
    if actual != expected_sha256:
        raise LoteInvalido(f"SHA-256 inesperado ({actual}); no se preparó el lote.")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            infos = archive.infolist()
            _validar_limites_zip(infos)
            dañados = archive.testzip()
            if dañados:
                raise LoteInvalido(f"Miembro ZIP con CRC incorrecto: {dañados}.")
            miembros = {
                key: _unico_sufijo(infos, suffix)
                for key, suffix in MIEMBROS_ESPERADOS.items()
            }
    except (zipfile.BadZipFile, OSError, RuntimeError) as error:
        raise LoteInvalido(f"El archivo descargado no es un ZIP válido: {error}.") from error
    return {"sha256": actual, "members": miembros}


def _validar_limites_zip(infos: list[zipfile.ZipInfo]) -> None:
    if not infos or len(infos) > MAX_MIEMBROS:
        raise LoteInvalido(f"El ZIP debe contener entre 1 y {MAX_MIEMBROS} miembros.")
    total = 0
    names: set[str] = set()
    for info in infos:
        normalized = info.filename.replace("\\", "/")
        path = PurePosixPath(normalized)
        windows_path = PureWindowsPath(info.filename)
        if path.as_posix() in names:
            raise LoteInvalido(f"Miembro ZIP duplicado: {info.filename}.")
        names.add(path.as_posix())
        if (
            path.is_absolute()
            or windows_path.is_absolute()
            or bool(windows_path.drive)
            or ".." in path.parts
            or info.filename.startswith(("/", "\\"))
        ):
            raise LoteInvalido(f"Ruta insegura dentro del ZIP: {info.filename}.")
        if info.flag_bits & 1:
            raise LoteInvalido(f"No se aceptan miembros cifrados: {info.filename}.")
        total += info.file_size
        if total > MAX_EXPANDIDO:
            raise LoteInvalido("El contenido expandido del ZIP supera 64 MiB.")
        if info.file_size > 0 and (info.compress_size == 0 or info.file_size / info.compress_size > 100):
            raise LoteInvalido(f"Relación de compresión excesiva: {info.filename}.")


def _unico_sufijo(infos: list[zipfile.ZipInfo], suffix: str) -> str:
    matches = [info.filename for info in infos if info.filename.endswith(suffix)]
    if len(matches) != 1:
        raise LoteInvalido(f"Se esperaba un único miembro *{suffix}; encontrados: {len(matches)}.")
    return matches[0]


def _ejecutar_validadores(zip_path: Path, catalogo: Path, coordenadas_generadas: Path) -> str:
    validar = [
        sys.executable, "-I", str(RAIZ / "scripts/datos/validar_iter.py"), str(zip_path),
        "--observaciones", str(catalogo), "--coordenadas", str(coordenadas_generadas),
    ]
    diccionario = [sys.executable, "-I", str(RAIZ / "scripts/datos/verificar_diccionario_iter.py"), str(zip_path)]
    resultados = []
    for command in (validar, diccionario):
        result = subprocess.run(command, cwd=RAIZ, capture_output=True, text=True, check=False)
        if result.returncode:
            detalle = (result.stderr or result.stdout).strip()
            raise LoteInvalido(f"Falló {' '.join(command[1:3])}: {detalle}")
        resultados.append(result.stdout.strip())
    return "\n".join(resultados)


def _conteo_csv(path: Path, columnas: list[str], claves: bool = False) -> tuple[int, int]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != columnas:
            raise LoteInvalido(f"Encabezado inesperado en {path.name}: {reader.fieldnames}.")
        rows = list(reader)
    return len(rows), len({row["clave_localidad"] for row in rows}) if claves else 0


def _estado_git() -> tuple[str, bool | None]:
    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        check=False,
    )
    estado = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=normal"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        check=False,
    )
    revision_git = revision.stdout.strip() if revision.returncode == 0 else "UNKNOWN"
    git_dirty = bool(estado.stdout.strip()) if estado.returncode == 0 else None
    return revision_git, git_dirty


def preparar_lote(
    destino: Path,
    opener: Callable | None = None,
    expected_sha256: str = SHA256_ESPERADO,
    validator: Callable = _ejecutar_validadores,
    catalogo: Path = CATALOGO,
    coordenadas: Path = COORDENADAS,
) -> Path:
    requested_path = destino.expanduser().absolute()
    if requested_path.exists() or requested_path.is_symlink():
        raise LoteInvalido(f"El destino ya existe; no se sobrescribe: {requested_path}.")
    if not requested_path.parent.is_dir():
        raise LoteInvalido("La carpeta padre del destino debe existir.")
    destino = requested_path.parent.resolve() / requested_path.name

    data, _, media_type = descargar(opener)
    zip_info = validar_zip(data, expected_sha256)
    stage = Path(tempfile.mkdtemp(prefix=f".{destino.name}.partial-", dir=destino.parent))
    try:
        source_dir = stage / "source"
        source_dir.mkdir()
        zip_path = source_dir / ARCHIVO_ZIP
        zip_path.write_bytes(data)
        catalog_copy = stage / "catalogo-20-localidades.csv"
        shutil.copyfile(catalogo, catalog_copy)
        coords_generated = stage / "coordenadas-20-localidades.csv"
        validator(zip_path, catalog_copy, coords_generated)
        if not coords_generated.is_file() or coords_generated.read_bytes() != coordenadas.read_bytes():
            raise LoteInvalido("Las coordenadas generadas no coinciden byte por byte con el archivo versionado.")
        observations, locality_count = _conteo_csv(catalog_copy, COLUMNAS_OBSERVACIONES, claves=True)
        coordinate_count, _ = _conteo_csv(coords_generated, COLUMNAS_COORDENADAS)
        if (observations, locality_count, coordinate_count) != (60, 20, 20):
            raise LoteInvalido("El lote no contiene las 60 observaciones y las 20 localidades esperadas.")

        manifest = _crear_manifiesto(
            zip_info, media_type, data, catalog_copy, coords_generated,
            observations, locality_count, coordinate_count,
        )
        (stage / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        if destino.exists() or destino.is_symlink():
            raise LoteInvalido(f"El destino apareció durante el proceso; no se sobrescribe: {destino}.")
        _publicar_directorio_sin_reemplazo(stage, destino)
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return destino


def _crear_manifiesto(
    zip_info: dict[str, str], media_type: str, archive: bytes,
    catalogo: Path, coordenadas: Path, observations: int, localities: int, coordinates: int,
) -> dict:
    revision, git_dirty = _estado_git()
    return {
        "source_id": "INEGI_CENSO_2020",
        "publisher": "Instituto Nacional de Estadística y Geografía (INEGI)",
        "official_url": URL_OFICIAL,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "source_file": f"source/{ARCHIVO_ZIP}",
        "media_type": media_type,
        "source_period": "2020",
        "edition": "Datos oportunos; diccionario cuarta edición",
        "geographic_coverage": "Guanajuato; salidas TOPWEB para 20 localidades del municipio 11007 Celaya",
        "analysis_unit": "localidad",
        "license_or_terms": "https://www.inegi.org.mx/inegi/terminos.html",
        "source_sha256": zip_info["sha256"],
        "source_bytes": len(archive),
        "zip_members": zip_info["members"],
        "methodology": [
            "scripts/datos/validar_iter.py: contrasta el CSV canónico de 8 columnas con ITER y deriva coordenadas.",
            "scripts/datos/verificar_diccionario_iter.py: comprueba descripciones, universos y metadatos.",
            "Las coordenadas derivadas deben coincidir byte por byte con el archivo versionado.",
        ],
        "git_revision": revision,
        "git_dirty": git_dirty,
        "outputs": [
            {
                "path": catalogo.name,
                "sha256": _sha256_file(catalogo),
                "rows": observations,
                "columns": COLUMNAS_OBSERVACIONES,
                "origin": "copied_from_versioned_t02",
            },
            {
                "path": coordenadas.name,
                "sha256": _sha256_file(coordenadas),
                "rows": coordinates,
                "columns": COLUMNAS_COORDENADAS,
                "origin": "derived_from_iter_zip",
            },
        ],
        "locality_count": localities,
        "warnings": [],
    }


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _publicar_directorio_sin_reemplazo(origen: Path, destino: Path) -> None:
    """Publica el lote atómicamente en Linux y nunca reemplaza una ruta existente."""
    if not sys.platform.startswith("linux"):
        raise LoteInvalido("La publicación atómica sin sobrescritura requiere Linux.")

    libc = ctypes.CDLL(None, use_errno=True)
    renameat2 = getattr(libc, "renameat2", None)
    if renameat2 is None:
        raise LoteInvalido("El sistema no ofrece publicación atómica sin sobrescritura.")
    renameat2.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    renameat2.restype = ctypes.c_int

    # AT_FDCWD y RENAME_NOREPLACE: el kernel comprueba el destino en la misma
    # operación que renombra, cerrando la carrera entre exists() y rename().
    resultado = renameat2(-100, os.fsencode(origen), -100, os.fsencode(destino), 1)
    if resultado == 0:
        return

    codigo = ctypes.get_errno()
    if codigo == errno.EEXIST:
        raise LoteInvalido("El destino apareció durante el proceso; no se sobrescribe.")
    raise OSError(codigo, os.strerror(codigo), str(destino))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path, help="carpeta nueva para ZIP, CSV validados y manifest.json")
    args = parser.parse_args()
    try:
        target = preparar_lote(args.destino)
    except (LoteInvalido, OSError, subprocess.SubprocessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    manifest = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
    print(f"Lote validado: {target}")
    print(f"Fuente oficial: {manifest['official_url']}")
    print(f"SHA-256 ITER: {manifest['source_sha256']}")
    print(f"Observaciones/localidades/coordenadas: {manifest['outputs'][0]['rows']}/{manifest['locality_count']}/{manifest['outputs'][1]['rows']}")
    print("Validadores ITER y diccionario: OK; sin importación a base de datos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
