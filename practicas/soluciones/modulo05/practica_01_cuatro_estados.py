"""Solución de la práctica 1 del módulo 5: los cuatro estados de una respuesta.

Esta fichero completa `clasificar(texto)` y pasa todas las comprobaciones:

    python practicas/soluciones/modulo05/practica_01_cuatro_estados.py

El enunciado está en `practicas/modulo05/practica_01_cuatro_estados.py`.
No usa red ni claves de API.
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
    if texto.startswith("Lo siento"):
        return "rechazada"
    try:
        objeto = json.loads(texto)
    except json.JSONDecodeError:
        return "incompleta"
    if not isinstance(objeto, dict):
        return "invalida"
    if set(objeto) != set(REQUERIDAS):
        return "invalida"
    for clave, tipo in REQUERIDAS.items():
        if not isinstance(objeto[clave], tipo):
            return "invalida"
    return "valida"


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