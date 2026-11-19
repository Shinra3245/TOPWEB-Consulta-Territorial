"""Pruebas exhaustivas de validación de los esquemas Pydantic del dominio.

Verifica:
1. Localidad: paridad de coordenadas (ambas o ninguna), preservación de clave oficial
   con ceros a la izquierda e id interno entero.
2. Observación: consistencia estado-valor (0 no es faltante; DISPONIBLE exige >= 0;
   SIN_DATO, RESERVADO y NO_APLICA exigen null).
"""

import pytest
from pydantic import ValidationError

from app.schemas.fuente import FuenteRead
from app.schemas.localidad import LocalidadRead
from app.schemas.observacion import EstadoObservacion, ObservacionRead


# ==============================================================================
# Pruebas para LocalidadRead
# ==============================================================================


def test_localidad_valid_with_coordinates() -> None:
    """Una localidad con coordenadas completas y válidas debe validarse correctamente."""
    loc = LocalidadRead(
        id=1,
        clave_oficial="110070001",
        nombre="Celaya",
        municipio="Celaya",
        latitud=20.523,
        longitud=-100.815,
    )
    assert loc.id == 1
    assert loc.clave_oficial == "110070001"
    assert loc.nombre == "Celaya"
    assert loc.latitud == 20.523
    assert loc.longitud == -100.815


def test_localidad_valid_with_null_coordinates() -> None:
    """Una localidad sin coordenadas debe permitir latitud=None y longitud=None."""
    loc = LocalidadRead(
        id=2,
        clave_oficial="110070020",
        nombre="Localidad Rural Sin Punto",
        municipio="Celaya",
        latitud=None,
        longitud=None,
    )
    assert loc.id == 2
    assert loc.latitud is None
    assert loc.longitud is None


def test_localidad_preserves_clave_oficial_leading_zeros() -> None:
    """La clave oficial debe conservarse como cadena preservando ceros iniciales."""
    loc = LocalidadRead(
        id=10,
        clave_oficial="000123456",
        nombre="Localidad Código Con Cero",
        municipio="Celaya",
        latitud=None,
        longitud=None,
    )
    assert isinstance(loc.clave_oficial, str)
    assert loc.clave_oficial == "000123456"
    assert loc.clave_oficial.startswith("000")


def test_localidad_rejects_single_null_coordinate() -> None:
    """No se permite especificar solo latitud o solo longitud (regla de paridad)."""
    with pytest.raises(ValidationError, match="ambas presentes o ambas nulas"):
        LocalidadRead(
            id=3,
            clave_oficial="110070003",
            nombre="Error Latitud Solitaria",
            municipio="Celaya",
            latitud=20.5,
            longitud=None,
        )

    with pytest.raises(ValidationError, match="ambas presentes o ambas nulas"):
        LocalidadRead(
            id=4,
            clave_oficial="110070004",
            nombre="Error Longitud Solitaria",
            municipio="Celaya",
            latitud=None,
            longitud=-100.8,
        )


def test_localidad_rejects_out_of_range_coordinates() -> None:
    """Coordenadas fuera de los límites geográficos (-90 a 90, -180 a 180) deben fallar."""
    with pytest.raises(ValidationError, match="Latitud fuera de rango"):
        LocalidadRead(
            id=5,
            clave_oficial="110070005",
            nombre="Latitud Imposible",
            municipio="Celaya",
            latitud=95.123,
            longitud=-100.815,
        )

    with pytest.raises(ValidationError, match="Longitud fuera de rango"):
        LocalidadRead(
            id=6,
            clave_oficial="110070006",
            nombre="Longitud Imposible",
            municipio="Celaya",
            latitud=20.523,
            longitud=-185.0,
        )


def test_localidad_rejects_invalid_id() -> None:
    """El ID interno debe ser un entero positivo mayor a cero."""
    with pytest.raises(ValidationError):
        LocalidadRead(
            id=0,
            clave_oficial="110070001",
            nombre="ID Cero",
            municipio="Celaya",
            latitud=None,
            longitud=None,
        )


# ==============================================================================
# Pruebas para ObservacionRead
# ==============================================================================


def test_observacion_disponible_positive_value() -> None:
    """Una observación DISPONIBLE con valor positivo debe ser válida."""
    obs = ObservacionRead(
        indicador="POBTOT",
        unidad="Personas",
        periodo=2020,
        valor=465642,
        estado=EstadoObservacion.DISPONIBLE,
        fuente="INEGI_ITER_2020",
    )
    assert obs.valor == 465642
    assert obs.estado == EstadoObservacion.DISPONIBLE


