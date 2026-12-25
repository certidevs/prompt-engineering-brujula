"""Carga de prompts versionados y su registro local (``prompts/``).

Cada versión de instrucción es un fichero de texto aparte. El registro
(``prompts/REGISTRO.md``) anota versión, fecha, cambio y commit, para poder
averiguar qué instrucción produjo una respuesta sin depender de un servicio
externo (LangSmith queda como opción externa en la lección del módulo 11).
"""

from __future__ import annotations

import subprocess
from pathlib import Path

DIRECTORIO_PROMPTS = Path(__file__).resolve().parents[2] / "prompts"


def cargar(nombre: str) -> str:
    """Devuelve el texto del prompt ``nombre`` (sin extensión .md)."""
    ruta = DIRECTORIO_PROMPTS / f"{nombre}.md"
    if not ruta.exists():
        raise FileNotFoundError(f"prompt inexistente: {ruta.name}")
    return ruta.read_text(encoding="utf-8").strip() + "\n"


def listar() -> list[str]:
    return sorted(p.stem for p in DIRECTORIO_PROMPTS.glob("*.md") if p.stem != "REGISTRO")


def registro() -> str:
    ruta = DIRECTORIO_PROMPTS / "REGISTRO.md"
    return ruta.read_text(encoding="utf-8") if ruta.exists() else ""


def _commit_registrado(nombre: str) -> str:
    """Lee el commit documentado cuando la copia de trabajo no incluye Git."""
    for linea in registro().splitlines():
        if not linea.startswith("|"):
            continue
        columnas = [columna.strip() for columna in linea.strip().strip("|").split("|")]
        if len(columnas) >= 5 and columnas[0] == nombre:
            return columnas[-1] or "sin commit"
    return "sin commit"


def commit_de(nombre: str) -> str:
    """Devuelve el último commit limpio de una versión de prompt local."""
    ruta = DIRECTORIO_PROMPTS / f"{nombre}.md"
    if not ruta.is_file():
        return "fichero inexistente"
    try:
        raiz = subprocess.run(
            ["git", "-C", str(DIRECTORIO_PROMPTS), "rev-parse", "--show-toplevel"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        relativa = ruta.relative_to(Path(raiz)).as_posix()
        cambios = subprocess.run(
            ["git", "-C", raiz, "diff", "--quiet", "HEAD", "--", relativa],
            check=False,
        )
        if cambios.returncode == 1:
            return "cambios sin commit"
        if cambios.returncode != 0:
            return _commit_registrado(nombre)
        resultado = subprocess.run(
            ["git", "-C", raiz, "log", "-1", "--format=%h", "HEAD", "--", relativa],
            check=True,
            capture_output=True,
            text=True,
        )
        return resultado.stdout.strip() or _commit_registrado(nombre)
    except (OSError, subprocess.SubprocessError, ValueError):
        return _commit_registrado(nombre)
