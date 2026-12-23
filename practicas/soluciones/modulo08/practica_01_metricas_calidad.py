"""Solución de la práctica 1 del módulo 8: la métrica de calidad de un conjunto.

Este fichero completa `resumir(casos)` y pasa todas las comprobaciones:

    python practicas/soluciones/modulo08/practica_01_metricas_calidad.py

El enunciado está en `practicas/modulo08/practica_01_metricas_calidad.py`.
No usa red ni claves de API.
"""

from __future__ import annotations

# Cada caso: id, veredicto esperado y veredicto obtenido por el prompt.
CASOS = [
    {"id": "c1", "esperado": "aceptar", "obtenido": "aceptar"},
    {"id": "c2", "esperado": "rechazar", "obtenido": "aceptar"},
    {"id": "c3", "esperado": "aceptar", "obtenido": "aceptar"},
    {"id": "c4", "esperado": "rechazar", "obtenido": "rechazar"},
    {"id": "c5", "esperado": "informar", "obtenido": "informar"},
    {"id": "c6", "esperado": "aceptar", "obtenido": "rechazar"},
]

RESUMEN_ESPERADO = {
    "total": 6,
    "aciertos": 4,
    "exactitud": 0.67,
    "fallidos": ["c2", "c6"],
}


def resumir(casos: list[dict]) -> dict:
    """Devuelve total, aciertos, exactitud y fallidos del conjunto."""
    total = len(casos)
    aciertos = sum(1 for caso in casos if caso["esperado"] == caso["obtenido"])
    fallidos = [caso["id"] for caso in casos if caso["esperado"] != caso["obtenido"]]
    exactitud = round(aciertos / total, 2) if total else 0.0
    return {"total": total, "aciertos": aciertos, "exactitud": exactitud, "fallidos": fallidos}


def comprobar() -> int:
    fallos: list[str] = []

    def caso(nombre: str, obtenido, esperado) -> None:
        if obtenido != esperado:
            fallos.append(f"en {nombre!r} se esperaba {esperado!r} y se obtuvo {obtenido!r}")

    try:
        caso("resumen del conjunto", resumir(CASOS), RESUMEN_ESPERADO)
    except NotImplementedError as exc:
        fallos.append(f"FALTA implementar: {exc}")
    except Exception as exc:  # un error sin control también cuenta como fallo
        fallos.append(f"ERROR inesperado con el conjunto: {exc!r}")
    try:
        caso("conjunto vacío", resumir([]), {"total": 0, "aciertos": 0, "exactitud": 0.0, "fallidos": []})
    except NotImplementedError:
        pass  # ya está reportado arriba
    except Exception as exc:
        fallos.append(f"ERROR inesperado con el conjunto vacío: {exc!r}")

    if fallos:
        print("La práctica aún no pasa:")
        for fallo in fallos:
            print(f"  - {fallo}")
        print(f"\n{len(fallos)} comprobaciones sin resolver.")
        return 1
    print("Todas las comprobaciones pasan: la métrica está bien calculada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(comprobar())