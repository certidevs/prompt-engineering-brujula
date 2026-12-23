# Reutilizar una instrucción sin mezclar datos

Mensajes de esta lección para copiar en un chat (ChatGPT, Claude, Gemini o Copilot).
Cópialos tal cual, en el orden de la lección. La explicación de cada uno
está en el curso; aquí solo van los mensajes.

## Mensaje 1: Plantilla con reglas fijas y campos para rellenar.

```text
Usa solo el texto de este mensaje. Contesta a la consulta de un cliente de Brújula sobre su pedido.
Reglas: contesta solo con los datos del pedido y la política; si falta un dato, pregúntalo; máximo 60 palabras, de tú, y firma "Equipo de Brújula".

Datos del pedido: {{pedido}}
Política: {{politica}}
Consulta del cliente: "{{consulta}}"
```

## Mensaje 2: Plantilla rellenada con los datos de un caso.

```text
Datos del pedido: botas de montaña entregadas hace 12 días, sin usar y en su caja; importe del pedido: 89 €.
Política: devoluciones durante 30 días naturales desde la entrega, con el artículo sin usar y en su embalaje original. En pedidos de más de 40 € son gratis en tienda y por mensajería; en los demás, el envío de vuelta cuesta 3,50 €.
Consulta del cliente: "¿Puedo devolverlas? ¿Tengo que pagar el envío?"
```

## Mensaje 3: Caso con un valor antiguo, para cazar el fallo que no se ve.

```text
Datos del pedido: calcetines técnicos entregados hace 5 días, sin abrir; importe del pedido: 89 €.
Consulta del cliente: "¿Cuánto me cuesta devolverlos por mensajería?"
```

## Mensaje 4: Ficha para guardar la plantilla en una biblioteca.

```text
NOMBRE: consulta-pedido
VERSIÓN: 1.0.0
CAMBIADA: [fecha y motivo]
PARA QUÉ: contestar consultas sobre pedidos
CAMPOS: pedido, politica, consulta
CASOS DE PRUEBA: pedido de 89 €, pedido de 18 €, fuera de plazo
```

## Mensaje 5: Otra plantilla: comparación de ofertas con campos.

```text
Usa solo el texto de este mensaje. Compara las dos ofertas en una tabla con coste del primer año, plazos y datos que no constan.
Oferta A: {{oferta_a}}
Oferta B: {{oferta_b}}
Criterio de decisión: {{criterio}}
```
