# Instruction prompting: convertir una petición en criterios claros

Mensajes de esta lección para copiar en un chat (ChatGPT, Claude, Gemini o Copilot).
Cópialos tal cual, en el orden de la lección. La explicación de cada uno
está en el curso; aquí solo van los mensajes.

## Mensaje 1: La petición vaga que vas a convertir en instrucción.

```text
Usa solo el texto de este mensaje. Prepara una respuesta sobre el pedido.

Mensaje del cliente: "Hice un pedido hace más de una semana y no ha llegado nada."
```

## Mensaje 2: La instrucción con datos, límites y criterio de terminado.

```text
Usa solo el texto de este mensaje. Escribe la respuesta que atención al cliente de Brújula, una tienda de material de montaña, enviará a este cliente.

Datos del pedido: número B-4821, estado En camino, el seguimiento no se mueve desde hace 6 días laborables.
Política: si el seguimiento no se mueve durante 5 días laborables, la tienda reclama al transportista y envía otro producto igual.
Mensaje del cliente: "Hice un pedido hace más de una semana y no ha llegado nada."

Límites: máximo 60 palabras. No prometas una fecha de entrega ni un reembolso.
Terminado cuando: la respuesta dice el estado del pedido, explica qué hace la tienda ahora y no pide al cliente datos que ya tenemos.
```

## Mensaje 3: Instrucción con varios pasos y varios casos.

```text
Usa solo el texto de este mensaje. Lee el mensaje de un cliente de Brújula y haz, en este orden:

1. Di si es una queja, una pregunta o un elogio.
2. Si es una queja, escribe una respuesta de máximo 50 palabras. Si es una pregunta, contéstala solo con la norma. Si es un elogio, agradécelo en una frase.
3. Si no encaja en ningún caso, escribe "Necesito más información" y di cuál.

La primera línea de tu respuesta tiene este formato: Tipo: queja

Norma: los envíos a la península tardan de 24 a 72 horas laborables.
Mensaje: "Llevo tres días esperando el pedido y nadie me contesta."
```

## Mensaje 4: Otro encargo: un aviso para el escaparate de la tienda.

```text
Usa solo el texto de este mensaje. Escribe un aviso para el escaparate de Brújula sobre el hornillo retirado.

Datos: se retira el Hornillo Goriz del lote L-2025-11 por un fallo en la válvula. Se vendió entre el 3 y el 28 de noviembre. Se cambia o se devuelve el importe, con o sin ticket.

Límites: máximo 50 palabras, sin alarmar y sin prometer plazos.
Terminado cuando: dice qué lote es, qué tiene que hacer quien lo tenga y que no hace falta ticket.
```

## Mensaje 5: La instrucción convertida en plantilla con campos para el equipo.

```text
Usa solo el texto de este mensaje. Escribe la respuesta que atención al cliente de Brújula, una tienda de material de montaña, enviará a este cliente.

Datos del pedido: número [número], estado [estado], el seguimiento no se mueve desde hace [días] días laborables.
Política: [copia aquí la norma que se aplica].
Mensaje del cliente: "[pega el mensaje]"

Límites: máximo 60 palabras. No prometas una fecha de entrega ni un reembolso.
Terminado cuando: la respuesta dice el estado del pedido, explica qué hace la tienda ahora y no pide al cliente datos que ya tenemos.
```
