"""Configuración compartida del modelo del módulo 11."""

from __future__ import annotations

import os

MODELO_LOCAL_POR_DEFECTO = "qwen3.5:2b-q4_K_M"
OLLAMA_BASE_URL = "http://localhost:11434"


def api_base_dspy(base_url: str = OLLAMA_BASE_URL) -> str:
    """Devuelve la base OpenAI-compatible que usa DSPy con Ollama."""
    base = base_url.rstrip("/")
    return base if base.endswith("/v1") else f"{base}/v1"


def modelo_dspy() -> str:
    """Devuelve el único nombre de modelo configurable por el entorno."""
    return os.environ.get("DSPY_MODEL", MODELO_LOCAL_POR_DEFECTO)
