"""Regresión de integridad encontrada al revisar la base asistida."""
import pytest
from pydantic import ValidationError
from app.schemas.localidad import LocalidadRead
from app.schemas.observacion import ObservacionRead

@pytest.mark.parametrize("clave", ["123", "11007000X", "1100700010"])
def test_cvegeo_exactamente_nueve_digitos(clave):
    with pytest.raises(ValidationError):
        LocalidadRead(id=1, clave_oficial=clave, nombre="Fixture", municipio="Celaya")

@pytest.mark.parametrize("valor", [True, "12", 12.0])
def test_conteo_no_coacciona_tipos(valor):
    with pytest.raises(ValidationError):
        ObservacionRead(indicador="POBTOT", unidad="Personas", periodo=2020,
                        valor=valor, estado="DISPONIBLE", fuente="FIXTURE")
