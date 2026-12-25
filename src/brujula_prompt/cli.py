"""Interfaz de línea de comandos.

    uv run --locked python -m brujula_prompt demo --fixture
    uv run --locked python -m brujula_prompt generacion-json
    uv run --locked python -m brujula_prompt ab-testing --proveedor openai

Un subcomando por lección de los módulos 5, 8 y 11. El proveedor por defecto
es ``fixture``: respuestas reales congeladas, sin red ni clave.
"""

from __future__ import annotations

import argparse
import sys

from . import demos, ejecuciones
from .cliente import ClienteFixture, ClienteOllama, ClienteOpenAI, ErrorBrujula


# Opciones que solo tienen los subcomandos del módulo 8 y que llegan a su función.
OPCIONES_M8 = {
    "metricas-calidad": ("caso",),
    "ab-testing": ("caso", "promptfoo"),
    "benchmarking": ("caso", "repeticiones"),
    "evaluacion-automatizada": ("caso",),
    "optimizacion-iterativa": ("ablacion",),
}


def _cliente(opciones) -> object:
    if getattr(opciones, "desde", None):
        return ejecuciones.ClienteEjecucion(opciones.desde)
    proveedor = getattr(opciones, "proveedor", "fixture")
    if proveedor == "openai":
        cliente = ClienteOpenAI()
    elif proveedor == "ollama":
        es_registro = getattr(opciones, "comando", None) == "prompt-registry" or (
            getattr(opciones, "comando", None) == "demo"
            and getattr(opciones, "leccion", None) == "prompt-registry"
        )
        cliente = ClienteOllama(think=False if es_registro else None)
    else:
        cliente = ClienteFixture()
    if getattr(opciones, "guardar", None):
        return ejecuciones.ClienteGrabador(cliente, opciones.guardar)
    return cliente


def _opciones_m8(subparser, subcomando: str) -> None:
    if subcomando not in OPCIONES_M8:
        return
    fichero = subparser.add_mutually_exclusive_group()
    fichero.add_argument("--guardar", metavar="FICHERO", help="guarda las respuestas de esta ejecución")
    fichero.add_argument("--desde", metavar="FICHERO", help="relee una ejecución guardada, sin llamar a la API")
    extras = OPCIONES_M8[subcomando]
    if "caso" in extras:
        subparser.add_argument("--caso", help="enseña un caso entero (p. ej. c1)")
    if "promptfoo" in extras:
        subparser.add_argument("--promptfoo", metavar="JSON", help="analiza las respuestas de un informe de Promptfoo")
    if "repeticiones" in extras:
        subparser.add_argument("--repeticiones", type=int, help="veces que se repite cada caso")
    if "ablacion" in extras:
        subparser.add_argument("--ablacion", action="store_true", help="prueba cada cambio de v2 por separado")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m brujula_prompt",
        description="Prácticas de Prompt Engineering sobre Brújula (tienda ficticia).",
    )
    subparsers = parser.add_subparsers(dest="comando", required=True)

    demo = subparsers.add_parser("demo", help="ejecuta una demostración o todas")
    demo.add_argument("--leccion", choices=[d[0] for d in demos.DEMOSTRACIONES],
                      help="solo una lección (por defecto, todas en orden)")
    demo.add_argument("--fixture", action="store_true", help="proveedor fixture (por defecto)")
    demo.add_argument("--proveedor", choices=["fixture", "ollama", "openai"], default="fixture")
    demo.add_argument("--consulta", help="consulta ficticia para prompt-registry")
    demo.add_argument("--documento", help="texto fuente ficticio para prompt-registry")
    demo.add_argument("--lista", action="store_true", help="lista las lecciones y sale")

    for subcomando, leccion, _funcion in demos.DEMOSTRACIONES:
        parser_sub = subparsers.add_parser(
            subcomando, help=f"lección {leccion} (módulo {'5' if subcomando in [d[0] for d in demos.DEMOSTRACIONES[:5]] else ('8' if subcomando in [d[0] for d in demos.DEMOSTRACIONES[5:10]] else '11')})"
        )
        parser_sub.add_argument("--fixture", action="store_true", help="proveedor fixture (por defecto)")
        parser_sub.add_argument("--proveedor", choices=["fixture", "ollama", "openai"], default="fixture")
        if subcomando == "prompt-registry":
            parser_sub.add_argument("--consulta", help="consulta ficticia que se compara con ambas versiones")
            parser_sub.add_argument("--documento", help="texto fuente ficticio usado en ambas llamadas")
        _opciones_m8(parser_sub, subcomando)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    opciones = parser.parse_args(argv)

    if opciones.comando == "demo" and getattr(opciones, "lista", False):
        for subcomando, leccion, _ in demos.DEMOSTRACIONES:
            print(f"{subcomando:<26} {leccion}")
        return 0

    try:
        cliente = _cliente(opciones)
        if opciones.comando == "demo":
            if getattr(opciones, "leccion", None):
                extras = {}
                if opciones.leccion == "prompt-registry":
                    extras = {
                        "consulta": getattr(opciones, "consulta", None),
                        "documento": getattr(opciones, "documento", None),
                    }
                texto = demos.ejecutar_demo(opciones.leccion, cliente, **extras)
            else:
                texto = demos.demo_completa(cliente)
        else:
            extras = {n: getattr(opciones, n) for n in OPCIONES_M8.get(opciones.comando, ())}
            if opciones.comando == "prompt-registry":
                extras.update({
                    "consulta": getattr(opciones, "consulta", None),
                    "documento": getattr(opciones, "documento", None),
                })
            texto = demos.ejecutar_demo(opciones.comando, cliente, **extras)
        print(texto)
        return 0
    except ErrorBrujula as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
