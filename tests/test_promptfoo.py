"""Pruebas de la configuración de Promptfoo: sin divergencias con el repo."""

import json
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def config():
    return yaml.safe_load((RAIZ / "promptfoo.yaml").read_text(encoding="utf-8"))


def test_plantillas_contienen_las_instrucciones_reales():
    """Las plantillas de Promptfoo derivan de prompts/ y no se divergen."""
    for version in ("v1", "v2"):
        instrucciones = (RAIZ / "prompts" / f"decision-{version}.md").read_text(encoding="utf-8").strip()
        plantilla = (RAIZ / "promptfoo" / f"decision-{version}.md").read_text(encoding="utf-8")
        assert instrucciones in plantilla, f"promptfoo/decision-{version}.md diverge de prompts/"


def test_esquema_de_promptfoo_es_el_del_repo(config):
    assert_config = config["defaultTest"]["assert"][0]
    assert assert_config["type"] == "is-json"
    esquema_repo = json.loads((RAIZ / "schemas" / "decision-brujula.json").read_text(encoding="utf-8"))
    assert assert_config["schema"] == esquema_repo


def test_proveedor_fijado(config):
    proveedor = config["providers"][0]
    assert proveedor["id"] == "openai:responses:gpt-6-luna"
    assert proveedor["config"]["reasoning"]["effort"] == "low"


def test_un_test_por_caso_de_comprobacion(config):
    from brujula_prompt import evaluacion

    casos = evaluacion.cargar_casos("comprobacion")
    assert len(config["tests"]) == len(casos)
    descripciones = [t["description"] for t in config["tests"]]
    for caso in casos:
        assert any(d.startswith(caso.id) for d in descripciones)

def test_cada_test_comprueba_la_decision_esperada_de_su_caso(config):
    from brujula_prompt import evaluacion

    for caso, prueba in zip(evaluacion.cargar_casos("comprobacion"), config["tests"]):
        assert prueba["assert"][0]["type"] == "javascript"
        assert f".decision === '{caso.esperado['decision']}'" in prueba["assert"][0]["value"]


def test_el_caso_de_las_dos_versiones_recibe_las_dos(config):
    documentos = config["tests"][5]["vars"]["documentos"]
    assert "(Versión 1)" in documentos and "(Versión 2)" in documentos
