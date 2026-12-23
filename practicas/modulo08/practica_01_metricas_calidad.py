"""Práctica 1 del módulo 8: la métrica de calidad de un conjunto.

Enunciado
    El módulo 8 mide la calidad de un prompt con un conjunto de casos. Cada
    caso tiene un veredicto esperado y el veredicto que produjo el prompt.
    Completa la función `resumir(casos)` para que devuelva un diccionario con
    el total, los aciertos, la exactitud y los ids fallidos.

Claves del diccionario que debe devolver `resumir`
    "total"     número de casos
    "aciertos"  casos cuyo veredicto obtenido coincide con el esperado
    "exactitud" aciertos divididos por total, redondeado a 2 decimales;
                si no hay casos, 0.0 (no debe dividir entre cero)
    "fallidos"  lista, en el orden del conjunto, de los ids de los casos
                que no coinciden

Cómo resolverla
    Completa `resumir` en este fichero (la función marcada con TODO) y
    ejecuta:

        python practicas/modulo08/practica_01_metricas_calidad.py

    El programa sale con código 1 mientras la práctica no esté resuelta y
    con código 0 cuando todas las comprobaciones pasan. La solución completa
    está en
    `practicas/soluciones/modulo08/practica_01_metricas_calidad.py`.

Esta práctica no usa red ni claves de API.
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
    # TODO: sustituye esta línea por tu código.
    raise NotImplementedError(
        "resumir(casos) aún no está implementada: "
        "devuelve total, aciertos, exactitud y fallidos"
    )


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