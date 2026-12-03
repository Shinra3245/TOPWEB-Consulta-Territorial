"""T18: estructura estática de compose y Dockerfiles (sin Docker): sin secretos, solo loopback, persistencia explícita, pruebas separadas."""
import re
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
C = yaml.safe_load((RAIZ / "compose.yaml").read_text(encoding="utf-8"))
TEXTO = "".join((RAIZ / p).read_text(encoding="utf-8") for p in ("compose.yaml", "docker/backend.Dockerfile", "docker/frontend.Dockerfile", ".env.example"))


def test_sin_contrasenas_ni_tokens_literales_y_clave_obligatoria():
    assert C["services"]["db"]["environment"]["POSTGRES_PASSWORD"] is None  # se hereda del entorno, sin valor ni valor por omisión
    assert "POSTGRES_PASSWORD:?" in (RAIZ / "docker/entrypoint.sh").read_text(encoding="utf-8")
    assert not re.search(r"eyJ[A-Za-z0-9_-]{10,}\.|BEGIN [A-Z ]*PRIVATE KEY|AIza[0-9A-Za-z_-]{20,}", TEXTO)
    assert not re.search("postgres(ql)?:" + "//[^\\s:/]+:(?!\\$\\{)[^\\s@$]+@", TEXTO)  # ninguna URL con contraseña literal
    assert re.search(r"^POSTGRES_PASSWORD=$", (RAIZ / ".env.example").read_text(encoding="utf-8"), re.M)


def test_todos_los_puertos_publicados_son_solo_loopback():
    for nombre, s in C["services"].items():
        for p in s.get("ports", []):
            assert str(p).startswith("127.0.0.1:"), (nombre, p)


def test_persistencia_explicita_y_pruebas_separadas():
    assert "datos_pg" in C["volumes"]
    assert any(v.startswith("datos_pg:") for v in C["services"]["db"]["volumes"])
    pr = C["services"]["db-pruebas"]
    assert pr["profiles"] == ["pruebas"] and "volumes" not in pr and pr["tmpfs"]
    assert pr["environment"]["POSTGRES_DB"] != C["services"]["db"]["environment"]["POSTGRES_DB"]


def test_migracion_y_carga_son_pasos_explicitos_y_la_simulacion_exige_perfil():
    assert C["services"]["migrar"]["profiles"] == ["migrar"] and C["services"]["cargar"]["profiles"] == ["cargar"]
    assert C["services"]["api-simulada"]["profiles"] == ["simulado"]
    assert "alembic" not in str(C["services"]["api"].get("command", "")) and "alembic" not in (RAIZ / "docker/backend.Dockerfile").read_text().split("FROM base AS api")[1]
    assert C["services"]["api"]["build"]["target"] == "api" and C["services"]["api-simulada"]["build"]["target"] == "simulado"
    assert 'TOPWEB_SIMULADO: "1"' in (RAIZ / "compose.yaml").read_text(encoding="utf-8")


def test_dockerfile_usuario_no_root_y_etapa_final_es_la_real():
    d = (RAIZ / "docker/backend.Dockerfile").read_text(encoding="utf-8")
    assert "USER topweb" in d and d.rstrip().splitlines()[-3].startswith("FROM base AS api")
    assert "env/.env" not in d and ".env" not in re.findall(r"COPY .*", d).__str__()


def test_simulacion_aislada_en_base_y_servicio_propios():
    s = C["services"]
    assert s["db-simulada"]["profiles"] == ["simulado"] and s["db-simulada"]["tmpfs"] and "volumes" not in s["db-simulada"] and "ports" not in s["db-simulada"]
    assert s["db-simulada"]["environment"]["POSTGRES_DB"] == "simulada" != s["db"]["environment"]["POSTGRES_DB"]
    sim = s["api-simulada"]
    assert set(sim["depends_on"]) == {"db-simulada"}  # nunca depende de la base real
    assert sim["environment"]["DB_HOST"] == "db-simulada" and sim["environment"]["DB_NOMBRE"] == "simulada"
    assert "db" not in str(sim["environment"].values()).split()
