"""Práctica 1 del módulo 5: los cuatro estados de una respuesta.

Enunciado
    Una aplicación que llama a un modelo debe tratar por separado cuatro
    situaciones: que el modelo se niegue, que la respuesta llegue incompleta,
    que sea JSON válido pero no cumpla lo que se le pidió y que sea una
    respuesta válida. Completa la función `clasificar(texto)` para que
    devuelva el estado de cada respuesta de `DATOS`.

Estados que puede devolver `clasificar`
    "valida"     el texto es un objeto JSON con las claves de `REQUERIDAS`
                 y con el tipo correcto en cada una
    "invalida"   el texto es JSON válido, pero falta alguna clave, sobra
                 alguna o el tipo de un valor no es el correcto
    "incompleta" el texto no es JSON válido (fue cortado, por ejemplo)
    "rechazada"  el modelo se niega a responder (empieza por "Lo siento")

Cómo resolverla
    Completa `clasificar` en este fichero (la función marcada con TODO) y
    ejecuta:

        python practicas/modulo05/practica_01_cuatro_estados.py

    El programa termina con mensajes claros y sale con código 1 mientras la
    práctica no esté resuelta; cuando todas las comprobaciones pasan, sale
    con código 0. La solución completa está en
    `practicas/soluciones/modulo05/practica_01_cuatro_estados.py`.

Esta práctica no usa red ni claves de API.
"""

from __future__ import annotations

import json

# Claves que debe tener una respuesta válida y su tipo.
REQUERIDAS = {"pedido": str, "decision": str, "fuente": str}

# Cada caso: (estado esperado, texto que devuelve el modelo).
DATOS = [
    ("valida", '{"pedido": "50902", "decision": "aceptar", "fuente": "politica, apartado 1"}'),
    ("rechazada", "Lo siento, no puedo ayudarte a tomar esta decisión."),
    ("incompleta", '{"pedido": "50902", "decision": "aceptar"'),
    ("invalida", '{"pedido": "50902", "decision": 7, "fuente": "politica, apartado 1"}'),
    ("invalida", '{"pedido": "50902", "decision": "aceptar"}'),
    ("invalida", '["50902", "aceptar", "politica"]'),
]


def clasificar(texto: str) -> str:
    """Devuelve "valida", "invalida", "incompleta" o "rechazada"."""
    # TODO: sustituye esta línea por tu código.
    raise NotImplementedError(
        "clasificar(texto) aún no está implementada: "
        "devuelve valida, invalida, incompleta o rechazada"
    )


def comprobar() -> int:
    fallos: list[str] = []
    for esperado, texto in DATOS:
        try:
            obtenido = clasificar(texto)
        except NotImplementedError as exc:
            fallos.append(f"FALTA implementar: {exc}")
            continue
        except Exception as exc:  # un error sin control también cuenta como fallo
            fallos.append(f"ERROR inesperado con {texto!r}: {exc!r}")
            continue
        if obtenido != esperado:
            fallos.append(
                f"con la respuesta {texto!r} se esperaba {esperado!r} "
                f"y se obtuvo {obtenido!r}"
            )
    if fallos:
        print("La práctica aún no pasa:")
        for fallo in fallos:
            print(f"  - {fallo}")
        print(f"\n{len(fallos)} comprobaciones sin resolver.")
        return 1
    print("Todas las comprobaciones pasan: los cuatro estados están bien clasificados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(comprobar())