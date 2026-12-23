"""Solución de la práctica 2 del módulo 5: las reglas de negocio de un presupuesto.

Este fichero completa `problemas(datos)` y pasa todas las comprobaciones:

    python practicas/soluciones/modulo05/practica_02_reglas_presupuesto.py

El enunciado está en `practicas/modulo05/practica_02_reglas_presupuesto.py`.
No usa red ni claves de API.
"""

from __future__ import annotations

CLAVES = {"empresa", "base", "iva", "total"}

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


def _es_numero(valor) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def problemas(datos: dict) -> list[str]:
    """Devuelve la lista de reglas incumplidas; vacía si todo es correcto."""
    salida: list[str] = []
    for clave in sorted(CLAVES - set(datos)):
        salida.append(f"falta la clave {clave}")
    for clave in sorted(set(datos) - CLAVES):
        salida.append(f"sobra la clave {clave}")
    base = datos.get("base")
    iva = datos.get("iva")
    total = datos.get("total")
    if _es_numero(base) and base < 0:
        salida.append("base debe ser un número mayor o igual que 0")
    if _es_numero(iva) and iva < 0:
        salida.append("iva debe ser un número mayor o igual que 0")
    if _es_numero(base) and _es_numero(iva) and _es_numero(total):
        if abs(base + iva - total) > 0.01:
            salida.append("total no cuadra: debe ser base + iva")
    return salida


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