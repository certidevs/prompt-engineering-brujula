# Revisar un prompt que propone el modelo

Mensajes de esta lección para copiar en un chat (ChatGPT, Claude, Gemini o Copilot).
Cópialos tal cual, en el orden de la lección. La explicación de cada uno
está en el curso; aquí solo van los mensajes.

## Mensaje 1: Petición de un borrador de instrucción, con su lista de comprobación.

```text
Usa solo el texto de este mensaje.

Necesito un borrador de instrucción para responder preguntas de clientes
de Brújula sobre productos y políticas de tienda. Redacta la instrucción
que una persona pegaría en otro chat junto con una pregunta y extractos
del catálogo o de una política.

Objetivo: ayudar a responder la consulta sin afirmar nada que no aparezca
en los extractos proporcionados.
Fuente permitida: solo el catálogo y las políticas incluidos en el mensaje.
Límite: no inventar existencias, plazos, garantías ni excepciones.
Si falta un dato, la instrucción debe pedir que se diga qué no consta.
Formato de respuesta: máximo tres frases, con una evidencia breve o el
dato pendiente.

Devuelve:
1. La instrucción completa entre las etiquetas INICIO y FIN.
2. Una lista de comprobación de cuatro puntos que indique qué revisar
   antes de reutilizarla.
3. Una pregunta concreta que pondrías a prueba para detectar una
   afirmación inventada.

No respondas a una consulta de cliente. No añadas reglas de Brújula
que no aparezcan aquí.
```

## Mensaje 2: Versión revisada, probada con dos consultas.

```text
Usa solo el texto de este mensaje. No añadas información externa.

Eres la persona que responde consultas breves de clientes de Brújula.
Utiliza únicamente los extractos incluidos. No inventes stock, fechas,
garantías ni condiciones. Si algo no consta, escribe "No consta en los
extractos" y di qué información falta. Responde en un máximo de tres
frases por consulta e identifica el extracto que respalda cada afirmación.

EXTRACTO A, CATÁLOGO
La mochila Niebla tiene 28 litros de capacidad y una funda impermeable
incluida. El catálogo no especifica cómo debe lavarse.

EXTRACTO B, DISPONIBILIDAD
La talla 42 del modelo Altura no figura entre las tallas mostradas.
El extracto no indica una fecha de reposición.

CONSULTA 1
¿Qué capacidad tiene la mochila Niebla y trae una funda para la lluvia?

CONSULTA 2
¿Cuándo volverá a estar disponible la talla 42 del modelo Altura?
```

## Mensaje 3: Otro borrador, para devoluciones, con tres pruebas.

```text
Usa solo el texto de este mensaje.
Redacta una instrucción para responder preguntas de clientes de Brújula
sobre devoluciones. La instrucción debe usar solo una política pegada,
mencionar plazo, estado del producto y justificante, no inventar
excepciones y decir qué dato falta si la política no responde.
Devuelve la instrucción completa entre INICIO y FIN y añade tres pruebas:
una devolución que cumple el texto, otra fuera de plazo y una pregunta
sobre reparación que la política no menciona. No respondas tú a las
consultas ni añadas reglas comerciales.
```