def test_observacion_disponible_zero_value() -> None:
    """Una observación DISPONIBLE con valor 0 es válida (cero no es faltante)."""
    obs = ObservacionRead(
        indicador="VPH_C_ELEC",
        unidad="Viviendas",
        periodo=2020,
        valor=0,
        estado=EstadoObservacion.DISPONIBLE,
        fuente="INEGI_ITER_2020",
    )
    assert obs.valor == 0
    assert obs.estado == EstadoObservacion.DISPONIBLE


def test_observacion_disponible_rejects_null_value() -> None:
    """Una observación DISPONIBLE no puede tener valor nulo."""
    with pytest.raises(ValidationError, match="exige un valor numérico entero no negativo"):
        ObservacionRead(
            indicador="POBTOT",
            unidad="Personas",
            periodo=2020,
            valor=None,
            estado=EstadoObservacion.DISPONIBLE,
            fuente="INEGI_ITER_2020",
        )


def test_observacion_disponible_rejects_negative_value() -> None:
    """Una observación DISPONIBLE no puede tener valor negativo."""
    with pytest.raises(ValidationError, match="no puede ser negativo"):
        ObservacionRead(
            indicador="POBTOT",
            unidad="Personas",
            periodo=2020,
            valor=-10,
            estado=EstadoObservacion.DISPONIBLE,
            fuente="INEGI_ITER_2020",
        )


def test_observacion_sin_dato_requires_null() -> None:
    """El estado SIN_DATO exige valor nulo."""
    obs = ObservacionRead(
        indicador="VIVPAR_HAB",
        unidad="Viviendas",
        periodo=2020,
        valor=None,
        estado=EstadoObservacion.SIN_DATO,
        fuente="INEGI_ITER_2020",
    )
    assert obs.valor is None
    assert obs.estado == EstadoObservacion.SIN_DATO

    # Si se envía un valor numérico (incluso cero), debe fallar
    with pytest.raises(ValidationError, match="exige valor nulo"):
        ObservacionRead(
            indicador="VIVPAR_HAB",
            unidad="Viviendas",
            periodo=2020,
            valor=0,
            estado=EstadoObservacion.SIN_DATO,
            fuente="INEGI_ITER_2020",
        )


def test_observacion_reservado_requires_null() -> None:
    """El estado RESERVADO exige valor nulo."""
    obs = ObservacionRead(
        indicador="POBTOT",
        unidad="Personas",
        periodo=2020,
        valor=None,
        estado=EstadoObservacion.RESERVADO,
        fuente="INEGI_ITER_2020",
    )
    assert obs.valor is None

    with pytest.raises(ValidationError, match="exige valor nulo"):
        ObservacionRead(
            indicador="POBTOT",
            unidad="Personas",
            periodo=2020,
            valor=15,
            estado=EstadoObservacion.RESERVADO,
            fuente="INEGI_ITER_2020",
        )


def test_observacion_no_aplica_requires_null() -> None:
    """El estado NO_APLICA exige valor nulo."""
    obs = ObservacionRead(
        indicador="VPH_C_ELEC",
        unidad="Viviendas",
        periodo=2020,
        valor=None,
        estado=EstadoObservacion.NO_APLICA,
        fuente="INEGI_ITER_2020",
    )
    assert obs.valor is None

    with pytest.raises(ValidationError, match="exige valor nulo"):
        ObservacionRead(
            indicador="VPH_C_ELEC",
            unidad="Viviendas",
            periodo=2020,
            valor=1,
            estado=EstadoObservacion.NO_APLICA,
            fuente="INEGI_ITER_2020",
        )


def test_observacion_invalid_estado_string() -> None:
    """Un estado no contemplado en el enumerador debe ser rechazado."""
    with pytest.raises(ValidationError):
        ObservacionRead(
            indicador="POBTOT",
            unidad="Personas",
            periodo=2020,
            valor=100,
            estado="ESTADO_INEXISTENTE",  # type: ignore[arg-type]
            fuente="INEGI_ITER_2020",
        )


# ==============================================================================
# Pruebas para FuenteRead
# ==============================================================================


def test_fuente_read_valid() -> None:
    """Verifica que el esquema de fuente se instancie con los campos requeridos."""
    fuente = FuenteRead(
        codigo="INEGI_ITER_2020",
        institucion="INEGI",
        titulo="Censo de Población y Vivienda 2020",
        enlace="https://www.inegi.org.mx/programas/ccpv/2020/",
        edicion="2020",
        fecha_consulta="2026-11-18",
    )
    assert fuente.codigo == "INEGI_ITER_2020"
    assert fuente.institucion == "INEGI"
