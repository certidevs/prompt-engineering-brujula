# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx", "pydantic"]
# ///
"""El esquema garantiza los tipos; que las cifras existan lo comprueba Python."""

import os
import re
import textwrap
from typing import Annotated, Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field

URL = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1") + "/responses"
MODELO = os.environ.get("BRUJULA_MODELO", "gpt-6-luna")

DOCUMENTO = """Presupuesto de transporte · Norte Express
Oferta ficticia para Brújula · Ref. NE-2026-04

Concepto | Condición
Cuota anual estimada (2.400 envíos) | 14.400 € + IVA
Implantación e integración | 600 € (pago único)
Plazo de entrega peninsular | 24 a 48 horas laborables
Soporte | Lunes a viernes, 9:00 a 18:00
Aviso de baja | 30 días antes de la renovación

Nota: No incluye seguro ampliado para paquetes de más de 300 € ni recargo de combustible variable."""

INSTRUCCIONES = """Comparas presupuestos de transporte de Brújula, ofertas ficticias para una tienda de
material de montaña.

Respondes con los datos del presupuesto que se te indique:

- proveedor: norte-express o sierra-cargo.
- cuota_anual_euros: cifra anual del documento, o null si el documento no fija esa cifra.
- implantacion_euros: coste de implantación del documento, o null si no consta.
- respuesta: respuesta breve al cliente.

Si el documento no incluye el dato pedido, devuelve null en ese campo y dilo en la
respuesta. No inventes cifras ni sumes conceptos que el documento no detalla.
Usa solo el texto de esta petición.

--- DOCUMENTO FUENTE ---
""" + DOCUMENTO

Importe = Annotated[float, Field(ge=0)] | None


class Presupuesto(BaseModel):
    model_config = ConfigDict(extra="forbid")  # additionalProperties: false

    proveedor: Literal["norte-express", "sierra-cargo"]
    cuota_anual_euros: Importe
    implantacion_euros: Importe
    respuesta: str


def pedir(consulta: str) -> Presupuesto:
    cuerpo = {
        "model": MODELO,
        "input": [
            {"role": "developer", "content": INSTRUCCIONES},
            {"role": "user", "content": consulta},
        ],
        "text": {"format": {"type": "json_schema", "name": "presupuesto", "strict": True,
                            "schema": Presupuesto.model_json_schema()}},
        "reasoning": {"effort": "low"},
    }
    cabeceras = {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}
    respuesta = httpx.post(URL, json=cuerpo, headers=cabeceras, timeout=90)
    respuesta.raise_for_status()
    datos = respuesta.json()
    if datos["status"] != "completed":
        raise SystemExit(f"respuesta {datos['status']}: no hay objeto que validar")
    partes = [p for i in datos["output"] if i["type"] == "message" for p in i["content"]]
    texto = "".join(p["text"] for p in partes if p["type"] == "output_text")
    return Presupuesto.model_validate_json(texto)  # un rechazo deja el texto vacío y falla aquí


def importes(texto: str) -> set[float]:
    """Importes en euros, en formato español: 14.400 € es 14400; 2.400 envíos no cuenta."""
    patron = r"(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?)\s*(?:€|euros?\b)"
    return {float(n.replace(".", "").replace(",", ".")) for n in re.findall(patron, texto)}


def sin_respaldo(objeto: Presupuesto, documento: str) -> list[float]:
    """Cada importe, de los campos o de la respuesta, tiene que estar escrito en el documento."""
    campos = {objeto.cuota_anual_euros, objeto.implantacion_euros} - {None}
    return sorted((campos | importes(objeto.respuesta)) - importes(documento))


def main() -> None:
    casos = {
        "Cuota e implantación": "¿Qué cuota anual y qué coste de implantación tiene Norte Express?",
        "Cuota al mes": "¿A cuánto sale al mes la cuota de Norte Express? Haz la cuenta.",
    }
    for titulo, consulta in casos.items():
        objeto = pedir(consulta)
        print(f"\n== {titulo}")
        for campo, valor in objeto.model_dump().items():
            print(textwrap.fill(f"{campo:<19} {valor}", 92,
                                initial_indent="  ", subsequent_indent=" " * 22))
        cifras = sin_respaldo(objeto, DOCUMENTO)
        regla = "cumplida" if not cifras else "INCUMPLIDA, importes que no están en el documento: " + (
            ", ".join(f"{c:g} €" for c in cifras))
        print(f"  tipos: correctos\n  regla: {regla}")


if __name__ == "__main__":
    main()
