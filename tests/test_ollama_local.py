import json
from pathlib import Path

from brujula_prompt import cli, configuracion
from brujula_prompt.cliente import ClienteOllama, Mensaje, Peticion


def test_dspy_usa_base_de_compatibilidad_ollama():
    assert configuracion.api_base_dspy() == "http://localhost:11434/v1"
    assert configuracion.api_base_dspy("http://servidor-local:11434/") == (
        "http://servidor-local:11434/v1"
    )
    assert configuracion.api_base_dspy("http://servidor-local:11434/v1") == (
        "http://servidor-local:11434/v1"
    )


def test_cliente_ollama_usa_modelo_y_formato_local(monkeypatch):
    capturas = {}

    class Respuesta:
        status_code = 200

        def json(self):
            return {
                "message": {"content": '{"categoria":"devoluciones","decision":"abstenerse","fuente":"falta fecha"}'},
                "prompt_eval_count": 11,
                "eval_count": 7,
            }

    class ClienteHTTP:
        def __init__(self, timeout):
            capturas["timeout"] = timeout

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def post(self, url, json):
            capturas["url"] = url
            capturas["cuerpo"] = json
            return Respuesta()

    monkeypatch.setenv("DSPY_MODEL", "modelo-local-de-prueba")
    monkeypatch.setattr("brujula_prompt.cliente.httpx.Client", ClienteHTTP)
    cliente = ClienteOllama()
    peticion = Peticion(
        modelo="el-cliente-elige-el-modelo",
        mensajes=[Mensaje("developer", "Reglas"), Mensaje("user", "Consulta")],
        formato={"nombre": "decision", "esquema": {"type": "object"}},
    )

    resultado = cliente.llamar(peticion)

    assert cliente.modelo == "modelo-local-de-prueba"
    assert capturas["url"] == "http://localhost:11434/api/chat"
    assert capturas["cuerpo"]["model"] == "modelo-local-de-prueba"
    assert capturas["cuerpo"]["messages"] == [
        {"role": "system", "content": "Reglas"},
        {"role": "user", "content": "Consulta"},
    ]
    assert capturas["cuerpo"]["format"] == {"type": "object"}
    assert resultado.objeto["decision"] == "abstenerse"

    cliente_sin_pensamiento = ClienteOllama(think=False)
    cliente_sin_pensamiento.llamar(peticion)
    assert capturas["cuerpo"]["think"] is False


def test_cli_prompt_registry_pasa_consulta_documento_y_proveedor_ollama(monkeypatch, capsys):
    recibidos = {}

    def demo(nombre, cliente, **opciones):
        recibidos.update(nombre=nombre, cliente=cliente, opciones=opciones)
        return "ok"

    monkeypatch.setattr(cli.demos, "ejecutar_demo", demo)
    codigo = cli.main([
        "prompt-registry",
        "--proveedor", "ollama",
        "--consulta", "¿Puedo devolver las botas?",
        "--documento", "Plazo: 30 días.",
    ])

    assert codigo == 0
    assert isinstance(recibidos["cliente"], ClienteOllama)
    assert recibidos["cliente"].think is False
    assert recibidos["nombre"] == "prompt-registry"
    assert recibidos["opciones"] == {
        "consulta": "¿Puedo devolver las botas?",
        "documento": "Plazo: 30 días.",
    }
    assert capsys.readouterr().out == "ok\n"


def test_conjuntos_de_optimizacion_tienen_12_casos_etiquetados_y_distintos():
    evals = Path(__file__).parents[1] / "evals"
    ids = set()
    consultas = set()

    for grupo in ("desarrollo", "comprobacion", "prueba"):
        ruta = evals / f"m11-{grupo}.jsonl"
        casos = [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines()]
        assert len(casos) >= 12
        assert all(caso.get("esperado", {}).get("decision") for caso in casos)
        assert all(caso.get("esperado", {}).get("categoria") for caso in casos)
        assert not ids.intersection(caso["id"] for caso in casos)
        assert not consultas.intersection(caso["consulta"] for caso in casos)
        ids.update(caso["id"] for caso in casos)
        consultas.update(caso["consulta"] for caso in casos)
        assert ruta.read_bytes().endswith(b"\n")
