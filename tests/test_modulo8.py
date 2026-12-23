"""Pruebas de lo que usa el módulo 8: comprobaciones, ejecuciones guardadas y comparación."""

import difflib
import json

import pytest

from brujula_prompt import demos, ejecuciones, evaluacion, negocio, prompts
from brujula_prompt.cli import main
from brujula_prompt.cliente import ClienteFixture, ErrorBrujula

FUENTE = ["Plazo: devolver en 30 días naturales desde la entrega.\nEl artículo debe estar sin usar."]


@pytest.mark.parametrize("cita", [
    "devolver en 30 días naturales desde la entrega. / El artículo debe estar sin usar.",
    "devolver en 30 días naturales desde la entrega.; El artículo debe estar sin usar.",
])
def test_cita_con_dos_fragmentos_literales_unidos(cita):
    assert negocio.regla_cita_respalda(cita, FUENTE)


def test_cita_con_un_fragmento_inventado_sigue_fallando():
    cita = "El artículo debe estar sin usar. / Se admite cualquier devolución."
    assert not negocio.regla_cita_respalda(cita, FUENTE)


def test_comprobaciones_distinguen_no_aplica_de_falla():
    objeto = {"decision": "rechazar", "categoria": "devoluciones", "cita": "", "respuesta": "No."}
    res = evaluacion.comprobaciones(objeto, {"decision": "aceptar", "categoria": "devoluciones"}, FUENTE)
    assert res["decisión"] and res["categoría"] == [] and res["fuente"] is None and res["cifras"] is None


def test_una_ejecucion_guardada_se_relee_igual_y_sin_llamar(tmp_path):
    ruta = tmp_path / "ejecuciones" / "m.json"
    grabador = ejecuciones.ClienteGrabador(ClienteFixture(), ruta)
    primera = demos.metricas_calidad(grabador)
    assert len(json.loads(ruta.read_text(encoding="utf-8"))["llamadas"]) == 12
    releida = ejecuciones.ClienteEjecucion(ruta)
    assert demos.metricas_calidad(releida) == primera
    with pytest.raises(ErrorBrujula, match="no contiene"):
        demos.ab_testing(releida)  # las respuestas de v2 no están en esa ejecución


def test_benchmark_lee_las_repeticiones_guardadas(tmp_path):
    ruta = tmp_path / "b.json"
    original = ClienteFixture()

    class Repite:
        def llamar(self, peticion, fixture):
            return original.llamar(peticion, fixture.removesuffix("-r2"))

    demos.benchmarking(ejecuciones.ClienteGrabador(Repite(), ruta), repeticiones=2)
    texto = demos.benchmarking(ejecuciones.ClienteEjecucion(ruta))
    assert "2/2" in texto and "12 llamadas" in texto


def test_cli_desde_un_fichero_que_no_existe_da_error_claro(tmp_path, capsys):
    assert main(["metricas-calidad", "--desde", str(tmp_path / "no.json")]) == 1
    assert "--guardar" in capsys.readouterr().err


@pytest.mark.parametrize("variante", demos.VARIANTES)
def test_cada_variante_cambia_una_sola_cosa_de_v1(variante):
    v1 = prompts.cargar("decision-v1").splitlines()
    otra = prompts.cargar(f"decision-{variante}").splitlines()
    cambios = [op for op in difflib.SequenceMatcher(None, v1, otra).get_opcodes() if op[0] != "equal"]
    assert len(cambios) == 1


def _resultados(fallan: set[str]):
    return {g: [evaluacion.ResultadoCaso(c, "fallido" if c.id in fallan else "ok")
                for c in evaluacion.cargar_casos(g)] for g in ("desarrollo", "prueba")}


@pytest.mark.parametrize("antes,despues,esperado", [
    ({"d1"}, set(), "CONSERVAR"),
    ({"d1"}, {"p1"}, "DESCARTAR"),
    (set(), {"d2"}, "DESCARTAR"),
    (set(), set(), "SIN MEJORA"),
])
def test_decision_sobre_un_cambio(antes, despues, esperado):
    assert demos.decidir(_resultados(antes), _resultados(despues)) == esperado


def test_informe_de_promptfoo_se_juzga_con_las_comprobaciones(tmp_path):
    bueno = {"decision": "informar", "categoria": "devoluciones", "fuente": "Política", "respuesta": "30 y 7 días.",
             "cita": "en un plazo de 30 días naturales desde la fecha de entrega."}
    filas = [
        {"promptIdx": 1, "testCase": {"description": "c5 — plazo"}, "response": {"output": "no es JSON"}},
        {"promptIdx": 0, "testCase": {"description": "c5 — plazo"}, "response": {"output": json.dumps(bueno)}},
    ]
    ruta = tmp_path / "ab.json"
    ruta.write_text(json.dumps({"results": {"results": filas}}), encoding="utf-8")
    a, b = demos.resultados_promptfoo(str(ruta))
    assert a[0].estado == "ok" and b[0].estado == "esquema"
    assert "REGRESIÓN" in demos.ab_testing(None, promptfoo=str(ruta))


def test_el_juez_b_recibe_lo_mismo_que_el_asistente():
    j1 = demos._etiquetas_juez()[0]
    _, a = demos._peticion_juez(j1, mismo_material=False)
    _, b = demos._peticion_juez(j1, mismo_material=True)
    assert "Datos del pedido" not in a.mensajes[1].texto and "(Versión 2)" in a.mensajes[0].texto
    assert "Datos del pedido 50901" in b.mensajes[1].texto and "(Versión 2)" not in b.mensajes[0].texto


def test_los_titulos_no_se_cortan():
    assert "…" not in demos._salida([demos._titulo("Métricas")])
