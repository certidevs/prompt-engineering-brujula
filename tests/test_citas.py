"""Pruebas de citas: fragmentos reales pasan, inventados no."""

from brujula_prompt import datos, negocio


def _politica_v1():
    return datos.politica(1)


def test_fragmento_real_pasa():
    cita = "Las devoluciones en tienda física y por mensajería son gratuitas para todos los pedidos superiores a 40 €."
    assert negocio.regla_cita_respalda(cita, [_politica_v1()]) is True


def test_cita_inventada_falla():
    cita = "Los pedidos superiores a 100 € se devuelven gratis sin revisión alguna."
    assert negocio.regla_cita_respalda(cita, [_politica_v1()]) is False


def test_cita_vacia_falla():
    assert negocio.regla_cita_respalda("", [_politica_v1()]) is False
    assert negocio.regla_cita_respalda("   ", [_politica_v1()]) is False


def test_fragmentos_entre_comillas_latinas():
    cita = "«14.400 € + IVA» y «15.800 € + IVA»"
    fuentes = [datos.presupuesto("norte-express"), datos.presupuesto("sierra-cargo")]
    assert negocio.regla_cita_respalda(cita, fuentes) is True


def test_fragmento_inventado_entre_comillas_falla():
    cita = "«14.400 € + IVA» y «9.999 € + IVA»"
    fuentes = [datos.presupuesto("norte-express"), datos.presupuesto("sierra-cargo")]
    assert negocio.regla_cita_respalda(cita, fuentes) is False


def test_cita_pegada_con_omitidas():
    v1 = _politica_v1()
    cita = (
        "Los clientes pueden devolver cualquier producto de montaña [...] "
        "El importe se abona en el mismo medio de pago en un plazo máximo de 7 días laborables."
    )
    assert negocio.regla_cita_respalda(cita, [v1]) is True


def test_cita_inventada_entre_frases_reales_falla():
    v1 = _politica_v1()
    cita = (
        "Los clientes pueden devolver cualquier producto de montaña "
        "y el reembolso sale en 60 días naturales."
    )
    assert negocio.regla_cita_respalda(cita, [v1]) is False