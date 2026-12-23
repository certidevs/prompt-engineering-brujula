"""Solución de la práctica 2 del módulo 8: la ablación, qué cambio ayudó de verdad.

Este fichero completa `ablacion(base, variantes)` y pasa todas las
comprobaciones:

    python practicas/soluciones/modulo08/practica_02_ablacion.py

El enunciado está en `practicas/modulo08/practica_02_ablacion.py`.
No usa red ni claves de API.
"""

from __future__ import annotations

CASOS = ["c1", "c2", "c3", "c4"]

BASE = {"c1": True, "c2": False, "c3": True, "c4": False}

VARIANTES = {
    "cita": {"c1": True, "c2": True, "c3": True, "c4": False},
    "politica": {"c1": False, "c2": False, "c3": True, "c4": False},
    "abstencion": {"c1": True, "c2": False, "c3": True, "c4": True},
}

DETALLE_ESPERADO = {
    "detalle": {
        "cita": {"mejoras": ["c2"], "regresiones": []},
        "politica": {"mejoras": [], "regresiones": ["c1"]},
        "abstencion": {"mejoras": ["c4"], "regresiones": []},
    },
    # diferencia: cita +1, politica -1, abstencion +1; empate por nombre.
    "orden": ["abstencion", "cita", "politica"],
}


def ablacion(base: dict, variantes: dict) -> dict:
    """Devuelve el detalle de mejoras y regresiones y el orden de variantes."""
    detalle: dict[str, dict] = {}
    for nombre, resultado in variantes.items():
        mejoras = [caso for caso in base if not base[caso] and resultado.get(caso)]
        regresiones = [caso for caso in base if base[caso] and not resultado.get(caso)]
        detalle[nombre] = {"mejoras": mejoras, "regresiones": regresiones}

    def diferencia(nombre: str) -> int:
        return len(detalle[nombre]["mejoras"]) - len(detalle[nombre]["regresiones"])

    orden = sorted(detalle, key=lambda nombre: (-diferencia(nombre), nombre))
    return {"detalle": detalle, "orden": orden}


def comprobar() -> int:
    fallos: list[str] = []
    try:
        obtenido = ablacion(BASE, VARIANTES)
    except NotImplementedError as exc:
        fallos.append(f"FALTA implementar: {exc}")
        obtenido = None
    except Exception as exc:  # un error sin control también cuenta como fallo
        fallos.append(f"ERROR inesperado: {exc!r}")
        obtenido = None
    if obtenido is not None and obtenido != DETALLE_ESPERADO:
        fallos.append(f"se esperaba {DETALLE_ESPERADO!r} y se obtuvo {obtenido!r}")
    if fallos:
        print("La práctica aún no pasa:")
        for fallo in fallos:
            print(f"  - {fallo}")
        print(f"\n{len(fallos)} comprobaciones sin resolver.")
        return 1
    print("Todas las comprobaciones pasan: la ablación está bien calculada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(comprobar())