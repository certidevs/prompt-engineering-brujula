"""Práctica 2 del módulo 5: las reglas de negocio de un presupuesto.

Enunciado
    Un presupuesto llega como un diccionario, igual que el JSON que devuelve
    un modelo. El esquema garantiza los tipos, pero las reglas de negocio no
    viven en el esquema: hay que comprobarlas aparte. Completa la función
    `problemas(datos)` para que devuelva la lista de reglas incumplidas;
    lista vacía significa que el presupuesto es válido.

Reglas que debe comprobar `problemas`
    1. Las claves son exactamente {"empresa", "base", "iva", "total"}.
       Falta o sobra una clave: un problema por cada clave afectada.
    2. "base" e "iva" son números mayores o iguales que 0.
    3. "total" es base + iva, con una tolerancia de 0,01 euros.

Mensajes exactos que debe devolver (el comprobador los compara tal cual)
    "falta la clave <nombre>"
    "sobra la clave <nombre>"
    "base debe ser un número mayor o igual que 0"
    "iva debe ser un número mayor o igual que 0"
    "total no cuadra: debe ser base + iva"

Cómo resolverla
    Completa `problemas` en este fichero (la función marcada con TODO) y
    ejecuta:

        python practicas/modulo05/practica_02_reglas_presupuesto.py

    El programa sale con código 1 mientras la práctica no esté resuelta y
    con código 0 cuando todas las comprobaciones pasan. La solución completa
    está en `practicas/soluciones/modulo05/practica_02_reglas_presupuesto.py`.

Esta práctica no usa red ni claves de API.
"""

from __future__ import annotations

# Cada caso: (nombre del caso, datos, problemas esperados).
DATOS = [
    (
        "presupuesto válido",
        {"empresa": "Norte Express", "base": 14400.0, "iva": 3024.0, "total": 17424.0},
        [],
    ),
    (
        "base negativa",
        {"empresa": "Sierra Cargo", "base": -100.0, "iva": 21.0, "total": -79.0},
        ["base debe ser un número mayor o igual que 0"],
    ),
    (
        "total que no cuadra",
        {"empresa": "Norte Express", "base": 100.0, "iva": 21.0, "total": 150.0},
        ["total no cuadra: debe ser base + iva"],
    ),
    (
        "falta la clave iva",
        {"empresa": "Sierra Cargo", "base": 100.0, "total": 121.0},
        ["falta la clave iva"],
    ),
    (
        "sobra una clave y falta otra",
        {"empresa": "Norte Express", "base": 100.0, "iva": 21.0, "notas": "urgente"},
        ["falta la clave total", "sobra la clave notas"],
    ),
]


def problemas(datos: dict) -> list[str]:
    """Devuelve la lista de reglas incumplidas; vacía si todo es correcto."""
    # TODO: sustituye esta línea por tu código.
    raise NotImplementedError(
        "problemas(datos) aún no está implementada: "
        "devuelve la lista de reglas incumplidas"
    )


def comprobar() -> int:
    fallos: list[str] = []
    for nombre, datos, esperados in DATOS:
        try:
            obtenidos = problemas(datos)
        except NotImplementedError as exc:
            fallos.append(f"FALTA implementar: {exc}")
            continue
        except Exception as exc:  # un error sin control también cuenta como fallo
            fallos.append(f"ERROR inesperado con {nombre!r}: {exc!r}")
            continue
        if sorted(obtenidos) != sorted(esperados):
            fallos.append(
                f"con el caso {nombre!r} se esperaba {sorted(esperados)} "
                f"y se obtuvo {sorted(obtenidos)}"
            )
    if fallos:
        print("La práctica aún no pasa:")
        for fallo in fallos:
            print(f"  - {fallo}")
        print(f"\n{len(fallos)} comprobaciones sin resolver.")
        return 1
    print("Todas las comprobaciones pasan: las reglas de negocio están bien aplicadas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(comprobar())