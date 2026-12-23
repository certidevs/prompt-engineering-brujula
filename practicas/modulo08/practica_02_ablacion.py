"""Práctica 2 del módulo 8: la ablación, qué cambio ayudó de verdad.

Enunciado
    La versión 2 de un prompt mete varios cambios a la vez. Para saber cuál
    ayuda, se prueba cada cambio por separado (ablación): cada variante es la
    versión base con un solo cambio. Completa la función `ablacion(base,
    variantes)` para que devuelva las mejoras y regresiones de cada variante
    y el orden en el que conviene mirarlas.

Formato de los datos
    "base" y cada variante son diccionarios {id_de_caso: acierto}, donde
    acierto es True si la respuesta de ese caso es buena y False si no lo es.
    Todos los diccionarios tienen las mismas claves (los mismos casos).

Qué debe devolver `ablacion`
    Un diccionario con dos claves:
    "detalle"     {nombre: {"mejoras": [...], "regresiones": [...]}} donde
                  "mejoras" son los casos que la variante acierta y la base
                  fallaba, y "regresiones" los casos que la base acertaba y
                  la variante falla; ambas listas en el orden de los casos
    "orden"       nombres de las variantes, de mayor a menor diferencia
                  (mejoras menos regresiones); en empate, por nombre

Cómo resolverla
    Completa `ablacion` en este fichero (la función marcada con TODO) y
    ejecuta:

        python practicas/modulo08/practica_02_ablacion.py

    El programa sale con código 1 mientras la práctica no esté resuelta y
    con código 0 cuando todas las comprobaciones pasan. La solución completa
    está en `practicas/soluciones/modulo08/practica_02_ablacion.py`.

Esta práctica no usa red ni claves de API.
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
    # TODO: sustituye esta línea por tu código.
    raise NotImplementedError(
        "ablacion(base, variantes) aún no está implementada: "
        "devuelve detalle y orden"
    )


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