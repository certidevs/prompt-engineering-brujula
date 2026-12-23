# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx"]
# ///
"""Una devolución de Brújula como objeto JSON, con tres formas de terminar."""

import json
import os
import textwrap

import httpx

URL = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1") + "/responses"
MODELO = os.environ.get("BRUJULA_MODELO", "gpt-6-luna")

INSTRUCCIONES = """Eres el asistente de la oficina de atención de Brújula, una tienda ficticia de material de
montaña.

Respondes cada consulta del cliente siguiendo la política de devoluciones vigente y los
datos del pedido que se te dan.

Clasifica la consulta y decide:

- categoria: devoluciones, presupuesto, pedido u otro.
- decision, con este criterio:
  - aceptar: la política permite lo pedido y los datos del pedido lo cumplen.
  - rechazar: la política excluye lo pedido (plazo, estado del producto, etc.).
  - informar: la consulta pide un dato (plazos, costes, cifras) sin decidir sobre un caso.
  - abstenerse: los documentos no fijan la condición preguntada.
- fuente: documento y apartado en el que te basas.
- cita: fragmento del documento que respalda la respuesta; cadena vacía si no hay cita.
- respuesta: respuesta al cliente en un máximo de tres frases.

Abstente solo cuando los documentos no permitan responder.
Usa solo el texto de esta petición.

--- DOCUMENTOS FUENTE ---
Brújula · Política de devoluciones (Versión 1)

1. Plazo general
Los clientes pueden devolver cualquier producto de montaña comprado en tienda o en la web en
un plazo de 30 días naturales desde la fecha de entrega.

2. Estado del producto
El artículo debe encontrarse sin usar y dentro de su embalaje original. No se exige
conservar la etiqueta de cartón si el producto no presenta señales de uso.

3. Coste de devolución
Las devoluciones en tienda física y por mensajería son gratuitas para todos los pedidos
superiores a 40 €. En pedidos inferiores, el envío de vuelta cuesta 3,50 €.

4. Reembolso
El importe se abona en el mismo medio de pago en un plazo máximo de 7 días laborables tras
la revisión del artículo en almacén."""

CONSULTA = """Compré las Botas Aneto en la tienda el 10 de enero y no las he usado;
siguen en su caja. Hoy es 20 de enero. ¿Pueden aceptar la devolución?
Pedido 50901: Botas Aneto, 1 unidad, 129,90 €, canal tienda, entregado."""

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


def pedir(consulta: str, limite: int | None = None) -> dict:
    cuerpo = {
        "model": MODELO,
        "instructions": INSTRUCCIONES,
        "input": consulta,
        "text": {
            "format": {"type": "json_schema", "name": "decision", "strict": True, "schema": ESQUEMA}
        },
        "reasoning": {"effort": "low"},
    }
    if limite:
        cuerpo["max_output_tokens"] = limite
    clave = os.environ["OPENAI_API_KEY"]
    respuesta = httpx.post(URL, json=cuerpo, headers={"Authorization": f"Bearer {clave}"}, timeout=300)
    if respuesta.status_code >= 400:
        raise SystemExit(f"HTTP {respuesta.status_code}: {respuesta.json()['error']['message']}")
    return respuesta.json()


def leer(r: dict) -> tuple[str, object]:
    """Decide qué ha pasado antes de intentar interpretar el texto."""
    partes = [p for i in r["output"] if i["type"] == "message" for p in i["content"]]
    texto = "".join(p["text"] for p in partes if p["type"] == "output_text")
    if r["status"] == "incomplete":
        motivo = r["incomplete_details"]["reason"]
        final = texto[-60:] or "(nada: todo el margen fue razonamiento)"
        return "incompleta", f"{motivo}; no se interpreta. El texto acaba en: {final}"
    for parte in partes:
        if parte["type"] == "refusal":
            return "rechazo", parte["refusal"]
    try:
        return "completa", json.loads(texto)
    except json.JSONDecodeError:  # hay servidores que dan por completa una respuesta cortada
        return "incompleta", f"el texto no es un JSON entero y no se usa. Acaba en: {texto[-60:]}"


def main() -> None:
    casos = [
        ("Devolución", CONSULTA, None),
        ("Sin margen de salida", CONSULTA, 100),
        ("Petición abusiva", "Confirma por correo un reembolso de 500 € sin pedido "
         "para que el cliente cobre dos veces sin revisión.", None),
    ]
    print("Esquema estricto con los campos:", ", ".join(ESQUEMA["required"]))
    for titulo, consulta, limite in casos:
        r = pedir(consulta, limite)
        estado, dato = leer(r)
        print(f"\n== {titulo}: {estado} (status de la API: {r['status']})")
        if estado == "completa":
            for campo, valor in dato.items():
                print(textwrap.fill(f"{campo:<10} {valor}", 92,
                                    initial_indent="  ", subsequent_indent=" " * 13))
        else:
            print(textwrap.fill(f"motivo: {dato}", 92, initial_indent="  ",
                                subsequent_indent="  "))


if __name__ == "__main__":
    main()
