"""Clientes de proveedor: fixture (sin red) y OpenAI API (real).

Las cuatro salidas que una aplicación debe tratar por separado (guia oficial de
Structured Outputs: refusals, incomplete responses, API errors y business
rules) se modelan como excepciones distintas:

- ``RespuestaRechazada``: el modelo se niega (parte ``refusal`` de la salida).
- ``RespuestaIncompleta``: ``status`` es ``incomplete`` (p. ej. max_output_tokens).
- ``ErrorAPI``: error HTTP del proveedor (401, 429, 400 de esquema, 5xx...).
- ``ReglaNegocioIncumplida``: el objeto pasa el esquema pero incumple una
  regla de Brújula que el esquema no expresa (se ve en negocio.py).
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path

import httpx

from .configuracion import modelo_dspy

RAIZ_REPO = Path(__file__).resolve().parents[2]
DIRECTORIO_FIXTURES = RAIZ_REPO / "fixtures"


# ---------------------------------------------------------------------------
# Errores
# ---------------------------------------------------------------------------


class ErrorBrujula(Exception):
    """Error base del repositorio."""


class ErrorAPI(ErrorBrujula):
    """Error devuelto por el proveedor (HTTP o de conexión)."""

    def __init__(self, mensaje: str, estado: int | None = None, cuerpo: dict | None = None):
        super().__init__(mensaje)
        self.estado = estado
        self.cuerpo = cuerpo or {}


class ErrorAutenticacion(ErrorAPI):
    """401: la clave falta o no vale. Nunca se imprime la clave."""


class ErrorLimite(ErrorAPI):
    """429: límite de peticiones o de gasto alcanzado."""


class RespuestaRechazada(ErrorBrujula):
    """El modelo rechazó la petición (parte ``refusal`` de la salida)."""

    def __init__(self, motivo: str):
        super().__init__(motivo)
        self.motivo = motivo
        self.crudo: dict | None = None


class RespuestaIncompleta(ErrorBrujula):
    """La respuesta quedó cortada; ``status`` fue ``incomplete``."""

    def __init__(self, razon: str):
        super().__init__(f"respuesta incompleta: {razon}")
        self.razon = razon
        self.crudo: dict | None = None


class EsquemaInvalido(ErrorBrujula):
    """La salida no es el JSON esperado pese al esquema pedido."""

    def __init__(self, mensaje: str):
        super().__init__(mensaje)
        self.crudo: dict | None = None


class ReglaNegocioIncumplida(ErrorBrujula):
    """Objeto válido según el esquema, pero con reglas de Brújula incumplidas."""

    def __init__(self, reglas: list[str]):
        super().__init__("; ".join(reglas))
        self.reglas = list(reglas)


# ---------------------------------------------------------------------------
# Petición y resultado
# ---------------------------------------------------------------------------


@dataclass
class Mensaje:
    rol: str  # "developer" para texto estable, "user" para la consulta
    texto: str


@dataclass
class Peticion:
    """Una llamada a la Responses API, con contrato explícito.

    El texto estable (instrucciones, políticas) va en el primer mensaje
    ``developer``; así queda al inicio del prefijo y puede reutilizarse entre
    llamadas (ver guía de prompt caching). El parámetro ``instructions`` de la
    API no es el sitio recomendado para ese texto en los modelos recientes.
    """

    modelo: str
    mensajes: list[Mensaje]
    formato: dict | None = None  # {"nombre": str, "esquema": dict}
    max_output_tokens: int | None = None
    effort_razonamiento: str | None = "low"

    def a_cuerpo(self) -> dict:
        """Cuerpo JSON de POST /responses (contrato de la Responses API)."""
        cuerpo: dict = {
            "model": self.modelo,
            "input": [{"role": m.rol, "content": m.texto} for m in self.mensajes],
        }
        if self.formato:
            cuerpo["text"] = {
                "format": {
                    "type": "json_schema",
                    "name": self.formato["nombre"],
                    "strict": True,
                    "schema": self.formato["esquema"],
                }
            }
        if self.max_output_tokens is not None:
            cuerpo["max_output_tokens"] = self.max_output_tokens
        if self.effort_razonamiento:
            cuerpo["reasoning"] = {"effort": self.effort_razonamiento}
        return cuerpo


@dataclass
class Uso:
    entrada: int = 0
    salida: int = 0
    cache: int = 0  # usage.input_tokens_details.cached_tokens


@dataclass
class Resultado:
    texto: str
    objeto: dict | None
    uso: Uso
    latencia_seg: float
    crudo: dict = field(default_factory=dict)


def interpretar(cruda: dict, latencia_seg: float, requiere_json: bool = False) -> Resultado:
    """Convierte una respuesta cruda de la Responses API en un Resultado.

    Distingue rechazo (parte ``refusal``), respuesta incompleta
    (``status == "incomplete"``) y salida correcta. ``requiere_json`` se
    pone a True cuando la petición pidió un esquema: entonces el texto se
    parsea y un JSON inválido lanza ``EsquemaInvalido``.
    """
    estado = cruda.get("status")
    if estado == "incomplete":
        detalles = cruda.get("incomplete_details") or {}
        exc = RespuestaIncompleta(detalles.get("reason") or "desconocida")
        exc.crudo = cruda
        raise exc
    if estado not in (None, "completed"):
        raise ErrorAPI(f"estado inesperado de la API: {estado}", cuerpo=cruda)

    textos: list[str] = []
    rechazos: list[str] = []
    for item in cruda.get("output", []):
        if item.get("type") != "message":
            continue
        for parte in item.get("content", []):
            tipo = parte.get("type")
            if tipo == "refusal":
                rechazos.append(parte.get("refusal") or "")
            elif tipo == "output_text":
                textos.append(parte.get("text") or "")
    if rechazos:
        exc = RespuestaRechazada(" ".join(r for r in rechazos if r).strip())
        exc.crudo = cruda
        raise exc

    texto = "\n".join(textos).strip()
    objeto = None
    if texto and requiere_json:
        try:
            objeto = json.loads(texto)
        except json.JSONDecodeError as exc:
            invalido = EsquemaInvalido(f"la salida no es JSON válido: {exc}")
            invalido.crudo = cruda
            raise invalido from exc

    uso_api = cruda.get("usage") or {}
    detalles = uso_api.get("input_tokens_details") or {}
    uso = Uso(
        entrada=uso_api.get("input_tokens", 0),
        salida=uso_api.get("output_tokens", 0),
        cache=detalles.get("cached_tokens", 0),
    )
    return Resultado(texto=texto, objeto=objeto, uso=uso, latencia_seg=latencia_seg, crudo=cruda)


# ---------------------------------------------------------------------------
# Cliente fixture: sirve respuestas congeladas, sin red ni clave
# ---------------------------------------------------------------------------


class ClienteFixture:
    """Sirve respuestas reales congeladas en ``fixtures/``.

    Cada fixture es un JSON con la respuesta cruda de la API (o un error HTTP
    grabado). Así las pruebas y la demostración funcionan sin red ni clave.
    """

    def __init__(self, directorio: Path = DIRECTORIO_FIXTURES):
        self.directorio = Path(directorio)

    def llamar(self, peticion: Peticion, fixture: str) -> Resultado:
        ruta = self.directorio / f"{fixture}.json"
        if not ruta.exists():
            raise ErrorBrujula(f"fixture no encontrada: {ruta.name}")
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        if "error" in datos:
            err = datos["error"]
            raise _error_desde_estado(
                err.get("estado"),
                err.get("mensaje", "error de API grabado"),
                err.get("cuerpo") or {},
            )
        latencia = datos.get("latencia_seg")
        try:
            latencia = float(latencia) if latencia is not None else 0.0
        except (TypeError, ValueError):
            latencia = 0.0
        return interpretar(
            datos.get("respuesta") or {}, latencia,
            requiere_json=peticion.formato is not None,
        )


# ---------------------------------------------------------------------------
# Cliente OpenAI: llamadas reales (necesita OPENAI_API_KEY fuera del repo)
# ---------------------------------------------------------------------------


class ClienteOpenAI:
    """Llama a la Responses API con httpx. La clave solo se lee del entorno."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        modelo: str | None = None,
        timeout: float = 120.0,
    ):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        if not self.api_key:
            raise ErrorAutenticacion(
                "falta OPENAI_API_KEY; usa el modo fixture o copia .env.example a .env"
            )
        self.base_url = (base_url or os.environ.get("BRUJULA_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.modelo = modelo or os.environ.get("BRUJULA_MODELO") or "gpt-6-luna"
        self.timeout = timeout

    def llamar(self, peticion: Peticion, fixture: str | None = None) -> Resultado:
        cuerpo = peticion.a_cuerpo()
        inicio = time.monotonic()
        try:
            with httpx.Client(timeout=self.timeout) as cliente:
                respuesta = cliente.post(
                    f"{self.base_url}/responses",
                    json=cuerpo,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                )
        except httpx.HTTPError as exc:
            raise ErrorAPI(f"error de conexión con el proveedor: {exc}") from exc
        latencia = time.monotonic() - inicio
        if respuesta.status_code >= 400:
            raise _error_http(respuesta)
        return interpretar(respuesta.json(), latencia, requiere_json=peticion.formato is not None)


class ClienteOllama:
    """Llama al servidor local de Ollama sin cuenta ni clave."""

    def __init__(
        self,
        modelo: str | None = None,
        base_url: str = "http://localhost:11434",
        timeout: float = 180.0,
        think: bool | None = None,
    ):
        self.modelo = modelo or modelo_dspy()
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.think = think

    def llamar(self, peticion: Peticion, fixture: str | None = None) -> Resultado:
        mensajes = [
            {"role": "system" if mensaje.rol == "developer" else mensaje.rol,
             "content": mensaje.texto}
            for mensaje in peticion.mensajes
        ]
        cuerpo: dict = {
            "model": self.modelo,
            "messages": mensajes,
            "stream": False,
            "options": {"temperature": 0},
        }
        if self.think is not None:
            cuerpo["think"] = self.think
        if peticion.formato:
            cuerpo["format"] = peticion.formato["esquema"]
        inicio = time.monotonic()
        try:
            with httpx.Client(timeout=self.timeout) as cliente:
                respuesta = cliente.post(f"{self.base_url}/api/chat", json=cuerpo)
        except httpx.HTTPError as exc:
            raise ErrorAPI(f"error de conexión con Ollama local: {exc}") from exc
        latencia = time.monotonic() - inicio
        if respuesta.status_code >= 400:
            raise _error_http(respuesta)
        cruda = respuesta.json()
        texto = ((cruda.get("message") or {}).get("content") or "").strip()
        objeto = None
        if texto and peticion.formato:
            try:
                objeto = json.loads(texto)
            except json.JSONDecodeError as exc:
                invalido = EsquemaInvalido(f"la salida no es JSON válido: {exc}")
                invalido.crudo = cruda
                raise invalido from exc
        uso = Uso(
            entrada=int(cruda.get("prompt_eval_count") or 0),
            salida=int(cruda.get("eval_count") or 0),
        )
        return Resultado(texto, objeto, uso, latencia, cruda)


def _error_desde_estado(estado: int | None, mensaje: str, cuerpo: dict) -> ErrorAPI:
    """Traduce un estado HTTP a la excepción adecuada."""
    if estado == 401:
        return ErrorAutenticacion(mensaje, estado=401, cuerpo=cuerpo)
    if estado == 429:
        return ErrorLimite(mensaje, estado=429, cuerpo=cuerpo)
    return ErrorAPI(mensaje, estado=estado, cuerpo=cuerpo)


def _error_http(respuesta: httpx.Response) -> ErrorAPI:
    """Traduce un HTTP de error a la excepción adecuada, sin revelar claves."""
    try:
        cuerpo = respuesta.json()
    except ValueError:
        cuerpo = {}
    error = cuerpo.get("error")
    mensaje = (error.get("message") if isinstance(error, dict) else error) or respuesta.text[:200]
    return _error_desde_estado(respuesta.status_code, mensaje, cuerpo)
