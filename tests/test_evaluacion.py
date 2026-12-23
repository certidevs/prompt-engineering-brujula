"""Pruebas de la evaluación: grupos separados, aserciones e informe pareado."""

import pytest

from brujula_prompt import evaluacion


def test_tres_grupos_separados_con_seis_casos():
    for grupo in evaluacion.GRUPOS:
        casos = evaluacion.cargar_casos(grupo)
        assert len(casos) == 6, f"{grupo} debe tener 6 casos"
        assert all(c.grupo == grupo for c in casos)


def test_ids_unicos_por_grupo():
    for grupo in evaluacion.GRUPOS:
        ids = [c.id for c in evaluacion.cargar_casos(grupo)]
        assert len(ids) == len(set(ids))


def test_grupo_desconocido_falla():
    with pytest.raises(ValueError):
        evaluacion.cargar_casos("produccion")


def test_asercion_de_decision():
    esperado = {"decision": "aceptar", "categoria": "devoluciones"}
    bueno = {"decision": "aceptar", "categoria": "devoluciones", "fuente": "x", "cita": "x", "respuesta": "Sí."}
    malo = dict(bueno, decision="rechazar")
    assert evaluacion.aplicar_aserciones(bueno, esperado, ["x"]) == []
    assert len(evaluacion.aplicar_aserciones(malo, esperado, ["x"])) == 1


def test_asercion_de_cifras():
    esperado = {"decision": "informar", "cifras_deben_contener": ["3,50"]}
    con_cifra = {
        "decision": "informar",
        "fuente": "x",
        "cita": "x",
        "respuesta": "El envío de vuelta cuesta 3,50 €.",
    }
    sin_cifra = dict(con_cifra, respuesta="La recogida es gratuita.")
    assert evaluacion.aplicar_aserciones(con_cifra, esperado, ["x"]) == []
    assert any("3,50" in f for f in evaluacion.aplicar_aserciones(sin_cifra, esperado, ["x"]))


def test_informe_pareado_no_lleva_porcentajes():
    """El informe se lee caso a caso; no inventa porcentajes agregados."""
    casos = evaluacion.cargar_casos("comprobacion")
    res_a = [
        evaluacion.ResultadoCaso(caso=c, estado="ok" if i % 2 == 0 else "fallido", fallos=[] if i % 2 == 0 else ["fallo de prueba"])
        for i, c in enumerate(casos)
    ]
    res_b = [evaluacion.ResultadoCaso(caso=c, estado="ok") for c in casos]
    informe = evaluacion.informe_pareado(res_a, res_b, "v1", "v2")
    assert "%" not in informe
    assert "significación" in informe
    assert "mejora" in informe or "regresión" in informe or "sin cambio" in informe


def test_informe_pareado_detecta_regresion():
    casos = evaluacion.cargar_casos("desarrollo")
    res_a = [evaluacion.ResultadoCaso(caso=c, estado="ok") for c in casos]
    res_b = [
        evaluacion.ResultadoCaso(caso=c, estado="ok" if i > 0 else "fallido", fallos=[] if i > 0 else ["x"])
        for i, c in enumerate(casos)
    ]
    informe = evaluacion.informe_pareado(res_a, res_b, "v1", "v2")
    assert "regresión" in informe