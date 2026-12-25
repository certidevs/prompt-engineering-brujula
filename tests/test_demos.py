"""Pruebas de las demostraciones: las 13 funcionan sin red ni clave."""

import pytest
from types import SimpleNamespace
import importlib.util
from pathlib import Path

from brujula_prompt import demos
from brujula_prompt import dspy_ejemplos
from brujula_prompt.cliente import ClienteFixture, ClienteOllama, ClienteOpenAI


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

    assert "Fixture local para la forma de la respuesta" in texto
    assert "no ejecuta DSPy ni Ollama" in texto
    assert "comprobación de campos OK" in texto


def test_dspy_intro_con_openai_ejecuta_la_ruta_dspy(monkeypatch):
    cliente = ClienteOpenAI(api_key="clave-de-prueba", modelo="modelo-de-prueba")
    llamadas = []

    def predecir(consulta, documentos, cliente_recibido):
        llamadas.append((consulta, documentos, cliente_recibido))
        return SimpleNamespace(
            categoria="presupuesto" if "seguro ampliado" in consulta else "devoluciones",
            decision="abstenerse" if "seguro ampliado" in consulta else "aceptar",
            fuente="el documento no fija el precio" if "seguro ampliado" in consulta else "política v1",
        )

    monkeypatch.setattr(dspy_ejemplos, "predecir", predecir)
    texto = demos.dspy_introduccion(cliente)

    assert len(llamadas) == 2
    assert llamadas[0][2] is cliente
    assert "seguro ampliado" in llamadas[1][0]
    assert "Ejecución actual con el modelo configurado" in texto
    assert "Fixture histórica" not in texto
    assert "comprobación de dato ausente OK" in texto


def test_compilacion_dspy_pasa_desarrollo_como_valset():
    ruta = Path(__file__).parents[1] / "scripts" / "congelar_dspy.py"
    spec = importlib.util.spec_from_file_location("congelar_dspy", ruta)
    assert spec and spec.loader
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    llamadas = []

    class OptimizadorFalso:
        def compile(
            self, programa, *, trainset, valset, num_trials, minibatch,
            minibatch_size, minibatch_full_eval_steps,
        ):
            llamadas.append((
                programa, trainset, valset, num_trials, minibatch,
                minibatch_size, minibatch_full_eval_steps,
            ))
            return "compilado"

    trainset = ["train"]
    devset = ["dev"]
    resultado = modulo._compilar(OptimizadorFalso(), "programa", trainset, devset)

    assert resultado == "compilado"
    assert llamadas == [("programa", trainset, devset, 4, True, 4, 5)]


def test_metrica_dspy_penaliza_una_fuente_incorrecta():
    ruta = Path(__file__).parents[1] / "scripts" / "congelar_dspy.py"
    spec = importlib.util.spec_from_file_location("congelar_dspy_metrica", ruta)
    assert spec and spec.loader
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    esperado = SimpleNamespace(
        decision="aceptar", categoria="devoluciones", fuente="30 días naturales"
    )
    prediccion = SimpleNamespace(
        decision="aceptar", categoria="devoluciones", fuente="14 días naturales"
    )

    assert modulo._metrica(esperado, prediccion) == pytest.approx(2 / 3)


def test_registro_dspy_recoge_ejemplos_del_predict_directo():
    ruta = Path(__file__).parents[1] / "scripts" / "congelar_dspy.py"
    spec = importlib.util.spec_from_file_location("congelar_dspy_ejemplos", ruta)
    assert spec and spec.loader
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    programa = SimpleNamespace(
        demos=[SimpleNamespace(consulta="¿Puedo devolverlo?", decision="aceptar", categoria="devoluciones")]
    )

    assert modulo._ejemplos_elegidos(programa) == [
        {"consulta": "¿Puedo devolverlo?", "decision": "aceptar", "categoria": "devoluciones"}
    ]


def test_prompt_registry_asocia_commit_local_y_hash_a_cada_respuesta(cliente):
    texto = demos.prompt_registry(cliente)

    assert "v1 (commit " in texto
    assert "v2 (commit " in texto
    assert "sha " in texto
    assert texto.count("origen: fixture histórica; no se llama al modelo") == 2


def test_prompt_registry_local_compara_dos_versiones_en_dos_casos(monkeypatch):
    cliente = ClienteOllama(modelo="qwen3.5:2b-q4_K_M")
    llamadas = []
    respuesta = (
        "Esta respuesta de prueba ocupa más de ochenta caracteres y debe conservarse "
        "de principio a fin; cierre íntegro."
    )

    def llamar(_cliente, peticion, fixture=None):
        llamadas.append(peticion)
        return SimpleNamespace(
            objeto={
                "decision": "informar",
                "cita": "30 días naturales desde la entrega",
                "respuesta": respuesta,
            }
        )

    monkeypatch.setattr(ClienteOllama, "llamar", llamar)
    texto = demos.prompt_registry(cliente)

    assert len(llamadas) == 4
    consultas = [peticion.mensajes[-1].texto for peticion in llamadas]
    assert consultas[0] == (
        "Compré las Botas Aneto en tienda el 10 de enero (entrega el mismo día) "
        "y no las he usado; siguen en su embalaje original. Hoy es 20 de enero. "
        "¿Pueden aceptar la devolución?"
    )
    assert consultas[0] == consultas[1]
    assert consultas[2] == consultas[3]
    assert consultas[0] != consultas[2]
    assert "Caso 1: devolución con datos" in texto
    assert "Caso 2: precio ausente" in texto
    assert texto.count("sha ") == 4
    assert respuesta in " ".join(texto.split())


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
