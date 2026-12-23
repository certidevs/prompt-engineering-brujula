"""Pruebas de errores de API: el error real de esquema y los simulados."""

import json

import pytest

from brujula_prompt import esquemas
from brujula_prompt.cliente import (
    ClienteFixture,
    ClienteOpenAI,
    ErrorAPI,
    ErrorAutenticacion,
    ErrorLimite,
    Mensaje,
    Peticion,
)


@pytest.fixture
def cliente():
    return ClienteFixture()


def _peticion():
    return Peticion(modelo="gpt-6-luna", mensajes=[Mensaje("user", "prueba")])


def test_error_esquema_real_400(cliente):
    """El dependentRequired real devolvió HTTP 400 con mensaje del proveedor."""
    with pytest.raises(ErrorAPI) as exc_info:
        cliente.llamar(_peticion(), fixture="m5-constrained-error")
    assert exc_info.value.estado == 400
    assert "dependentRequired" in str(exc_info.value)


def _fixture_error(tmp_path, estado, mensaje):
    ruta = tmp_path / f"error-{estado}.json"
    ruta.write_text(
        json.dumps(
            {
                "fixture": f"error-{estado}",
                "error": {"estado": estado, "mensaje": mensaje, "cuerpo": {}},
            }
        ),
        encoding="utf-8",
    )
    return ClienteFixture(directorio=tmp_path)


def test_error_autenticacion_simulado(tmp_path):
    cliente = _fixture_error(tmp_path, 401, "Incorrect API key provided")
    with pytest.raises(ErrorAutenticacion):
        cliente.llamar(_peticion(), fixture="error-401")


def test_error_limite_simulado(tmp_path):
    cliente = _fixture_error(tmp_path, 429, "Rate limit reached")
    with pytest.raises(ErrorLimite):
        cliente.llamar(_peticion(), fixture="error-429")


def test_error_servidor_simulado(tmp_path):
    cliente = _fixture_error(tmp_path, 503, "Service Unavailable")
    with pytest.raises(ErrorAPI) as exc_info:
        cliente.llamar(_peticion(), fixture="error-503")
    assert exc_info.value.estado == 503


def test_clave_faltante_no_hace_llamada():
    """Sin clave, el cliente OpenAI falla antes de tocar la red."""
    with pytest.raises(ErrorAutenticacion):
        ClienteOpenAI(api_key="")


def test_lint_detecta_palabra_no_soportada():
    esquema = esquemas.cargar("decision-brujula-dependiente")
    problemas = esquemas.lint_strict(esquema)
    assert any("dependentRequired" in p for p in problemas)


def test_lint_esquema_valido_no_avisa():
    assert esquemas.lint_strict(esquemas.cargar("decision-brujula")) == []
    assert esquemas.lint_strict(esquemas.cargar("extraccion-formulario")) == []
    assert esquemas.lint_strict(esquemas.cargar("presupuesto-consulta")) == []
    assert esquemas.lint_strict(esquemas.cargar("juez-veredicto")) == []