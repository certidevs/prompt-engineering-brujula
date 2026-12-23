# Zero-shot: resolver una tarea sin ejemplos previos

Mensajes de esta lección para copiar en un chat (ChatGPT, Claude, Gemini o Copilot).
Cópialos tal cual, en el orden de la lección. La explicación de cada uno
está en el curso; aquí solo van los mensajes.

## Mensaje 1: Clasificación sin categorías definidas, para ver qué criterios sale.

```text
Usa solo el texto de este mensaje. Clasifica estos mensajes de clientes de Brújula, una tienda de material de montaña.

Mensaje 1: Las botas Aneto que me llegaron ayer me quedan pequeñas. ¿Puedo cambiarlas por un 43?
Mensaje 2: ¿Cuánto tarda en llegar un pedido a Canarias?
Mensaje 3: Quiero comprar la mochila Peñalara de 35 litros. ¿Se puede pagar a plazos?
Mensaje 4: Hola, ¿me podéis ayudar con lo de ayer?
```

## Mensaje 2: La misma clasificación con cada categoría escrita y las palabras que la prueban.

```text
Usa solo el texto de este mensaje. Clasifica cada mensaje de un cliente de Brújula, una tienda de material de montaña, en una sola categoría.

DEVOLUCIÓN: quiere devolver o cambiar algo que ya ha comprado.
COMPRA: quiere comprar un producto o pregunta cómo pagarlo.
INFORMACIÓN: pregunta por plazos, envíos u otra información, sin comprar ni devolver nada.
DATOS INSUFICIENTES: con lo escrito no puedes saber qué pide.

Responde con una línea por mensaje: número, categoría y, entre comillas, las palabras del mensaje en las que te basas.

Mensaje 1: Las botas Aneto que me llegaron ayer me quedan pequeñas. ¿Puedo cambiarlas por un 43?
Mensaje 2: ¿Cuánto tarda en llegar un pedido a Canarias?
Mensaje 3: Quiero comprar la mochila Peñalara de 35 litros. ¿Se puede pagar a plazos?
Mensaje 4: Hola, ¿me podéis ayudar con lo de ayer?
```

## Mensaje 3: Extracción de datos de un aviso, resuelta sin ejemplos.

```text
Usa solo el texto de este mensaje. Extrae del aviso de Brújula los datos de la lista. Escribe cada uno en su propia línea con su nombre delante. Si un dato no está, escribe "no consta".

Datos: producto, lote, fechas de venta del lote, qué puede hacer el cliente, número de unidades afectadas.

Aviso: El proveedor ha retirado el Hornillo Goriz del lote L-2025-11 por un fallo en la válvula del adaptador, que puede dejar salir gas de más al enroscar el cartucho. El lote se vendió entre el 3 y el 28 de noviembre. Quien tenga un hornillo de ese lote puede traerlo a cualquier tienda y se le cambia por uno de otro lote o se le devuelve el importe, con o sin ticket.
```
