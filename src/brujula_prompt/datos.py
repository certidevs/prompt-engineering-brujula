"""Carga de los datos sintéticos de Brújula (``datos/``).

Los datos son coherentes con los que recibe el alumno en los zips de la ficha
de diseño (CSV de la tienda, dos políticas y dos presupuestos) y son ficticios.
"""

from __future__ import annotations

import csv
from pathlib import Path

DIRECTORIO_DATOS = Path(__file__).resolve().parents[2] / "datos"


def _ruta(nombre: str) -> Path:
    return DIRECTORIO_DATOS / nombre


def _csv(nombre: str) -> list[dict]:
    with open(_ruta(nombre), encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def productos() -> list[dict]:
    return _csv("productos.csv")


def pedidos() -> list[dict]:
    return _csv("pedidos.csv")


def lineas_pedido() -> list[dict]:
    return _csv("lineas_pedido.csv")


def clientes() -> list[dict]:
    return _csv("clientes.csv")


def pedido(pedido_id: str) -> dict:
    for fila in pedidos():
        if fila["pedido_id"] == str(pedido_id):
            return fila
    raise KeyError(f"pedido inexistente: {pedido_id}")


def lineas_de(pedido_id: str) -> list[dict]:
    producto_por_id = {p["producto_id"]: p for p in productos()}
    resultado = []
    for fila in lineas_pedido():
        if fila["pedido_id"] == str(pedido_id):
            copia = dict(fila)
            producto = producto_por_id.get(fila["producto_id"], {})
            copia["producto"] = producto.get("producto", "?")
            copia["importe"] = round(
                int(fila["unidades"]) * float(fila["precio"]) * (1 - float(fila["descuento"])), 2
            )
            resultado.append(copia)
    return resultado


def importe_pedido(pedido_id: str) -> float:
    return round(sum(linea["importe"] for linea in lineas_de(pedido_id)), 2)


def texto(nombre: str) -> str:
    """Texto de un documento (política o presupuesto)."""
    return _ruta(nombre).read_text(encoding="utf-8")


def politica(version: int) -> str:
    return texto(f"politica-devoluciones-v{version}.txt")


def presupuesto(proveedor: str) -> str:
    return texto(f"presupuesto-{proveedor}.txt")


def documento(nombre: str) -> str:
    """Documento por nombre lógico, para el campo ``fuentes`` de los casos.

    Nombres admitidos: politica-v1, politica-v2, presupuesto-norte,
    presupuesto-sierra, proceso.
    """
    if nombre == "politica-v1":
        return politica(1)
    if nombre == "politica-v2":
        return politica(2)
    if nombre == "presupuesto-norte":
        return presupuesto("norte-express")
    if nombre == "presupuesto-sierra":
        return presupuesto("sierra-cargo")
    if nombre == "proceso":
        return texto("proceso-atencion.txt")
    raise KeyError(f"documento desconocido: {nombre}")


def prefijo_estable() -> str:
    """Prefijo largo y estable para la lección de prompt caching.

    Reúne las dos políticas y el catálogo en un único texto que no cambia
    entre consultas. Debe ocupar al menos 1.024 tokens visibles para que la
    caché de OpenAI lo contable (a partir de GPT-5.6); si no aparece
    ``cached_tokens`` en la respuesta, no se promete ahorro.
    """
    partes = [
        politica(1),
        "",
        politica(2),
        "",
        texto("proceso-atencion.txt"),
        "",
        "Catálogo de productos (id;producto;categoria;precio;coste):",
    ]
    for producto in productos():
        partes.append(
            ";".join(
                [
                    producto["producto_id"],
                    producto["producto"],
                    producto["categoria"],
                    producto["precio"],
                    producto["coste"],
                ]
            )
        )
    return "\n".join(partes)