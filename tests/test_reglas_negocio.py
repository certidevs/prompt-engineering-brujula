"""Pruebas de reglas de negocio: cifras con respaldo y campos ausentes."""

import pytest

from brujula_prompt import datos, negocio, esquemas
from brujula_prompt.cliente import ClienteFixture, ReglaNegocioIncumplida


def test_numeros_normalizados():
    assert negocio.numeros_en("14.400 € + IVA") == {14400.0}
    assert negocio.numeros_en("cuesta 3,50 €") == {3.5}
    assert negocio.numeros_en("129.9 euros") == {129.9}


def test_cifra_con_respaldo_pasa():
    documento = datos.presupuesto("norte-express")
    objeto = {"proveedor": "norte-express", "cuota_anual_euros": 14400, "implantacion_euros": 600}
    assert negocio.reglas_presupuesto(objeto, documento) == []


def test_cifra_sin_respaldo_falla():
    documento = datos.presupuesto("norte-express")
    objeto = {"proveedor": "norte-express", "cuota_anual_euros": 9999, "implantacion_euros": 600}
    reglas = negocio.reglas_presupuesto(objeto, documento)
    assert len(reglas) == 1
    assert "9999" in reglas[0]


def test_campo_null_no_se_comprueba():
    documento = datos.presupuesto("norte-express")
    objeto = {"cuota_anual_euros": None, "implantacion_euros": None}
    assert negocio.reglas_presupuesto(objeto, documento) == []


def test_validar_o_fallar_lanza():
    with pytest.raises(ReglaNegocioIncumplida) as exc_info:
        negocio.validar_o_fallar(["regla 1", "regla 2"])
    assert len(exc_info.value.reglas) == 2


def test_decision_aceptar_sin_cita_falla():
    fuentes = [datos.politica(1)]
    objeto = {
        "categoria": "devoluciones",
        "decision": "aceptar",
        "fuente": "x",
        "cita": "",
        "respuesta": "Sí, puede devolverla.",
    }
    reglas = negocio.reglas_decision(objeto, fuentes)
    assert any("cita" in r for r in reglas)


def test_decision_informar_sin_cita_no_falla():
    fuentes = [datos.politica(1)]
    objeto = {
        "categoria": "devoluciones",
        "decision": "informar",
        "fuente": "x",
        "cita": "",
        "respuesta": "El plazo es de 30 días naturales.",
    }
    assert negocio.reglas_decision(objeto, fuentes) == []


def test_cifra_sin_respaldo_en_respuesta_falla():
    fuentes = [datos.politica(1)]
    objeto = {
        "categoria": "devoluciones",
        "decision": "informar",
        "fuente": "x",
        "cita": "",
        "respuesta": "La recogida cuesta 9,90 €.",
    }
    reglas = negocio.reglas_decision(objeto, fuentes)
    assert any("sin respaldo" in r for r in reglas)


def test_extraccion_campo_ausente_no_nulo_falla():
    """La extracción real dejó 'no consta' como string; la regla lo exige null."""
    cliente = ClienteFixture()
    from brujula_prompt.cliente import Mensaje, Peticion

    peticion = Peticion(
        modelo="gpt-6-luna",
        mensajes=[Mensaje("user", "prueba")],
        formato={"nombre": "extraccion-formulario", "esquema": esquemas.cargar("extraccion-formulario")},
    )
    resultado = cliente.llamar(peticion, fixture="m5-extraccion")
    formulario = (
        "Formulario de incidencia · Brújula\n"
        "Cliente: Diego Marín\n"
        "Producto: Botas Aneto\n"
        "Fecha de entrega: no consta en el formulario\n"
        "Importe: 129,90 euros\n"
    )
    reglas = negocio.reglas_extraccion(resultado.objeto, formulario)
    assert any("fecha_entrega" in r and "null" in r for r in reglas)


def test_extraccion_con_null_correcto_pasa():
    documento = "Cliente: Ana\nProducto: Frontal Alba\nFecha: 2026-01-01\nImporte: 42.9 euros"
    objeto = {
        "cliente": {"valor": "Ana", "cita": "Cliente: Ana"},
        "producto": {"valor": "Frontal Alba", "cita": "Producto: Frontal Alba"},
        "fecha_entrega": {"valor": None, "cita": None},
        "importe_euros": {"valor": 42.9, "cita": "Importe: 42.9 euros"},
    }
    assert negocio.reglas_extraccion(objeto, documento) == []


def test_extraccion_cita_inventada_falla():
    documento = "Cliente: Ana\nProducto: Frontal Alba"
    objeto = {
        "cliente": {"valor": "Ana", "cita": "Cliente: Beatriz"},
        "producto": {"valor": "Frontal Alba", "cita": "Producto: Frontal Alba"},
    }
    reglas = negocio.reglas_extraccion(objeto, documento)
    assert any("cliente" in r for r in reglas)

def test_total_calculado_en_la_respuesta_falla():
    """Los campos están respaldados, pero el total no está en el documento."""
    documento = datos.presupuesto("norte-express")
    objeto = {
        "proveedor": "norte-express",
        "cuota_anual_euros": 14400,
        "implantacion_euros": 600,
        "respuesta": "El primer año serían 15.000 € más IVA.",
    }
    reglas = negocio.reglas_presupuesto(objeto, documento)
    assert reglas == ["respuesta: cifras sin respaldo en el documento: 15000"]


def test_extraccion_cita_literal_que_no_contiene_el_valor_falla():
    documento = "Cliente: Ana\nImporte: 129,90 euros"
    objeto = {
        "cliente": {"valor": "Beatriz", "cita": "Cliente: Ana"},
        "importe_euros": {"valor": 199.9, "cita": "Importe: 129,90 euros"},
    }
    reglas = negocio.reglas_extraccion(objeto, documento)
    assert [r.split(":")[0] for r in reglas] == ["campo 'cliente'", "campo 'importe_euros'"]
