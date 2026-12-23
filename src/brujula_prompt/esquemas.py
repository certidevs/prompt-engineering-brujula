"""Carga de JSON Schema (``schemas/``) y validación local.

El esquema del proveedor garantiza tipos y forma; las reglas propias de
Brújula se comprueban aparte (negocio.py). Esta validación local es mínima a
propósito (type, required, properties, additionalProperties, items, enum y
algunas restricciones), para que se vea qué comprueba realmente un esquema.
En producción se usaría una librería completa como ``jsonschema``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DIRECTORIO_ESQUEMAS = Path(__file__).resolve().parents[2] / "schemas"

# Palabras del subconjunto que acepta Structured Outputs con strict=true
# (guía oficial: developers.openai.com, «Structured Outputs»).
TIPOS_SOPORTADOS = {"string", "number", "integer", "boolean", "object", "array"}
PALABRAS_NO_SOPORTADAS = {
    "allOf",
    "not",
    "dependentRequired",
    "dependentSchemas",
    "if",
    "then",
    "else",
    "patternProperties",
    "$ref",
}


def cargar(nombre: str) -> dict:
    """Devuelve el esquema ``nombre`` (sin extensión .json)."""
    ruta = DIRECTORIO_ESQUEMAS / f"{nombre}.json"
    if not ruta.exists():
        raise FileNotFoundError(f"esquema inexistente: {ruta.name}")
    return json.loads(ruta.read_text(encoding="utf-8"))


def listar() -> list[str]:
    return sorted(p.stem for p in DIRECTORIO_ESQUEMAS.glob("*.json"))


def validar(objeto: Any, esquema: dict, ruta: str = "$") -> list[str]:
    """Valida ``objeto`` contra ``esquema``; devuelve la lista de errores."""
    errores: list[str] = []
    tipo_esperado = esquema.get("type")
    if tipo_esperado is not None:
        if not _cumple_tipo(objeto, tipo_esperado):
            return [f"{ruta}: se esperaba {tipo_esperado}, llega {type(objeto).__name__}"]

    if "enum" in esquema and objeto not in esquema["enum"]:
        errores.append(f"{ruta}: {objeto!r} no está en enum {esquema['enum']}")

    if isinstance(objeto, dict):
        for campo in esquema.get("required", []):
            if campo not in objeto:
                errores.append(f"{ruta}: falta el campo obligatorio '{campo}'")
        propiedades = esquema.get("properties", {})
        for clave, valor in objeto.items():
            if clave in propiedades:
                errores.extend(validar(valor, propiedades[clave], f"{ruta}.{clave}"))
            elif esquema.get("additionalProperties") is False:
                errores.append(f"{ruta}: campo no previsto '{clave}' (additionalProperties: false)")

    if isinstance(objeto, list) and "items" in esquema:
        for indice, elemento in enumerate(objeto):
            errores.extend(validar(elemento, esquema["items"], f"{ruta}[{indice}]"))

    if isinstance(objeto, str):
        if "minLength" in esquema and len(objeto) < esquema["minLength"]:
            errores.append(f"{ruta}: más corto que minLength {esquema['minLength']}")
        if "maxLength" in esquema and len(objeto) > esquema["maxLength"]:
            errores.append(f"{ruta}: más largo que maxLength {esquema['maxLength']}")

    if isinstance(objeto, (int, float)) and not isinstance(objeto, bool):
        if "minimum" in esquema and objeto < esquema["minimum"]:
            errores.append(f"{ruta}: por debajo de minimum {esquema['minimum']}")
        if "maximum" in esquema and objeto > esquema["maximum"]:
            errores.append(f"{ruta}: por encima de maximum {esquema['maximum']}")

    return errores


def _cumple_tipo(objeto: Any, tipo: str | list) -> bool:
    if isinstance(tipo, list):  # p. ej. ["string", "null"]
        return any(_cumple_tipo(objeto, t) for t in tipo)
    if tipo == "null":
        return objeto is None
    if tipo == "string":
        return isinstance(objeto, str)
    if tipo == "number":
        return isinstance(objeto, (int, float)) and not isinstance(objeto, bool)
    if tipo == "integer":
        return isinstance(objeto, int) and not isinstance(objeto, bool)
    if tipo == "boolean":
        return isinstance(objeto, bool)
    if tipo == "object":
        return isinstance(objeto, dict)
    if tipo == "array":
        return isinstance(objeto, list)
    return False


def lint_strict(esquema: dict, ruta: str = "$") -> list[str]:
    """Avisa de lo que el proveedor rechazará con ``strict: true``.

    Comprueba las palabras del subconjunto no soportado y los requisitos de
    modo estricto (``additionalProperties: false`` y todos los campos en
    ``required``). El proveedor valida de todos modos; esto evita sorpresas.
    """
    problemas: list[str] = []
    if not isinstance(esquema, dict):
        return ["el esquema debe ser un objeto"]
    for palabra in PALABRAS_NO_SOPORTADAS:
        if palabra in esquema:
            problemas.append(f"{ruta}: palabra no soportada por Structured Outputs: '{palabra}'")
    if esquema.get("type") == "object":
        propiedades = esquema.get("properties", {})
        if esquema.get("additionalProperties") is not False:
            problemas.append(f"{ruta}: en modo estricto falta 'additionalProperties': false")
        obligatorios = set(esquema.get("required", []))
        for clave in propiedades:
            if clave not in obligatorios:
                problemas.append(f"{ruta}.{clave}: en modo estricto todo campo va en 'required'")
        for clave, subesquema in propiedades.items():
            problemas.extend(lint_strict(subesquema, f"{ruta}.{clave}"))
    if isinstance(esquema.get("items"), dict):
        problemas.extend(lint_strict(esquema["items"], f"{ruta}.items"))
    for clave, subesquema in esquema.get("properties", {}).items():
        if isinstance(subesquema, dict) and "items" in subesquema:
            problemas.extend(lint_strict(subesquema["items"], f"{ruta}.{clave}.items"))
    return problemas