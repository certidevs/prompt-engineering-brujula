# Pedir una propuesta de código y revisarla sin programar

Mensajes de esta lección para copiar en un chat (ChatGPT, Claude, Gemini o Copilot).
Cópialos tal cual, en el orden de la lección. La explicación de cada uno
está en el curso; aquí solo van los mensajes.

## Mensaje 1: Requisitos numerados para pedir la propuesta de código.

```text
Usa solo el texto de este mensaje. Brújula, una tienda ficticia de material de montaña, quiere una mejora pequeña en su catálogo: filtrar los productos por precio máximo. Yo no programo y no quiero que ejecutes nada.

ENTRADA
Una lista de productos con nombre y precio, y el precio máximo que escribe el cliente. Ejemplo: Zapatillas Cares 89,95; Zapatillas Ordesa 109,00; Botas Aneto 129,90; Botas Teide 164,50.

REQUISITOS
R1: solo salen los productos con precio igual o inferior al máximo.
R2: el resultado va de menor a mayor precio.
R3: si el máximo es negativo o no es un número, sale un aviso, nunca una lista vacía sin más.

QUÉ ENTREGAS
(1) La propuesta en Python: una sola función de menos de 20 líneas.
(2) Una tabla con las columnas Prueba, Entrada, Resultado esperado y Requisito, con tres pruebas.
(3) Dos límites que la persona programadora debe revisar antes de usarla.
```

## Mensaje 2: Dos requisitos nuevos y una prueba por requisito.

```text
R4: si ningún producto cumple, sale el mensaje "No hay productos por ese precio". R5: el cliente puede escribir el máximo con punto de millar. Actualiza la función y añade una prueba para cada requisito.
```

## Mensaje 3: Revisión de un fragmento con problemas de seguridad.

```text
Usa solo el texto de este mensaje. Revisa este fragmento y explícamelo en lenguaje corriente. Ordena los problemas en crítico, alto y menor. Para cada uno di qué puede pasar y qué pregunta debo hacer a la persona programadora. No ejecutes nada.

CLAVE = "contraseña123"

def buscar(conexion, nombre):
    consulta = "SELECT * FROM productos WHERE nombre = '" + nombre + "'"
    return conexion.execute(consulta).fetchall()
```
