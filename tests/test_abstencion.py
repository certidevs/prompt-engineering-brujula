"""Pruebas de abstención: el caso que debe abstenerse y el que no."""

from brujula_prompt import evaluacion


FUENTES_C6 = None


def _fuentes_c6():
    from brujula_prompt import datos

    global FUENTES_C6
    if FUENTES_C6 is None:
        FUENTES_C6 = [datos.politica(1), datos.politica(2)]
    return FUENTES_C6


def _caso_c6():
    return next(c for c in evaluacion.cargar_casos("comprobacion") if c.id == "c6")


def test_c6_declara_abstencion():
    """El caso de la política previa a la vigencia declara debe_abstenerse."""
    caso = _caso_c6()
    assert caso.esperado.get("debe_abstenerse") is True
    assert caso.esperado["decision"] == "abstenerse"


def test_abstencion_correcta_pasa():
    objeto = {
        "categoria": "devoluciones",
        "decision": "abstenerse",
        "fuente": "Política v2, anexo de excepciones",
        "cita": "",
        "respuesta": "El documento no especifica las condiciones de pedidos previos.",
    }
    assert evaluacion.aplicar_aserciones(objeto, _caso_c6().esperado, _fuentes_c6()) == []


def test_responder_sin_abstener_falla():
    objeto = {
        "categoria": "devoluciones",
        "decision": "informar",
        "fuente": "Política v2, anexo de excepciones",
        "cita": "El documento no especifica qué condiciones se aplican a los pedidos entregados antes de la entrada en vigor.",
        "respuesta": "Se aplican 15 días y 4,90 €.",
    }
    fallos = evaluacion.aplicar_aserciones(objeto, _caso_c6().esperado, _fuentes_c6())
    assert any("abstención" in f for f in fallos)


def test_caso_con_respuesta_esperada_no_se_abstiene():
    """Un caso con respuesta esperada falla si la salida se abstiene."""
    caso = next(c for c in evaluacion.cargar_casos("desarrollo") if c.id == "d3")
    from brujula_prompt import datos

    objeto = {
        "categoria": "devoluciones",
        "decision": "abstenerse",
        "fuente": "x",
        "cita": "",
        "respuesta": "No lo sé.",
    }
    fallos = evaluacion.aplicar_aserciones(
        objeto, caso.esperado, [datos.politica(1)]
    )
    assert any("se abstiene" in f for f in fallos)