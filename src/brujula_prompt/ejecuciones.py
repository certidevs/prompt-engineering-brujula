"""Guardar una ejecución real en un fichero y volver a leerla sin llamar a la API.

    uv run python -m brujula_prompt benchmarking --proveedor openai --guardar ejecuciones/b.json
    uv run python -m brujula_prompt benchmarking --desde ejecuciones/b.json --caso p3

Así todas las vistas de una comparación hablan de las mismas respuestas: cada
llamada nueva daría otro texto, otros tokens y otra latencia.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from .cliente import (
    RAIZ_REPO,
    ErrorAPI,
    ErrorBrujula,
    EsquemaInvalido,
    Peticion,
    RespuestaIncompleta,
    RespuestaRechazada,
    _error_desde_estado,
    interpretar,
)

# De la respuesta cruda solo se guarda lo que hace falta para releerla.
CLAVES_RESPUESTA = ("status", "model", "output", "usage", "incomplete_details")


def huella(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def commit_actual(directorio: Path = RAIZ_REPO) -> str | None:
    """Commit corto del repositorio; None si no hay Git. Con cambios sin confirmar añade ``+cambios``."""
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=directorio,
                                capture_output=True, text=True, check=True).stdout.strip()
        sucio = subprocess.run(["git", "status", "--porcelain", "--", "prompts", "schemas", "evals", "src"],
                               cwd=directorio, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    return f"{commit}+cambios" if sucio else commit


class ClienteGrabador:
    """Llama con el cliente real y guarda cada respuesta en el fichero de la ejecución."""

    def __init__(self, cliente, ruta: str | Path):
        self.cliente = cliente
        self.ruta = Path(ruta)
        self.modelo = getattr(cliente, "modelo", "gpt-6-luna")
        self.ejecucion = {
            "creada": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "commit": commit_actual(),
            "llamadas": {},
        }

    def llamar(self, peticion: Peticion, fixture: str):
        anotacion = {
            "modelo_pedido": peticion.modelo,
            "esfuerzo": peticion.effort_razonamiento,
            "prompt_sha": huella(peticion.mensajes[0].texto) if peticion.mensajes else None,
            "esquema_sha": huella(json.dumps(peticion.formato["esquema"], sort_keys=True))
            if peticion.formato else None,
        }
        try:
            resultado = self.cliente.llamar(peticion, fixture=fixture)
        except (RespuestaIncompleta, RespuestaRechazada, EsquemaInvalido) as exc:
            self._anotar(fixture, anotacion, respuesta=exc.crudo or {})
            raise
        except ErrorAPI as exc:
            anotacion["error"] = {"estado": exc.estado, "mensaje": str(exc)[:300], "cuerpo": exc.cuerpo}
            self._anotar(fixture, anotacion)
            raise
        anotacion["latencia_seg"] = round(resultado.latencia_seg, 2)
        self._anotar(fixture, anotacion, respuesta=resultado.crudo)
        return resultado

    def _anotar(self, fixture: str, anotacion: dict, respuesta: dict | None = None) -> None:
        if respuesta is not None:
            anotacion["respuesta"] = {k: respuesta[k] for k in CLAVES_RESPUESTA if k in respuesta}
        self.ejecucion["llamadas"][fixture] = anotacion
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self.ruta.write_text(json.dumps(self.ejecucion, ensure_ascii=False, indent=1), encoding="utf-8")


class ClienteEjecucion:
    """Sirve las respuestas de una ejecución guardada; nunca llama a la API."""

    def __init__(self, ruta: str | Path):
        self.ruta = Path(ruta)
        if not self.ruta.is_file():
            raise ErrorBrujula(f"no existe la ejecución guardada {self.ruta}; créala con --guardar")
        self.ejecucion = json.loads(self.ruta.read_text(encoding="utf-8"))
        modelos = [x.get("modelo_pedido") for x in self.ejecucion.get("llamadas", {}).values()]
        self.modelo = modelos[0] if modelos else "gpt-6-luna"

    def llamar(self, peticion: Peticion, fixture: str):
        guardada = self.ejecucion.get("llamadas", {}).get(fixture)
        if guardada is None:
            raise ErrorBrujula(f"la ejecución {self.ruta.name} no contiene la llamada {fixture}")
        if "error" in guardada:
            error = guardada["error"]
            raise _error_desde_estado(error.get("estado"), error.get("mensaje", ""), error.get("cuerpo") or {})
        return interpretar(guardada.get("respuesta") or {}, float(guardada.get("latencia_seg") or 0.0),
                           requiere_json=peticion.formato is not None)
