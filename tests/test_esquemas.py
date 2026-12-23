"""Pruebas del validador local de esquemas y de su lint estricto."""

from brujula_prompt import esquemas


ESQUEMA = esquemas.cargar("decision-brujula")


def _objeto_valido():
    return {
        "categoria": "devoluciones",
        "decision": "aceptar",
        "fuente": "Política v1, apartado 1",
        "cita": "fragmento",
        "respuesta": "Sí.",
    }


def test_objeto_valido_pasa():
    assert esquemas.validar(_objeto_valido(), ESQUEMA) == []


def test_campo_obligatorio_ausente():
    objeto = _objeto_valido()
    del objeto["cita"]
    errores = esquemas.validar(objeto, ESQUEMA)
    assert any("cita" in e for e in errores)


def test_tipo_errado():
    objeto = _objeto_valido()
    objeto["decision"] = 7
    errores = esquemas.validar(objeto, ESQUEMA)
    assert errores  # enum y tipo fallan


def test_valor_fuera_de_enum():
    objeto = _objeto_valido()
    objeto["decision"] = "quizas"
    errores = esquemas.validar(objeto, ESQUEMA)
    assert any("enum" in e for e in errores)


def test_campo_no_previsto():
    objeto = _objeto_valido()
    objeto["extra"] = "x"
    errores = esquemas.validar(objeto, ESQUEMA)
    assert any("additionalProperties" in e for e in errores)


def test_tipo_nulable():
    esquema = {
        "type": "object",
        "properties": {"valor": {"type": ["string", "null"]}},
        "required": ["valor"],
        "additionalProperties": False,
    }
    assert esquemas.validar({"valor": None}, esquema) == []
    assert esquemas.validar({"valor": 3}, esquema) != []


def test_lint_exige_campos_en_required():
    esquema = {
        "type": "object",
        "properties": {"a": {"type": "string"}, "b": {"type": "string"}},
        "required": ["a"],
        "additionalProperties": False,
    }
    problemas = esquemas.lint_strict(esquema)
    assert any("$.b" in p for p in problemas)