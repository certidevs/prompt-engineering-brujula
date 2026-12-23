# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx"]
# ///
"""Prefijo estable y consulta variable: cuántos tokens se leen y se escriben en la caché.

Uso: uv run --env-file .env prompt_caching.py documentacion/politicas
"""

import json
import os
import sys
import textwrap
import uuid
from pathlib import Path

import httpx

URL = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1") + "/responses"
MODELO = os.environ.get("BRUJULA_MODELO", "gpt-6-luna")
# Una clave de caché por ejecución: así no heredas lo que dejó una ejecución anterior
EJECUCION = os.environ.get("BRUJULA_EJECUCION") or uuid.uuid4().hex[:8]

INSTRUCCIONES = """Eres el asistente de atención de Brújula, una tienda ficticia de montaña.
Usa solo el texto de esta petición. devoluciones-anterior.md está derogada: no la apliques.
Responde en un máximo de dos frases e indica de qué documento sale."""

CONSULTAS = [
    "Compré unas Botas Aneto el 10 de enero y no las he usado. Hoy es 20. ¿Puedo devolverlas?",
    "Quiero devolver unos calcetines de 12,95 € ya abiertos. ¿Cuánto cuesta la recogida?",
]

ESQUEMA = {
    "type": "object",
    "properties": {"respuesta": {"type": "string"}, "documento": {"type": "string"}},
    "required": ["respuesta", "documento"],
    "additionalProperties": False,
}


def pedir(developer, consulta: str, clave_cache: str, explicita: bool = False) -> dict:
    cuerpo = {
        "model": MODELO,
        "input": [
            {"role": "developer", "content": developer},
            {"role": "user", "content": consulta},
        ],
        "text": {"format": {"type": "json_schema", "name": "atencion", "strict": True,
                            "schema": ESQUEMA}},
        "prompt_cache_key": clave_cache,
        "reasoning": {"effort": "low"},
    }
    if explicita:  # solo se escribe en caché hasta el punto marcado
        cuerpo["prompt_cache_options"] = {"mode": "explicit"}
    cabeceras = {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}
    respuesta = httpx.post(URL, json=cuerpo, headers=cabeceras, timeout=90)
    respuesta.raise_for_status()
    return respuesta.json()


def con_corte(prefijo: str) -> list[dict]:
    return [{"type": "input_text", "text": prefijo,
             "prompt_cache_breakpoint": {"mode": "explicit"}}]


def variantes(prefijo: str) -> dict:
    """Cada variante devuelve el mensaje developer de la consulta número i."""
    return {
        "A  estable delante": lambda i: prefijo,
        "B  hora delante": lambda i: f"Hora de la consulta: 09:4{i}.\n\n{prefijo}",
        "C  corte explícito": lambda i: con_corte(prefijo),
    }


def main(carpeta: str) -> None:
    documentos = sorted(Path(carpeta).glob("*.md"))
    prefijo = INSTRUCCIONES + "".join(
        f"\n\n=== {d.name} ===\n{d.read_text(encoding='utf-8').strip()}" for d in documentos)
    print(f"Prefijo: instrucciones y {len(documentos)} documentos, {len(prefijo)} caracteres\n")
    print(f"{'variante':<22} {'consulta':>8} {'entrada':>8} {'leídos':>8} {'escritos':>8}")
    guardadas = []
    for nombre, developer in variantes(prefijo).items():
        for i, consulta in enumerate(CONSULTAS, start=1):
            r = pedir(developer(i), consulta, f"brujula-{EJECUCION}-{nombre[0]}",
                      explicita=nombre.startswith("C"))
            uso = r["usage"]
            leidos = uso["input_tokens_details"]["cached_tokens"]
            escritos = uso["input_tokens_details"].get("cache_write_tokens", 0)
            print(f"{nombre:<22} {i:>8} {uso['input_tokens']:>8} {leidos:>8} {escritos:>8}")
            guardadas.append(r)

    print("\nusage de la consulta 2 de la variante A, tal como llega:")
    print(json.dumps(guardadas[1]["usage"], indent=2))

    print()
    for consulta, r in zip(CONSULTAS, guardadas):
        texto = "".join(p["text"] for o in r["output"] if o["type"] == "message"
                        for p in o["content"] if p["type"] == "output_text")
        objeto = json.loads(texto)
        print(textwrap.fill(f"{objeto['respuesta']} ({objeto['documento']})", 92,
                            initial_indent="- ", subsequent_indent="  "))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "documentacion/politicas")
