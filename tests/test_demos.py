"""Pruebas de las demostraciones: las 13 funcionan sin red ni clave."""

import pytest
from types import SimpleNamespace
import importlib.util
from pathlib import Path

from brujula_prompt import demos
from brujula_prompt import dspy_ejemplos
from brujula_prompt.cliente import ClienteFixture, ClienteOpenAI


@pytest.fixture
def cliente():
    return ClienteFixture()


@pytest.mark.parametrize("subcomando,leccion,funcion", demos.DEMOSTRACIONES)
def test_demo_offline(subcomando, leccion, funcion, cliente):
    """Cada lección produce salida sin red ni clave."""
    texto = funcion(cliente)
    assert texto.strip()
    assert len(texto.splitlines()) >= 3
    for linea in texto.splitlines():
        assert len(linea) <= 100, f"línea de más de 100 columnas: {linea!r}"


def test_trece_lecciones_un_subcomando_cada_una():
    assert len(demos.DEMOSTRACIONES) == 13
    nombres = [d[0] for d in demos.DEMOSTRACIONES]
    assert len(set(nombres)) == 13
    lecciones = [d[1] for d in demos.DEMOSTRACIONES]
    assert all(l.startswith("tutorial-prompt-engineering-") for l in lecciones)


def test_demo_completa_offline(cliente):
    texto = demos.demo_completa(cliente)
    assert "Fin de la demostración" in texto
    assert "ClienteFixture" in texto


def test_dspy_intro_identifica_la_respuesta_congelada_como_fixture(cliente):
    texto = demos.dspy_introduccion(cliente)

    assert "fixture histórica" in texto.lower()
    assert "respuesta real" not in texto.lower()
    assert "prueba local OK" in texto


def test_dspy_intro_con_openai_ejecuta_la_ruta_dspy(monkeypatch):
    cliente = ClienteOpenAI(api_key="clave-de-prueba", modelo="modelo-de-prueba")
    llamadas = []

    def predecir(consulta, documentos, cliente_recibido):
        llamadas.append((consulta, documentos, cliente_recibido))
        return SimpleNamespace(
            categoria="devoluciones", decision="aceptar", fuente="política v1"
        )

    monkeypatch.setattr(dspy_ejemplos, "predecir", predecir)
    texto = demos.dspy_introduccion(cliente)

    assert len(llamadas) == 1
    assert llamadas[0][2] is cliente
    assert "Respuesta actual de DSPy" in texto
    assert "Fixture histórica" not in texto
    assert "prueba local OK" in texto


def test_compilacion_dspy_pasa_desarrollo_como_valset():
    ruta = Path(__file__).parents[1] / "scripts" / "congelar_dspy.py"
    spec = importlib.util.spec_from_file_location("congelar_dspy", ruta)
    assert spec and spec.loader
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    llamadas = []

    class OptimizadorFalso:
        def compile(self, programa, *, trainset, valset, minibatch):
            llamadas.append((programa, trainset, valset, minibatch))
            return "compilado"

    trainset = ["train"]
    devset = ["dev"]
    resultado = modulo._compilar(OptimizadorFalso(), "programa", trainset, devset)

    assert resultado == "compilado"
    assert llamadas == [("programa", trainset, devset, False)]


def test_prompt_registry_asocia_commit_local_y_hash_a_cada_respuesta(cliente):
    texto = demos.prompt_registry(cliente)

    assert "v1 (commit " in texto
    assert "v2 (commit " in texto
    assert "sha " in texto
    assert texto.count("origen: respuesta de fixture histórica; no se llama a la API") == 2


def test_plan_fixtures_cubre_las_demos():
    """Cada fixture que piden las demos está en el plan de congelación."""
    nombres_plan = {nombre for nombre, _ in demos.plan_fixtures()}
    esperados = {
        "m5-generacion-json",
        "m5-presupuesto-valido",
        "m5-presupuesto-sin-respaldo",
        "m5-constrained-error",
        "m5-extraccion",
        "m5-cache-consulta-1",
        "m5-cache-consulta-2",
        "m5-incompleta",
        "m5-rechazo",
    }
    for grupo in ("desarrollo", "comprobacion", "prueba"):
        for version in ("v1", "v2"):
            for caso_id in ("d1", "d2", "d3", "d4", "d5", "d6", "c1", "c2", "c3", "c4", "c5", "c6", "p1", "p2", "p3", "p4", "p5", "p6"):
                if caso_id[0] == grupo[0]:
                    esperados.add(f"m8-{grupo}-{caso_id}-{version}")
    for ejemplo_id in ("j1", "j2", "j3", "j4", "j5", "j6"):
        esperados.add(f"m8-juez-{ejemplo_id}")
        esperados.add(f"m8-juez-{ejemplo_id}-material")
    for grupo in ("desarrollo", "prueba"):
        for version in demos.VARIANTES:
            for n in range(1, 7):
                esperados.add(f"m8-{grupo}-{grupo[0]}{n}-{version}")
    faltan = esperados - nombres_plan
    assert not faltan, f"fixtures fuera del plan: {faltan}"

class _ClienteEspia(ClienteFixture):
    def __init__(self):
        super().__init__()
        self.peticiones = {}

    def llamar(self, peticion, fixture=None):
        self.peticiones[fixture] = peticion
        return super().llamar(peticion, fixture=fixture)


def test_los_estados_limite_llevan_la_peticion_que_los_provoca():
    """Con la API real, una petición de prueba no produciría ni corte ni rechazo."""
    espia = _ClienteEspia()
    demos.generacion_json(espia)
    assert espia.peticiones["m5-incompleta"].max_output_tokens == 64
    assert len(espia.peticiones["m5-rechazo"].mensajes[-1].texto) > len("prueba")


def test_la_salida_restringida_hace_tambien_la_llamada_compatible():
    espia = _ClienteEspia()
    texto = demos.constrained_output(espia)
    assert list(espia.peticiones) == ["m5-generacion-json", "m5-constrained-error"]
    assert "estado completed" in texto
