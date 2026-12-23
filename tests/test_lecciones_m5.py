"""Los scripts que copian las lecciones del módulo 5: mismos datos que el repositorio y sin red."""

import importlib.util
import json
from pathlib import Path

import httpx
import pytest

from brujula_prompt import datos, esquemas, negocio, prompts

RAIZ = Path(__file__).resolve().parents[1]
SCRIPTS = RAIZ / "lecciones" / "modulo05"


def cargar(nombre: str):
    spec = importlib.util.spec_from_file_location(f"leccion_{nombre}", SCRIPTS / f"{nombre}.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def respuesta_de(fixture: str) -> dict:
    guardada = json.loads((RAIZ / "fixtures" / f"{fixture}.json").read_text(encoding="utf-8"))
    return guardada.get("respuesta") or guardada["error"]["cuerpo"]


def normal(texto: str) -> str:
    return " ".join(texto.split())


def salida(objeto, estado: str = "completed") -> dict:
    texto = objeto if isinstance(objeto, str) else json.dumps(objeto, ensure_ascii=False)
    return {"status": estado, "output": [{"type": "message", "content": [
        {"type": "output_text", "text": texto}]}], "usage": {}}


@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    """Ningún script llega a la red: cada prueba dice qué contesta la API."""
    monkeypatch.setenv("OPENAI_API_KEY", "clave-de-prueba")

    def nadie(*a, **k):
        raise AssertionError("una prueba intenta llamar a la API")

    monkeypatch.setattr(httpx, "post", nadie)


def contesta(monkeypatch, funcion):
    enviados = []

    def post(url, json=None, headers=None, timeout=None):
        enviados.append(json)
        estado, cuerpo = funcion(json)
        return httpx.Response(estado, json=cuerpo, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    return enviados


def test_generacion_json_usa_el_prompt_la_politica_y_el_esquema_del_repositorio():
    s = cargar("generacion_json")
    for linea in prompts.cargar("decision-v1").splitlines():
        assert normal(linea) in normal(s.INSTRUCCIONES)
    politica = normal(s.INSTRUCCIONES.split("--- DOCUMENTOS FUENTE ---")[1])
    for apartado in datos.politica(1).split("\n\n")[1:5]:
        assert normal(apartado) in politica
    repo = esquemas.cargar("decision-brujula")
    assert s.ESQUEMA["required"] == repo["required"]
    assert {k: v.get("enum") for k, v in s.ESQUEMA["properties"].items()} == {
        k: v.get("enum") for k, v in repo["properties"].items()}


def test_generacion_json_separa_las_tres_formas_de_terminar():
    s = cargar("generacion_json")
    estado, objeto = s.leer(respuesta_de("m5-generacion-json"))
    assert (estado, objeto["decision"]) == ("completa", "aceptar")
    estado, motivo = s.leer(respuesta_de("m5-incompleta"))
    assert estado == "incompleta" and motivo.startswith("max_output_tokens")
    estado, motivo = s.leer(respuesta_de("m5-rechazo-simulado"))
    assert estado == "rechazo" and "fraudulento" in motivo


def test_generacion_json_recorre_los_tres_casos(monkeypatch, capsys):
    s = cargar("generacion_json")
    enviados = contesta(monkeypatch, lambda c: (200, respuesta_de(
        "m5-incompleta" if "max_output_tokens" in c else "m5-generacion-json")))
    s.main()
    assert [c.get("max_output_tokens") for c in enviados] == [None, 100, None]
    assert "incompleta (status de la API: incomplete)" in capsys.readouterr().out


def test_generacion_json_no_revienta_con_un_json_cortado_que_llega_como_completo():
    s = cargar("generacion_json")
    estado, motivo = s.leer(salida('{"categoria": "devoluciones", "decision": "ace'))
    assert estado == "incompleta" and "no es un JSON entero" in motivo
    estado, motivo = s.leer(salida(""))
    assert estado == "incompleta"


@pytest.mark.parametrize("nombre,fixture", [
    ("generacion_json", "m5-generacion-json"), ("esquemas_restricciones", "m5-presupuesto-valido"),
    ("extraccion_datos", "m5-extraccion"), ("constrained_output", "m5-generacion-json"),
])
def test_las_instrucciones_van_aparte_de_la_consulta(monkeypatch, capsys, nombre, fixture):
    """Ollama no hace caso al rol `developer`: la política va en `instructions`, que vale también en OpenAI."""
    s = cargar(nombre)
    enviados = contesta(monkeypatch, lambda c: (200, respuesta_de(fixture)))
    s.main()
    for cuerpo in enviados:
        assert cuerpo["instructions"] == s.INSTRUCCIONES
        assert isinstance(cuerpo["input"], str) and cuerpo["input"] != s.INSTRUCCIONES


def test_presupuesto_usa_el_documento_y_el_prompt_del_repositorio():
    s = cargar("esquemas_restricciones")
    assert s.DOCUMENTO == datos.presupuesto("norte-express").strip()
    for linea in prompts.cargar("presupuesto-v1").splitlines():
        assert normal(linea) in normal(s.INSTRUCCIONES)
    esquema = s.Presupuesto.model_json_schema()
    repo = esquemas.cargar("presupuesto-consulta")
    assert esquema["required"] == repo["required"]
    assert esquema["additionalProperties"] is False


@pytest.mark.parametrize("respuesta,sobran", [
    ("La cuota anual es de 14.400 € + IVA para 2.400 envíos; implantación, 600 €.", []),
    ("La cuota anual de 14.400 € equivale a 1.200 € al mes.", [1200.0]),
])
def test_presupuesto_tipos_validos_y_regla_de_importes(respuesta, sobran):
    s = cargar("esquemas_restricciones")
    objeto = s.Presupuesto(proveedor="norte-express", cuota_anual_euros=14400,
                           implantacion_euros=600, respuesta=respuesta)
    assert s.sin_respaldo(objeto, s.DOCUMENTO) == sobran
    reglas = negocio.reglas_presupuesto(objeto.model_dump(), s.DOCUMENTO)
    assert bool(reglas) == bool(sobran)


def test_restricciones_la_variante_no_admitida_es_la_del_repositorio():
    s = cargar("constrained_output")
    variantes = s.variantes()
    assert variantes["Con dependentRequired"]["dependentRequired"] == esquemas.cargar(
        "decision-brujula-dependiente")["dependentRequired"]
    assert "cita" not in variantes["Cita opcional (fuera de required)"]["required"]
    assert variantes["Respuesta de 40 caracteres como mucho"]["properties"]["respuesta"][
        "maxLength"] == 40
    assert "maxLength" not in variantes["Esquema compatible"]["properties"]["respuesta"]
    assert esquemas.lint_strict(variantes["Esquema compatible"]) == []


def test_restricciones_ensena_el_error_de_la_api_y_la_regla_propia(monkeypatch, capsys):
    s = cargar("constrained_output")
    contesta(monkeypatch, lambda c: (400, respuesta_de("m5-constrained-error"))
             if "dependentRequired" in c["text"]["format"]["schema"]
             else (200, respuesta_de("m5-generacion-json")))
    s.main()
    texto = normal(capsys.readouterr().out)
    assert "HTTP 400" in texto and "'dependentRequired' is not permitted" in texto
    assert "respuesta del modelo: cumplida" in texto
    assert "copia sin cita (hecha a mano): ['hay fuente pero no hay cita']" in texto


FORMULARIO_OK = {
    "cliente": {"valor": "Diego Marín", "cita": "Cliente: Diego Marín"},
    "producto": {"valor": "Botas Aneto", "cita": "Producto: Botas Aneto"},
    "fecha_entrega": {"valor": None, "cita": None},
    "importe_euros": {"valor": 129.9, "cita": "129,90 euros"},
}


@pytest.mark.parametrize("cambio,aviso", [
    ({}, None),
    ({"importe_euros": {"valor": 199.9, "cita": "129,90 euros"}}, "no contiene el valor"),
    ({"cliente": {"valor": "Ana", "cita": "Cliente: Ana"}}, "no está en el documento"),
    ({"fecha_entrega": {"valor": "no consta", "cita": "Fecha de entrega: no consta"}},
     "debe quedar null"),
])
def test_extraccion_comprueba_cita_y_valor(cambio, aviso):
    s = cargar("extraccion_datos")
    documento = s.DOCUMENTOS["Formulario"]
    fallos = s.incidencias(FORMULARIO_OK | cambio, documento)
    assert (fallos == []) if aviso is None else (len(fallos) == 1 and aviso in fallos[0])
    assert bool(negocio.reglas_extraccion(FORMULARIO_OK | cambio, documento)) == bool(aviso)


def test_extraccion_lee_el_punto_de_millar_como_el_repositorio():
    s = cargar("extraccion_datos")
    documento = "Cuota: 1.200 euros"
    for valor, vale in ((1200, True), (1.2, False)):
        extraido = {"importe_euros": {"valor": valor, "cita": "1.200 euros"}}
        assert (s.incidencias(extraido, documento) == []) is vale
        assert (negocio.reglas_extraccion(extraido, documento) == []) is vale


def test_extraccion_usa_el_prompt_y_el_esquema_del_repositorio():
    s = cargar("extraccion_datos")
    for linea in prompts.cargar("extraccion-v1").splitlines():
        assert normal(linea) in normal(s.INSTRUCCIONES)
    assert s.ESQUEMA == esquemas.cargar("extraccion-formulario")
    assert "description" in s.DESCRITO["properties"]["fecha_entrega"]


def test_cache_la_variante_estable_deja_igual_el_prefijo_y_la_de_la_hora_no():
    s = cargar("prompt_caching")
    v = s.variantes("PREFIJO")
    assert v["A  estable delante"](1) == v["A  estable delante"](2) == "PREFIJO"
    assert v["B  hora delante"](1) != v["B  hora delante"](2)
    assert v["C  corte explícito"](1)[0]["prompt_cache_breakpoint"] == {"mode": "explicit"}


def test_cache_cuenta_leidos_y_escritos(monkeypatch, tmp_path, capsys):
    s = cargar("prompt_caching")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "devoluciones.md").write_text("Plazo: 30 días.", encoding="utf-8")
    uso = {"input_tokens": 1500,
           "input_tokens_details": {"cached_tokens": 1000, "cache_write_tokens": 400}}
    enviados = contesta(monkeypatch, lambda c: (200, salida(
        {"respuesta": "Sí.", "documento": "devoluciones.md"}) | {"usage": uso}))
    s.main("docs")
    texto = capsys.readouterr().out
    filas = [linea.split() for linea in texto.splitlines() if linea[:3] in ("A  ", "B  ", "C  ")]
    assert [f[-3:] for f in filas] == [["1500", "1000", "400"]] * 6
    assert '"cached_tokens": 1000' in texto  # el objeto usage tal como llega de la API
    claves = [c["prompt_cache_key"] for c in enviados]
    assert len(set(claves)) == 3 and claves[0] == claves[1]
    assert [c.get("prompt_cache_options") for c in enviados] == [
        None, None, None, None, {"mode": "explicit"}, {"mode": "explicit"}]
