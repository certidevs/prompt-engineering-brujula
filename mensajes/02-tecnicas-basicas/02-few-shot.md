# Few-shot: dar ejemplos que aclaran el límite

Mensajes de esta lección para copiar en un chat (ChatGPT, Claude, Gemini o Copilot).
Cópialos tal cual, en el orden de la lección. La explicación de cada uno
está en el curso; aquí solo van los mensajes.

## Mensaje 1: Clasificación sin ejemplos, como línea base.

```text
Usa solo el texto de este mensaje. Clasifica cada mensaje nuevo de un cliente de Brújula, una tienda de material de montaña, como RECLAMACIÓN o PREGUNTA.

Responde con una línea por mensaje: número, categoría y el rasgo del mensaje que la decide.

Mensaje 1: ¿Por qué me habéis descontado 4,95 € de la devolución si las botas me llegaron con la suela despegada?
Mensaje 2: ¿La garantía cubre una cremallera rota?
Mensaje 3: Llevo una semana sin saber nada de mi pedido. ¿Está en camino?
```

## Mensaje 2: La misma clasificación con dos ejemplos dentro del mensaje.

```text
Usa solo el texto de este mensaje. Clasifica cada mensaje nuevo de un cliente de Brújula, una tienda de material de montaña, como RECLAMACIÓN o PREGUNTA.

Ejemplo A: La mochila me llegó con la cremallera rota. Categoría: RECLAMACIÓN
Ejemplo B: ¿Tenéis las botas Aneto en el número 42? Categoría: PREGUNTA

Responde con una línea por mensaje: número, categoría y el rasgo del mensaje que la decide.

Mensaje 1: ¿Por qué me habéis descontado 4,95 € de la devolución si las botas me llegaron con la suela despegada?
Mensaje 2: ¿La garantía cubre una cremallera rota?
Mensaje 3: Llevo una semana sin saber nada de mi pedido. ¿Está en camino?
```

## Mensaje 3: Ejemplo adicional para el caso que está en la frontera.

```text
Ejemplo C: Hace diez días que pedí unos bastones y no sé nada de ellos. ¿Dónde están? Categoría: RECLAMACIÓN
```

## Mensaje 4: Pareo de ejemplos para enseñar qué escribir cuando falta un dato.

```text
Usa solo el texto de este mensaje. Extrae producto y talla de cada pedido.

Pedido: Quiero las botas Teide en el 43. Producto: botas Teide. Talla: 43
Pedido: Me interesa la mochila Peñalara 35 L. Producto: mochila Peñalara 35 L. Talla: no consta

Pedido: Ponme las zapatillas Ordesa, las impermeables.
```
