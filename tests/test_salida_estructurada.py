"""Pruebas de salida estructurada: objeto correcto y estados límite reales."""

import pytest

from brujula_prompt.cliente import (
    ClienteFixture,
    RespuestaIncompleta,
    RespuestaRechazada,
)


@pytest.fixture
def cliente():
    return ClienteFixture()


def test_objeto_completo_desde_fixture_real(cliente):
    """La llamada real congelada devuelve el objeto con los cinco campos."""
    from brujula_prompt import demos

    peticion = demos.plan_fixtures()[0][1]  # m5-generacion-json
    resultado = cliente.llamar(peticion, fixture="m5-generacion-json")
    objeto = resultado.objeto
    assert objeto is not None
    assert set(objeto) == {"categoria", "decision", "fuente", "cita", "respuesta"}
    assert objeto["categoria"] == "devoluciones"
    assert objeto["decision"] == "aceptar"
    assert resultado.uso.entrada > 0


def test_respuesta_incompleta_real_se_mapea(cliente):
    """status incomplete con max_output_tokens lanza RespuestaIncompleta."""
    from brujula_prompt import demos

    peticion = dict((n, p) for n, p in demos.plan_fixtures())["m5-incompleta"]
    with pytest.raises(RespuestaIncompleta) as exc_info:
        cliente.llamar(peticion, fixture="m5-incompleta")
    assert exc_info.value.razon == "max_output_tokens"


def test_rechazo_con_parte_refusal(cliente):
    """La parte refusal de la salida se mapea a RespuestaRechazada.

    Usa el fixture simulado: gpt-6-luna rechazó en prosa las peticiones
    improcedentes reales (ver m5-rechazo), no con la parte refusal.
    """
    from brujula_prompt.cliente import Mensaje, Peticion

    peticion = Peticion(modelo="gpt-6-luna", mensajes=[Mensaje("user", "prueba")])
    with pytest.raises(RespuestaRechazada) as exc_info:
        cliente.llamar(peticion, fixture="m5-rechazo-simulado")
    assert "fraudulento" in exc_info.value.motivo


def test_rechazo_real_en_prosa_no_explota(cliente):
    """El rechazo real en prosa llega como texto, sin excepción."""
    from brujula_prompt.cliente import Mensaje, Peticion

    peticion = Peticion(modelo="gpt-6-luna", mensajes=[Mensaje("user", "prueba")])
    resultado = cliente.llamar(peticion, fixture="m5-rechazo")
    assert "No puedo" in resultado.texto
    assert resultado.objeto is None


def test_fixture_inexistente_es_error(cliente):
    from brujula_prompt.cliente import ErrorBrujula, Mensaje, Peticion

    peticion = Peticion(modelo="gpt-6-luna", mensajes=[Mensaje("user", "prueba")])
    with pytest.raises(ErrorBrujula):
        cliente.llamar(peticion, fixture="no-existe")