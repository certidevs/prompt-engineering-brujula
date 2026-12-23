"""Pruebas del registro local de prompts y de sus versiones."""

import re

from brujula_prompt import prompts


def test_todos_los_prompts_estan_en_el_registro():
    registro = prompts.registro()
    for nombre in prompts.listar():
        assert nombre in registro, f"{nombre} falta en REGISTRO.md"


def test_registro_anota_commit_o_pendiente():
    registro = prompts.registro()
    assert "Commit" in registro
    # Cada fila de versión lleva commit corto o la marca de pendiente.
    for linea in registro.splitlines():
        if re.match(r"\| `(decision|extraccion|juez|presupuesto)", linea):
            # Cada fila lleva un commit corto propio o la marca de pendiente.
            assert "(pendiente)" in linea or re.search(r"\b[0-9a-f]{7,40}\b", linea), linea


def test_v1_y_v2_difieren():
    v1 = prompts.cargar("decision-v1")
    v2 = prompts.cargar("decision-v2")
    assert v1 != v2
    # El cambio de v2 es la cita literal y el criterio de abstención.
    assert "copia literal" in v2
    assert "copia literal" not in v1


def test_v1_lleva_criterio_de_decision():
    v1 = prompts.cargar("decision-v1")
    for palabra in ("aceptar", "rechazar", "informar", "abstenerse"):
        assert palabra in v1


def test_prompt_inexistente_falla():
    import pytest

    with pytest.raises(FileNotFoundError):
        prompts.cargar("no-existe")


def test_fixtures_guardan_hashes_de_prompt_y_esquema():
    import json

    from brujula_prompt import datos

    ruta = datos.DIRECTORIO_DATOS.parent / "fixtures" / "m8-desarrollo-d1-v1.json"
    fixture = json.loads(ruta.read_text(encoding="utf-8"))
    assert len(fixture.get("prompt_sha", "")) == 12
    assert len(fixture.get("esquema_sha", "")) == 12