from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import tempfile
import urllib.error
import unittest
import warnings
import zipfile
from pathlib import Path
from urllib.request import Request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/datos"))

import descargar_iter as command  # noqa: E402


def zip_fixture(extra: tuple[str, bytes] | None = None) -> bytes:
    files = {
        "x/conjunto_de_datos_iter_11CSV20.csv": b"ENTIDAD,MUN,LOC\n11,007,001\n",
        "x/diccionario_datos_iter_11CSV20.csv": b"diccionario ficticio\n",
        "x/metadatos_iter_11_cpv2020.txt": b"metadatos ficticios\n",
    }
    if extra:
        files[extra[0]] = extra[1]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return buffer.getvalue()


class FakeResponse:
    def __init__(
        self,
        data: bytes,
        content_type: str = "application/zip",
        url: str = command.URL_OFICIAL,
        content_length: str | None = None,
    ):
        self.data = io.BytesIO(data)
        self.status = 200
        self.headers = {"Content-Type": content_type}
        if content_length is not None:
            self.headers["Content-Length"] = content_length
        else:
            self.headers["Content-Length"] = str(len(data))
        self.url = url

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None

    def geturl(self):
        return self.url

    def read(self, size: int = -1):
        return self.data.read(size)


def sample_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


class DescargarIterTests(unittest.TestCase):
    def test_request_uses_fixed_official_url_and_rejects_html_soft_404(self):
        data = zip_fixture()
        seen = {}

        def opener(request, timeout):
            seen["url"] = request.full_url
            seen["timeout"] = timeout
            return FakeResponse(data, content_type="text/html")

        with self.assertRaisesRegex(command.LoteInvalido, "Tipo de contenido inesperado"):
            command.descargar(opener)
        self.assertEqual(command.URL_OFICIAL, seen["url"])
        self.assertEqual(30, seen["timeout"])

    def test_redirect_handler_rejects_http_and_external_hosts_before_following(self):
        handler = command.RedireccionINEGI()
        request = Request(command.URL_OFICIAL)
        for unsafe_url in (
            "http://www.inegi.org.mx/datos.zip",
            "https://evil.example/datos.zip",
            "https://inegi.org.mx:8443/datos.zip",
        ):
            with self.subTest(url=unsafe_url), self.assertRaises(command.LoteInvalido):
                handler.redirect_request(request, None, 302, "Found", {}, unsafe_url)

    def test_redirect_handler_allows_only_official_https_hosts(self):
        handler = command.RedireccionINEGI()
        request = Request(command.URL_OFICIAL)
        redirected = handler.redirect_request(
            request, None, 302, "Found", {}, "https://inegi.org.mx/datos.zip"
        )
        self.assertEqual("https://inegi.org.mx/datos.zip", redirected.full_url)

    def test_download_rejects_invalid_or_inconsistent_content_length(self):
        data = zip_fixture()
        for content_length in (
            "", "not-a-number", "+1", "-1", str(len(data) + 1),
            str(command.MAX_DESCARGA + 1),
        ):
            response = FakeResponse(data, content_length=content_length)
            with self.subTest(content_length=content_length), self.assertRaises(command.LoteInvalido):
                command.descargar(lambda *_args, **_kwargs: response)

    def test_download_rejects_body_over_limit_even_with_small_declared_length(self):
        response = FakeResponse(
            b"x" * (command.MAX_DESCARGA + 1), content_length="1"
        )
        with self.assertRaisesRegex(command.LoteInvalido, "supera el límite"):
            command.descargar(lambda *_args, **_kwargs: response)

    def test_download_rejects_final_response_outside_official_https_hosts(self):
        response = FakeResponse(zip_fixture(), url="https://evil.example/datos.zip")
        with self.assertRaisesRegex(command.LoteInvalido, "fuera del dominio"):
            command.descargar(lambda *_args, **_kwargs: response)

    def test_zip_validates_hash_crc_and_expected_members(self):
        data = zip_fixture()
        checked = command.validar_zip(data, hashlib.sha256(data).hexdigest())
        self.assertEqual("x/conjunto_de_datos_iter_11CSV20.csv", checked["members"]["datos"])
        self.assertEqual("x/diccionario_datos_iter_11CSV20.csv", checked["members"]["diccionario"])
        self.assertEqual(hashlib.sha256(data).hexdigest(), checked["sha256"])

    def test_zip_with_changed_hash_is_rejected(self):
        with self.assertRaisesRegex(command.LoteInvalido, "SHA-256 inesperado"):
            command.validar_zip(zip_fixture(), "0" * 64)

    def test_malformed_zip_and_unsafe_path_are_rejected(self):
        with self.assertRaisesRegex(command.LoteInvalido, "no es un ZIP válido"):
            malformed = b"no es zip"
            command.validar_zip(malformed, hashlib.sha256(malformed).hexdigest())
        bad = zip_fixture(("x/../escape.csv", b"contenido ficticio"))
        with self.assertRaisesRegex(command.LoteInvalido, "Ruta insegura"):
            command.validar_zip(bad, hashlib.sha256(bad).hexdigest())

        bad_windows = zip_fixture(("C:\\temp\\escape.csv", b"contenido ficticio"))
        with self.assertRaisesRegex(command.LoteInvalido, "Ruta insegura"):
            command.validar_zip(bad_windows, hashlib.sha256(bad_windows).hexdigest())

    def test_zip_rejects_duplicate_members(self):
        buffer = io.BytesIO()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
                archive.writestr("same.txt", b"uno")
                archive.writestr("same.txt", b"dos")
        data = buffer.getvalue()
        with self.assertRaisesRegex(command.LoteInvalido, "duplicado"):
            command.validar_zip(data, hashlib.sha256(data).hexdigest())

    def test_zip_rejects_encrypted_members_too_many_members_and_high_ratio(self):
        encrypted = zipfile.ZipInfo("private.txt")
        encrypted.flag_bits |= 1
        with self.assertRaisesRegex(command.LoteInvalido, "cifrados"):
            command._validar_limites_zip([encrypted])

        too_many = [zipfile.ZipInfo(f"{index}.txt") for index in range(command.MAX_MIEMBROS + 1)]
        with self.assertRaisesRegex(command.LoteInvalido, "miembros"):
            command._validar_limites_zip(too_many)

        compressed = zipfile.ZipInfo("compressed.txt")
        compressed.file_size = 101
        compressed.compress_size = 1
        with self.assertRaisesRegex(command.LoteInvalido, "compresión"):
            command._validar_limites_zip([compressed])

        expanded = zipfile.ZipInfo("expanded.txt")
        expanded.file_size = command.MAX_EXPANDIDO + 1
        expanded.compress_size = command.MAX_EXPANDIDO + 1
        with self.assertRaisesRegex(command.LoteInvalido, "expandido"):
            command._validar_limites_zip([expanded])

    def test_success_publishes_validated_bundle_and_manifest(self):
        archive = zip_fixture()
        catalog_path = Path(self.temp.name) / "catalogo.csv"
        coords_path = Path(self.temp.name) / "coords.csv"
        observations = [
            {
                "clave_localidad": f"11007{index:04}",
                "nombre_localidad": f"Localidad {index}",
                "indicador": indicator,
                "periodo": "2020",
                "unidad": "persona" if indicator == "POBTOT" else "vivienda",
                "valor": str(index),
                "estado": "DISPONIBLE",
                "fuente": "INEGI_CENSO_2020",
            }
            for index in range(1, 21)
            for indicator in ("POBTOT", "VIVPAR_HAB", "VPH_C_ELEC")
        ]
        coordinates = [
            {
                "clave_localidad": f"11007{index:04}",
                "nombre_localidad": f"Localidad {index}",
                "latitud": "20.0",
                "longitud": "-100.0",
                "fuente": "INEGI_ITER_2020_GUANAJUATO",
            }
            for index in range(1, 21)
        ]
        sample_csv(catalog_path, command.COLUMNAS_OBSERVACIONES, observations)
        sample_csv(coords_path, command.COLUMNAS_COORDENADAS, coordinates)

        def validator(zip_file: Path, catalog: Path, generated_coords: Path):
            self.assertEqual(archive, zip_file.read_bytes())
            self.assertEqual(catalog_path.read_bytes(), catalog.read_bytes())
            generated_coords.write_bytes(coords_path.read_bytes())
            return "fixture validators OK"

        destination = Path(self.temp.name) / "iter-lote"
        response_url = command.URL_OFICIAL + "?token=secreto-temporal#fragmento"
        result = command.preparar_lote(
            destination,
            opener=lambda *_args, **_kwargs: FakeResponse(archive, url=response_url),
            expected_sha256=hashlib.sha256(archive).hexdigest(),
            validator=validator,
            catalogo=catalog_path,
            coordenadas=coords_path,
        )
        manifest = json.loads((result / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(archive, (result / "source" / command.ARCHIVO_ZIP).read_bytes())
        self.assertEqual(60, manifest["outputs"][0]["rows"])
        self.assertEqual(20, manifest["locality_count"])
        self.assertEqual(20, manifest["outputs"][1]["rows"])
        self.assertEqual([], manifest["warnings"])
        self.assertEqual(hashlib.sha256(archive).hexdigest(), manifest["source_sha256"])
        self.assertEqual("x/conjunto_de_datos_iter_11CSV20.csv", manifest["zip_members"]["datos"])
        self.assertNotIn("source_sha256", manifest["zip_members"])
        self.assertEqual("copied_from_versioned_t02", manifest["outputs"][0]["origin"])
        self.assertEqual("derived_from_iter_zip", manifest["outputs"][1]["origin"])
        self.assertIsInstance(manifest["git_dirty"], bool)
        self.assertEqual(command.URL_OFICIAL, manifest["official_url"])
        self.assertNotIn("secreto-temporal", json.dumps(manifest))

    def test_download_error_does_not_expose_query_parameters(self):
        secret_url = "https://www.inegi.org.mx/datos.zip?token=secreto-temporal"

        def failing_opener(*_args, **_kwargs):
            raise urllib.error.URLError(secret_url)

        with self.assertRaises(command.LoteInvalido) as caught:
            command.descargar(failing_opener)
        self.assertNotIn("secreto-temporal", str(caught.exception))

    def test_atomic_publish_never_replaces_destination_that_appeared(self):
        source = Path(self.temp.name) / "stage"
        destination = Path(self.temp.name) / "iter-lote"
        source.mkdir()
        (source / "new.txt").write_text("nuevo", encoding="utf-8")
        destination.mkdir()
        marker = destination / "keep.txt"
        marker.write_text("conservar", encoding="utf-8")

        with self.assertRaisesRegex(command.LoteInvalido, "no se sobrescribe"):
            command._publicar_directorio_sin_reemplazo(source, destination)

        self.assertTrue(source.is_dir())
        self.assertEqual("conservar", marker.read_text(encoding="utf-8"))

    def test_validator_failure_leaves_no_partial_output(self):
        archive = zip_fixture()
        catalog_path = ROOT / "docs/semana-1/catalogo-20-localidades.csv"
        coords_path = ROOT / "docs/semana-1/coordenadas-20-localidades.csv"
        destination = Path(self.temp.name) / "iter-lote"

        def failing_validator(_zip, _catalog, _coords):
            raise command.LoteInvalido("fixture inválido")

        with self.assertRaisesRegex(command.LoteInvalido, "fixture inválido"):
            command.preparar_lote(
                destination,
                opener=lambda *_args, **_kwargs: FakeResponse(archive),
                expected_sha256=hashlib.sha256(archive).hexdigest(),
                validator=failing_validator,
                catalogo=catalog_path,
                coordenadas=coords_path,
            )
        self.assertFalse(destination.exists())
        self.assertEqual([], list(Path(self.temp.name).glob(".iter-lote.partial-*")))

    def test_existing_destination_is_never_overwritten_or_downloaded(self):
        destination = Path(self.temp.name) / "iter-lote"
        destination.mkdir()
        marker = destination / "keep.txt"
        marker.write_text("conservar", encoding="utf-8")

        def unexpected_opener(*_args, **_kwargs):
            self.fail("No debe iniciar una descarga si el destino ya existe")

        with self.assertRaisesRegex(command.LoteInvalido, "ya existe"):
            command.preparar_lote(destination, opener=unexpected_opener)
        self.assertEqual("conservar", marker.read_text(encoding="utf-8"))

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.temp.cleanup()


if __name__ == "__main__":
    unittest.main()
