# Entender qué ocupa una petición

Mensajes de esta lección para copiar en un chat (ChatGPT, Claude, Gemini o Copilot).
Cópialos tal cual, en el orden de la lección. La explicación de cada uno
está en el curso; aquí solo van los mensajes.

## Mensaje 1: Primera versión del dato, en prosa, para contar sus tokens.

```text
El cliente puede devolver un producto en los 30 días naturales siguientes a la entrega.
```

## Mensaje 2: Segunda versión del dato, en tabla, para comparar el conteo.

```text
| Producto | Categoría | Precio |
| Botas Aneto | Calzado | 129,90 € |
| Botas Teide | Calzado | 164,50 € |
| Mochila Peñalara 35 L | Mochilas | 84,90 € |
```

## Mensaje 3: Tercera versión del dato, en lista compacta, para cerrar la comparación.

```text
Botas Aneto, calzado, 129,90 euros; Botas Teide, calzado, 164,50 euros; Mochila Peñalara 35 L, mochilas, 84,90 euros.
```

## Mensaje 4: Petición de una respuesta larga, para ver cuánto ocupa más allá de tu mensaje.

```text
Genera un manual de la tienda con cinco secciones. En esta respuesta escribe solo la sección 3, sobre devoluciones.
```

## Mensaje 5: Fórmula del coste, para calcularla tú en el chat.

```text
Coste = (tokens de entrada / 1.000.000 x tarifa de entrada)
      + (tokens de salida / 1.000.000 x tarifa de salida)
```

## Mensaje 6: Par de frases redundante y concisa, para medir los tokens de sobra.

```text
Redundante: Necesito que, por favor, analices el texto y me digas cuál es el sentimiento general del texto.
Conciso: Clasifica el sentimiento del texto como positivo, negativo o neutro.
```

## Mensaje 7: Esqueleto para un texto largo: tarea, documentos y recordatorio.

```text
TAREA: extrae las cláusulas de penalización.
DOCUMENTO 1: [texto]
DOCUMENTO 2: [texto]
RECUERDA: solo las cláusulas de penalización, en una lista numerada con el texto literal.
```
