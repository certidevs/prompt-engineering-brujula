# Elegir una herramienta por el dato que falta

Mensajes de esta lección para copiar en un chat (ChatGPT, Claude, Gemini o Copilot).
Cópialos tal cual, en el orden de la lección. La explicación de cada uno
está en el curso; aquí solo van los mensajes.

## Mensaje 1: Cinco mensajes y tres herramientas: elegir una opción por mensaje.

```text
Usa solo el texto de este mensaje. No busques en la web ni ejecutes nada: solo propón.
Trabajas en la atención al cliente de Brújula, una tienda ficticia de material de montaña. Tienes tres herramientas:
consultar_pedido(numero_pedido): estado y entrega de un pedido ya hecho. No busca productos ni explica políticas.
buscar_producto(nombre): precio y existencias del catálogo. No sabe nada de pedidos.
consultar_politica(tema): texto de la política de devoluciones o de envíos. No mira pedidos concretos.
Para cada mensaje elige una sola opción: una herramienta, preguntar (falta un dato obligatorio) o ninguna.
Envía solo los datos que la herramienta necesita.
Mensaje A: Soy Ana, vivo en Zaragoza y mi teléfono es 600 000 000. ¿Dónde está mi pedido 50902?
Mensaje B: ¿Cuánto cuestan las botas Aneto?
Mensaje C: ¿Dónde está mi paquete?
Mensaje D: ¡Gracias, ya me ha llegado todo!
Mensaje E: ¿Cuántos días tengo para devolver una chaqueta?
Responde solo con una tabla: Mensaje, Opción, Datos que envías y Motivo en una frase.
```

## Mensaje 2: Las mismas consultas con descripciones vagas de herramienta.

```text
Usa solo el texto de este mensaje. No busques en la web ni ejecutes nada: solo propón.
Tienes dos herramientas:
consultar_datos(texto): consulta datos de la tienda.
buscar(texto): busca información.
Mensaje A: Soy Ana, vivo en Zaragoza y mi teléfono es 600 000 000. ¿Dónde está mi pedido 50902?
Mensaje E: ¿Cuántos días tengo para devolver una chaqueta?
Para cada mensaje di qué herramienta llamas y el texto exacto que le pasas. Responde solo con una tabla: Mensaje, Herramienta, Texto que envías y Duda que te queda.
```

## Mensaje 3: Ejemplos para los casos dudosos, para añadir a la descripción.

```text
Ejemplos:
"¿Cuándo cierra la tienda?" -> ninguna: el horario no está en ninguna herramienta, di que no lo sabes.
"Quiero mis botas" -> preguntar: falta saber si es un pedido hecho o un producto del catálogo.
"Mi pedido 50902 no llega y quiero devolverlo" -> consultar_pedido primero; la devolución depende de si ya se entregó.
```
