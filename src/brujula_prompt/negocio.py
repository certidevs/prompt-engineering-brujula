"""Reglas de negocio de Brújula que el esquema no puede expresar.

Un esquema JSON valida tipos y forma; aquí se comprueba lo que depende de los
datos de la tienda: que una cifra tenga respaldo en el documento fuente y que
las citas sean fragmentos reales. Si alguna regla falla se lanza
``ReglaNegocioIncumplida`` con la lista de reglas incumplidas.
"""

from __future__ import annotations

import re

from .cliente import ReglaNegocioIncumplida

_REGEX_NUMERO = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?")


def _a_float(texto: str) -> float:
    """Convierte '14.400', '3,50', '129.9' a float trat ',' como decimal."""
    limpio = texto.strip()
    if "," in limpio and "." in limpio:
        # El separador de miles es el que aparece antes de la coma.
        if limpio.rfind(",") > limpio.rfind("."):
            limpio = limpio.replace(".", "").replace(",", ".")
        else:
            limpio = limpio.replace(",", "")
    elif "," in limpio:
        limpio = limpio.replace(",", ".")
    elif limpio.count(".") == 1 and len(limpio.split(".")[1]) == 3 and limpio.split(".")[0].isdigit() and len(limpio.split(".")[0]) <= 3:
        limpio = limpio.replace(".", "")  # 14.400 -> miles
    return float(limpio)


def numeros_en(texto: str) -> set[float]:
    """Números presentes en un texto, normalizados (14.400 == 14400.0)."""
    resultado = set()
    for match in _REGEX_NUMERO.finditer(texto or ""):
        try:
            resultado.add(_a_float(match.group()))
        except ValueError:
            continue
    return resultado


_REGEX_IMPORTE = re.compile(rf"({_REGEX_NUMERO.pattern})\s*(?:€|euros?\b|EUR\b)")


def importes_en(texto: str) -> set[float]:
    """Importes en euros de un texto: '14.400 €' cuenta; '2.400 envíos' no."""
    return {_a_float(m) for m in _REGEX_IMPORTE.findall(texto or "")}


def _normaliza_espacios(texto: str) -> str:
    return re.sub(r"\s+", " ", texto or "").strip()


def _fragmentos_de_cita(cita: str) -> list[str]:
    """Descompone una cita en fragmentos que deben ser literales.

    Orden: fragmentos explícitos entre comillas latinas («…» o “…”); si no
    hay, fragmentos separados por omitidas ([...]), saltos de línea o
    fronteras de frase. Así una cita pegada con varios fragmentos reales
    pasa, y uno inventado no.
    """
    citados = re.findall(r"«(.+?)»", cita) + re.findall(r"\u201c(.+?)\u201d", cita)
    if citados:
        return [c.strip() for c in citados if c.strip()]
    # Los modelos unen dos fragmentos literales con " / ", " | " o punto y coma.
    partes = re.split(r"\[\s*\.\.\.\s*\]|\[\s*…\s*\]|\n+|\s+[/|]\s+|(?<=[.;])\s+", cita)
    return [p.strip() for p in partes if p.strip()]


def regla_cita_respalda(cita: str, fuentes: list[str]) -> bool:
    """La cita debe estar respaldada por fragmentos reales de las fuentes.

    Cada fragmento visible de la cita (comillas, omitidas, frases o líneas)
    debe aparecer literal en alguno de los documentos fuente; una cita
    inventada no pasa.
    """
    if not (cita or "").strip():
        return False
    fragmentos = [_normaliza_espacios(f).rstrip(".;,:") for f in _fragmentos_de_cita(cita)]
    fragmentos = [f for f in fragmentos if f]
    if not fragmentos:
        return False
    fuentes_norm = [_normaliza_espacios(f) for f in fuentes]
    return all(any(fragmento in fuente for fuente in fuentes_norm) for fragmento in fragmentos)


def _cita_contiene(cita: str, valor) -> bool:
    """El valor extraído tiene que verse en el fragmento que lo respalda."""
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return float(valor) in numeros_en(cita)
    return _normaliza_espacios(str(valor)).casefold() in _normaliza_espacios(cita).casefold()


def reglas_decision(objeto: dict, fuentes: list[str]) -> list[str]:
    """Reglas para objetos de decisión (categoría, decisión, fuente, cita).

    Devuelve la lista de reglas incumplidas; lista vacía significa conforme.
    """
    reglas: list[str] = []
    decision = objeto.get("decision")
    cita = objeto.get("cita") or ""
    respuesta = objeto.get("respuesta") or ""

    if decision == "aceptar" and not regla_cita_respalda(cita, fuentes):
        reglas.append(
            "decisión 'aceptar' sin cita respaldada: la cita no aparece en los documentos fuente"
        )

    # Toda cifra monetaria de la respuesta debe tener respaldo en las fuentes.
    cifras_respuesta = numeros_en(respuesta)
    cifras_fuentes = set()
    for fuente in fuentes:
        cifras_fuentes |= numeros_en(fuente)
    sin_respaldo = sorted(c for c in cifras_respuesta if c not in cifras_fuentes)
    if sin_respaldo:
        cifras = ", ".join(f"{c:g}" for c in sin_respaldo)
        reglas.append(f"cifras sin respaldo en la fuente: {cifras}")
    return reglas


def reglas_extraccion(objeto: dict, documento: str) -> list[str]:
    """Cada valor no nulo de una extracción debe citar un fragmento real.

    Convención de Brújula: un campo que el documento marca como ausente
    ("no consta") debe quedar null; el esquema no lo comprueba.
    """
    reglas: list[str] = []
    for campo, dato in objeto.items():
        if not isinstance(dato, dict):
            continue
        valor, cita = dato.get("valor"), dato.get("cita")
        if valor is None:
            continue
        if isinstance(valor, str) and "no consta" in valor.lower():
            reglas.append(
                f"campo '{campo}': el documento marca el campo como ausente y debía quedar null"
            )
            continue
        if not cita or not regla_cita_respalda(str(cita), [documento]):
            reglas.append(f"campo '{campo}': el valor citado no aparece en el documento")
        elif not _cita_contiene(str(cita), valor):
            reglas.append(f"campo '{campo}': la cita no contiene el valor {valor!r}")
    return reglas


def reglas_presupuesto(objeto: dict, documento: str) -> list[str]:
    """Los importes de un presupuesto deben aparecer en el documento fuente.

    Se comprueban los campos numéricos y también los importes escritos en la
    respuesta: un total o una cuota mensual calculados por el modelo no están
    en el documento.
    """
    reglas: list[str] = []
    cifras_documento = importes_en(documento)
    for campo in ("cuota_anual_euros", "implantacion_euros"):
        valor = objeto.get(campo)
        if valor is None:
            continue
        if float(valor) not in cifras_documento:
            reglas.append(f"campo '{campo}': cifra {valor:g} sin respaldo en el documento")
    sobrantes = sorted(importes_en(objeto.get("respuesta") or "") - cifras_documento)
    if sobrantes:
        cifras = ", ".join(f"{c:g}" for c in sobrantes)
        reglas.append(f"respuesta: cifras sin respaldo en el documento: {cifras}")
    return reglas


def validar_o_fallar(reglas: list[str]) -> None:
    """Lanza ``ReglaNegocioIncumplida`` si hay reglas incumplidas."""
    if reglas:
        raise ReglaNegocioIncumplida(reglas)