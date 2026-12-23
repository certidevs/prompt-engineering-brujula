# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx"]
# ///
"""Qué restricciones admite el esquema de la API y cuáles comprueba tu código."""

import copy
import json
import os
import textwrap

import httpx

URL = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1") + "/responses"
MODELO = os.environ.get("BRUJULA_MODELO", "gpt-6-luna")

INSTRUCCIONES = """Eres el asistente de atención de Brújula, una tienda ficticia de montaña.
Usa solo el texto de esta petición. Política: devoluciones en 30 días naturales desde
la entrega, con el artículo sin usar y en su embalaje original. Cita el texto exacto."""

CONSULTA = "Compré unas botas el 10 de enero, no las he usado. Hoy es 20. ¿Puedo devolverlas?"

ESQUEMA = {
    "type": "object",
    "properties": {
        "categoria": {"type": "string", "enum": ["devoluciones", "presupuesto", "pedido", "otro"]},
        "decision": {"type": "string", "enum": ["aceptar", "rechazar", "informar", "abstenerse"]},
        "fuente": {"type": "string"},
        "cita": {"type": "string"},
        "respuesta": {"type": "string"},
    },
    "required": ["categoria", "decision", "fuente", "cita", "respuesta"],
    "additionalProperties": False,
}


def variantes() -> dict[str, dict]:
    con_dependencia = ESQUEMA | {"dependentRequired": {"fuente": ["cita"]}}
    cita_opcional = ESQUEMA | {"required": ["categoria", "decision", "fuente", "respuesta"]}
    respuesta_corta = copy.deepcopy(ESQUEMA)
    respuesta_corta["properties"]["respuesta"]["maxLength"] = 40
    return {
        "Esquema compatible": ESQUEMA,
        "Con dependentRequired": con_dependencia,
        "Cita opcional (fuera de required)": cita_opcional,
        "Respuesta de 40 caracteres como mucho": respuesta_corta,
    }


def pedir(esquema: dict) -> tuple[str, str]:
    """Devuelve (estado, texto): el objeto JSON o el mensaje de error de la API."""
    cuerpo = {
        "model": MODELO,
        "input": [
            {"role": "developer", "content": INSTRUCCIONES},
            {"role": "user", "content": CONSULTA},
        ],
        "text": {"format": {"type": "json_schema", "name": "decision", "strict": True,
                            "schema": esquema}},
        "reasoning": {"effort": "low"},
    }
    cabeceras = {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}
    respuesta = httpx.post(URL, json=cuerpo, headers=cabeceras, timeout=90)
    datos = respuesta.json()
    if respuesta.status_code >= 400:
        return f"HTTP {respuesta.status_code}", datos["error"]["message"]
    texto = "".join(p["text"] for i in datos["output"] if i["type"] == "message"
                    for p in i["content"] if p["type"] == "output_text")
    return datos["status"], texto


def reglas_brujula(objeto: dict) -> list[str]:
    """Lo que el esquema no expresa: si hay fuente, tiene que haber cita."""
    if objeto["fuente"].strip() and not objeto["cita"].strip():
        return ["hay fuente pero no hay cita"]
    return []


def ensenar(texto: str) -> None:
    print(textwrap.fill(texto, 92, initial_indent="  ", subsequent_indent="  "))


def main() -> None:
    objeto = None
    for titulo, esquema in variantes().items():
        estado, texto = pedir(esquema)
        print(f"\n== {titulo}: {estado}")
        if estado == "completed":
            datos = json.loads(texto)
            objeto = objeto or datos
            ensenar(f"decision: {datos['decision']}; respuesta: {datos['respuesta']!r}")
        else:
            ensenar(texto)

    print("\n== Regla propia, fuera del esquema")
    ensenar(f"respuesta del modelo: {reglas_brujula(objeto) or 'cumplida'}")
    ensenar(f"copia sin cita (hecha a mano): {reglas_brujula(objeto | {'cita': ''})}")


if __name__ == "__main__":
    main()
