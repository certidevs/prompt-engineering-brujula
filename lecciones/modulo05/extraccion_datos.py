# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx"]
# ///
"""Campos con su fragmento de origen, y una regla que comprueba los dos."""

import json
import os
import re
from concurrent.futures import ThreadPoolExecutor

import httpx

URL = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1") + "/responses"
MODELO = os.environ.get("BRUJULA_MODELO", "gpt-6-luna")

INSTRUCCIONES = """Extraes datos de pedidos y formularios de Brújula, una tienda ficticia de material
de montaña.
Usa solo el texto de esta petición.

Recibes el texto de un pedido o formulario y devuelves cada campo con dos valores:

- valor: el dato tal y como aparece en el texto, o null si el texto no lo contiene.
- cita: el fragmento exacto del texto donde aparece ese valor, o null si el campo está ausente.

No completes ni infieras campos ausentes. No uses conocimiento externo ni datos de otros pedidos."""

DOCUMENTOS = {
    "Formulario": """Formulario de incidencia · Brújula
Cliente: Diego Marín
Producto: Botas Aneto
Fecha de entrega: no consta en el formulario
Importe: 129,90 euros""",
    "Nota": "Hugo Romero compró Calcetines Siete Picos por 12,95 € y pide la recogida el viernes.",
}


def campo(tipo: str) -> dict:
    return {
        "type": "object",
        "properties": {"valor": {"type": [tipo, "null"]}, "cita": {"type": ["string", "null"]}},
        "required": ["valor", "cita"],
        "additionalProperties": False,
    }


ESQUEMA = {
    "type": "object",
    "properties": {
        "cliente": campo("string"),
        "producto": campo("string"),
        "fecha_entrega": campo("string"),
        "importe_euros": campo("number"),
    },
    "required": ["cliente", "producto", "fecha_entrega", "importe_euros"],
    "additionalProperties": False,
}


# El mismo esquema, con una descripción que dice qué fecha se quiere
DESCRITO = json.loads(json.dumps(ESQUEMA))
DESCRITO["properties"]["fecha_entrega"]["description"] = (
    "Día en que el cliente recibió el producto. No uses otras fechas del texto.")


def extraer(documento: str, esquema: dict = ESQUEMA) -> dict:
    cuerpo = {
        "model": MODELO,
        "input": [
            {"role": "developer", "content": INSTRUCCIONES},
            {"role": "user", "content": documento},
        ],
        "text": {"format": {"type": "json_schema", "name": "extraccion", "strict": True,
                            "schema": esquema}},
        "reasoning": {"effort": "low"},
    }
    cabeceras = {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}
    respuesta = httpx.post(URL, json=cuerpo, headers=cabeceras, timeout=90)
    respuesta.raise_for_status()
    datos = respuesta.json()
    if datos["status"] != "completed":
        raise RuntimeError(f"respuesta {datos['status']}")
    texto = "".join(p["text"] for i in datos["output"] if i["type"] == "message"
                    for p in i["content"] if p["type"] == "output_text")
    return json.loads(texto)


MILLARES = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?")  # 1.200 o 1.200,50
NUMERO = re.compile(MILLARES.pattern + r"|\d+(?:[.,]\d+)?")


def cifras(texto: str) -> set[float]:
    """Números de un texto en formato español."""
    return {float((n.replace(".", "") if MILLARES.fullmatch(n) else n).replace(",", "."))
            for n in NUMERO.findall(texto)}


def normalizar(texto: str) -> str:
    return " ".join(str(texto).split()).casefold().rstrip(".;,")


def contiene(cita: str, valor) -> bool:
    if isinstance(valor, str):
        return normalizar(valor) in normalizar(cita)
    return float(valor) in cifras(cita)


def incidencias(extraido: dict, documento: str) -> list[str]:
    """Un valor solo vale si su cita es literal y lo contiene; si no, va a revisión."""
    fallos = []
    for nombre, dato in extraido.items():
        valor, cita = dato["valor"], dato["cita"]
        if valor is None:
            continue
        if "no consta" in str(valor).casefold():
            fallos.append(f"{nombre}: el documento lo da por ausente y debe quedar null")
        elif not cita or normalizar(cita) not in normalizar(documento):
            fallos.append(f"{nombre}: la cita no está en el documento")
        elif not contiene(cita, valor):
            fallos.append(f"{nombre}: la cita no contiene el valor")
    return fallos


def mostrar(titulo: str, extraido: dict, documento: str) -> None:
    print(f"\n== {titulo}")
    for nombre, dato in extraido.items():
        valor, cita = (json.dumps(dato[c], ensure_ascii=False) for c in ("valor", "cita"))
        print(f"  {nombre:<14} {valor:<28} cita: {cita}")
    fallos = incidencias(extraido, documento)
    print("  " + ("sin incidencias" if not fallos else "A revisar: " + "; ".join(fallos)))


def main() -> None:
    with ThreadPoolExecutor(max_workers=3) as hilos:  # como mucho 3 peticiones a la vez
        resultados = list(hilos.map(extraer, DOCUMENTOS.values()))
    for (titulo, documento), extraido in zip(DOCUMENTOS.items(), resultados):
        mostrar(titulo, extraido, documento)
    nota = DOCUMENTOS["Nota"]
    mostrar("Nota, con la fecha descrita en el esquema", extraer(nota, DESCRITO), nota)

    alterado = json.loads(json.dumps(resultados[0]))
    alterado["importe_euros"]["valor"] = 199.9  # error introducido a mano para probar la regla
    mostrar("Copia del formulario con el importe cambiado a mano", alterado,
            DOCUMENTOS["Formulario"])


if __name__ == "__main__":
    main()
