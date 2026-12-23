# ReAct: decide cuándo consultar una herramienta

Mensajes de esta lección para copiar en un chat (ChatGPT, Claude, Gemini o Copilot).
Cópialos tal cual, en el orden de la lección. La explicación de cada uno
está en el curso; aquí solo van los mensajes.

## Mensaje 1: Elección de una sola consulta entre tres disponibles.

```text
Usa solo el texto de este mensaje. Eres el asistente de la oficina de atención de
Brújula, una tienda ficticia de material de montaña. No ejecutes ninguna
consulta: solo di cuál harías.

Consultas disponibles:
consultar_pedido(numero_pedido): fecha de entrega, productos e importe de un pedido.
consultar_politica(tema): plazos, costes y condiciones de las devoluciones.
consultar_stock(producto): unidades disponibles de un producto.

Mensaje del cliente: "Hola, recibí mi pedido 50901 y quiero devolver las botas.
¿Estoy a tiempo?"

Elige como mucho una consulta y responde con cuatro líneas: Consulta, Argumentos,
Motivo y Qué haría con el resultado. Si te falta un dato obligatorio, no lo
inventes: pídeselo al cliente.
```

## Mensaje 2: Mensaje sin número de pedido: la respuesta debe pedir el dato.

```text
Mensaje del cliente: "Hola, quiero devolver las botas que os compré. ¿Estoy a
tiempo?"
```

## Mensaje 3: Resultado pegado para decidir el siguiente paso.

```text
Resultado de consultar_pedido con 50901: botas Aneto, 129,90 €, entregado hace 12 días.
Con el mismo formato, ¿cuál es el siguiente paso? Si ya no hace falta ninguna
consulta, dilo y redacta la respuesta.
```

## Mensaje 4: Límites para encadenar consultas sin pasarse.

```text
Como mucho tres consultas. Si no bastan, di qué dato falta.
Si una consulta no encuentra el pedido, pide que confirmen el número; no
pruebes con otro.
No propongas reembolsar ni cancelar sin la aprobación de una persona.
```
