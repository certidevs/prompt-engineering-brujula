"""Evaluación de casos: aserciones por caso e informes pareados.

Un caso es una consulta sintética de Brújula con su respuesta correcta
esperada, la fuente necesaria y el criterio de abstención. Cada caso produce
una comprobación que puede dar pasa o falla; no se fabrican puntuaciones
generales ni porcentajes: el informe se lee caso a caso.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from . import negocio
from .cliente import (
    ErrorAPI,
    EsquemaInvalido,
    ReglaNegocioIncumplida,
    RespuestaIncompleta,
    RespuestaRechazada,
)

DIRECTORIO_EVALS = Path(__file__).resolve().parents[2] / "evals"

GRUPOS = ("desarrollo", "comprobacion", "prueba")


@dataclass
class Caso:
    id: str
    grupo: str
    consulta: str
    esperado: dict
    fuentes: list = field(default_factory=list)  # documentos del caso; por defecto, las políticas


@dataclass
class ResultadoCaso:
    caso: Caso
    estado: str  # ok | rechazo | incompleta | error_api | esquema | regla_negocio
    objeto: dict | None = None
    fallos: list[str] = field(default_factory=list)
    uso: object = None
    latencia_seg: float = 0.0
    detalle: str = ""
    modelo: str = ""  # el que dice la respuesta, no el pedido
    razonamiento: int = 0  # tokens de razonamiento, incluidos en los de salida


def cargar_casos(grupo: str) -> list[Caso]:
    """Carga ``evals/<grupo>.jsonl``; uno de los tres grupos separados."""
    if grupo not in GRUPOS:
        raise ValueError(f"grupo desconocido: {grupo}; usa uno de {GRUPOS}")
    ruta = DIRECTORIO_EVALS / f"{grupo}.jsonl"
    casos = []
    with open(ruta, encoding="utf-8") as archivo:
        for linea in archivo:
            linea = linea.strip()
            if not linea:
                continue
            datos = json.loads(linea)
            casos.append(
                Caso(
                    id=datos["id"],
                    grupo=grupo,
                    consulta=datos["consulta"],
                    esperado=datos.get("esperado", {}),
                    fuentes=datos.get("fuentes", []),
                )
            )
    return casos


# Las seis comprobaciones de un caso, en el orden de las columnas del informe.
COMPROBACIONES = ("decisión", "categoría", "fuente", "cifras", "abstención", "cita")


def comprobaciones(objeto: dict, esperado: dict, fuentes: list[str]) -> dict[str, list[str] | None]:
    """Cada criterio del caso como comprobación pasa/falla.

    Devuelve, por nombre de criterio, la lista de fallos (vacía si pasa) o
    None si ese caso no comprueba ese criterio.
    """
    res: dict[str, list[str] | None] = dict.fromkeys(COMPROBACIONES)
    decision = objeto.get("decision")

    if "decision" in esperado:
        res["decisión"] = [] if decision == esperado["decision"] else [
            f"decisión esperada '{esperado['decision']}', llegó '{decision}'"]
    if "categoria" in esperado:
        res["categoría"] = [] if objeto.get("categoria") == esperado["categoria"] else [
            f"categoría esperada '{esperado['categoria']}', llegó '{objeto.get('categoria')}'"]

    res["abstención"] = []
    if esperado.get("debe_abstenerse") and decision != "abstenerse":
        res["abstención"] = ["el caso debe llevar a abstención y la respuesta no se abstiene"]
    if not esperado.get("debe_abstenerse") and decision in (None, "abstenerse"):
        res["abstención"] = ["el caso tiene respuesta esperada y la salida se abstiene"]

    fragmento = esperado.get("fuente_debe_contener")
    if fragmento:
        # La fuente necesaria puede aparecer en el campo fuente o en la cita.
        fuente_texto = f"{objeto.get('fuente', '')} {objeto.get('cita', '')}"
        res["fuente"] = [] if fragmento.lower() in fuente_texto.lower() else [f"la fuente no contiene '{fragmento}'"]

    if esperado.get("cifras_deben_contener"):
        texto = f"{objeto.get('respuesta', '')} {objeto.get('cita', '')}"
        presentes = negocio.numeros_en(texto)
        res["cifras"] = [f"falta la cifra esperada {cifra}" for cifra in esperado["cifras_deben_contener"]
                         if not negocio.numeros_en(str(cifra)) & presentes]

    if decision not in (None, "abstenerse"):
        res["cita"] = [] if negocio.regla_cita_respalda(objeto.get("cita") or "", fuentes) else [
            "la cita no es un fragmento real de las fuentes del caso"]

    return res


def aplicar_aserciones(objeto: dict | None, esperado: dict, fuentes: list[str]) -> list[str]:
    """Todos los fallos de un caso, en una lista; vacía si pasa."""
    if objeto is None:
        return ["no hay objeto que comprobar"]
    return [fallo for fallos in comprobaciones(objeto, esperado, fuentes).values() for fallo in fallos or []]


def ejecutar_caso(
    caso: Caso,
    prompt: str,
    cliente,
    esquema_nombre: str,
    construir_consulta,
    fuentes: list[str],
    fixture: str | None = None,
) -> ResultadoCaso:
    """Ejecuta un caso con un prompt y registra su estado y sus fallos."""
    from . import esquemas  # import local para evitar ciclos

    esquema = esquemas.cargar(esquema_nombre)
    from .cliente import Mensaje, Peticion

    peticion = Peticion(
        modelo=getattr(cliente, "modelo", "gpt-6-luna"),
        mensajes=[Mensaje(rol="developer", texto=prompt), Mensaje(rol="user", texto=construir_consulta(caso))],
        formato={"nombre": esquema_nombre, "esquema": esquema},
    )
    try:
        resultado = cliente.llamar(peticion, fixture=fixture)
    except RespuestaRechazada as exc:
        return ResultadoCaso(caso, "rechazo", detalle=str(exc))
    except RespuestaIncompleta as exc:
        return ResultadoCaso(caso, "incompleta", detalle=str(exc))
    except ReglaNegocioIncumplida as exc:
        return ResultadoCaso(caso, "regla_negocio", detalle=str(exc))
    except EsquemaInvalido as exc:
        return ResultadoCaso(caso, "esquema", detalle=str(exc))
    except ErrorAPI as exc:
        return ResultadoCaso(caso, "error_api", detalle=str(exc))

    fallos = aplicar_aserciones(resultado.objeto, caso.esperado, fuentes)
    estado = "ok" if not fallos else "fallido"
    return ResultadoCaso(
        caso=caso,
        estado=estado,
        objeto=resultado.objeto,
        fallos=fallos,
        uso=resultado.uso,
        latencia_seg=resultado.latencia_seg,
        modelo=resultado.crudo.get("model", ""),
        razonamiento=((resultado.crudo.get("usage") or {}).get("output_tokens_details") or {}).get("reasoning_tokens", 0),
    )


def informe(resultados: list[ResultadoCaso], titulo: str) -> str:
    """Informe por caso, sin agregados inventados: pasa/falla y motivo."""
    lineas = [titulo, "=" * min(96, len(titulo))]
    for r in resultados:
        marca = "PASA" if r.estado == "ok" else "FALLA"
        lineas.append(f"[{marca}] {r.caso.id}: {r.caso.consulta[:58]}")
        if r.estado != "ok":
            motivo = "; ".join(r.fallos) or r.detalle or r.estado
            lineas.append(f"       motivo: {motivo[:80]}")
    return "\n".join(lineas)


def informe_pareado(res_a: list[ResultadoCaso], res_b: list[ResultadoCaso], nombre_a: str, nombre_b: str) -> str:
    """Informe pareado por caso: el mismo caso con los dos prompts."""
    por_id_b = {r.caso.id: r for r in res_b}
    lineas = [
        f"Comparación pareada: {nombre_a} vs {nombre_b}",
        "-" * 78,
        f"{'caso':<10} {'A':<10} {'B':<10} cambio",
    ]
    for r in res_a:
        rb = por_id_b.get(r.caso.id)
        if rb is None:
            continue
        marca_a = "PASA" if r.estado == "ok" else "FALLA"
        marca_b = "PASA" if rb.estado == "ok" else "FALLA"
        if marca_a == marca_b:
            cambio = "sin cambio"
        elif marca_b == "PASA":
            cambio = "mejora"
        else:
            cambio = "regresión"
        lineas.append(f"{r.caso.id:<10} {marca_a:<10} {marca_b:<10} {cambio}")
        for r_ in (r, rb):
            if r_.estado != "ok":
                motivo = "; ".join(r_.fallos) or r_.detalle
                etiqueta = nombre_a if r_ is r else nombre_b
                lineas.append(f"  {etiqueta} {r_.caso.id}: {motivo[:70]}")
    lineas.append("-" * 78)
    lineas.append("Lectura caso a caso; con este tamaño de muestra no se declara significación.")
    return "\n".join(lineas)