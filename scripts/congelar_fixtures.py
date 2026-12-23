#!/usr/bin/env python3
"""Congela respuestas reales de la API de OpenAI en ``fixtures/``.

Uso (con la clave fuera del repo, en el entorno o en un .env):

    uv run python scripts/congelar_fixtures.py --env-file /ruta/al/.env

El script recorre ``brujula_prompt.demos.plan_fixtures()``, hace las llamadas
reales con el modelo más barato que sirve (gpt-6-luna por defecto) y guarda
cada respuesta —o su error HTTP— con modelo, fecha, latencia y los hashes del
prompt y del esquema usados. La clave se lee del entorno o del --env-file;
nunca se imprime ni se copia en ningún fichero.

Tarifa estándar de contexto corto de gpt-6-luna al consultar la página de
precios (developers.openai.com/api/docs/pricing): 0,10 USD por millón de
tokens de entrada, 0,50 USD de salida y 0,01 USD de entrada cacheada. El
resumen final estima el gasto con esas cifras; compruébalas antes de fiarte.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from brujula_prompt import demos  # noqa: E402
from brujula_prompt.cliente import (  # noqa: E402
    ClienteOpenAI,
    ErrorAPI,
    ErrorLimite,
    EsquemaInvalido,
    RespuestaIncompleta,
    RespuestaRechazada,
)

DIRECTORIO_FIXTURES = RAIZ / "fixtures"
PRECIO_ENTRADA_POR_M = 0.10
PRECIO_SALIDA_POR_M = 0.50
PRECIO_CACHE_POR_M = 0.01


def _cargar_env(ruta: str | None) -> None:
    """Carga variables de un fichero .env en el entorno, sin imprimirlas."""
    if not ruta:
        return
    for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, _, valor = linea.partition("=")
        os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


def _sha(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def _congelar_una(cliente: ClienteOpenAI, nombre: str, peticion) -> dict:
    """Hace una llamada (con reintentos en 429) y devuelve el fixture."""
    meta = {
        "fixture": nombre,
        "creado": datetime.now(timezone.utc).date().isoformat(),
        "modelo": peticion.modelo,
        "prompt_sha": _sha(peticion.mensajes[0].texto) if peticion.mensajes else "",
        "esquema_sha": _sha(json.dumps(peticion.formato["esquema"], sort_keys=True)) if peticion.formato else "",
    }
    for intento in range(3):
        try:
            resultado = cliente.llamar(peticion)
            meta["latencia_seg"] = round(resultado.latencia_seg, 2)
            meta["respuesta"] = resultado.crudo
            return meta
        except (RespuestaIncompleta, RespuestaRechazada, EsquemaInvalido) as exc:
            # Casos reales que también conviene congelar: respuesta
            # incompleta, rechazo del modelo o salida que no es JSON.
            meta["latencia_seg"] = 0.0
            meta["respuesta"] = exc.crudo or {}
            meta["estado_especial"] = type(exc).__name__
            return meta
        except ErrorLimite as exc:
            if intento == 2:
                meta["error"] = {"estado": exc.estado, "mensaje": str(exc)}
                return meta
            time.sleep(5 * (intento + 1))
        except ErrorAPI as exc:
            meta["error"] = {
                "estado": exc.estado,
                "mensaje": str(exc)[:300],
                "cuerpo": exc.cuerpo,
            }
            return meta
    return meta


def _resumen(meta: dict) -> str:
    if "error" in meta:
        return f"HTTP {meta['error'].get('estado')}"
    respuesta = meta.get("respuesta") or {}
    estado = meta.get("estado_especial") or respuesta.get("status", "?")
    uso = respuesta.get("usage") or {}
    return f"{estado} · {uso.get('input_tokens', 0)}→{uso.get('output_tokens', 0)} tok"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--env-file", help="fichero .env con OPENAI_API_KEY (no se imprime)")
    parser.add_argument("--solo", help="congelar solo fixtures cuyo nombre contenga este texto")
    parser.add_argument("--forzar", action="store_true", help="sobrescribir fixtures existentes")
    opciones = parser.parse_args()

    _cargar_env(opciones.env_file)
    cliente = ClienteOpenAI()  # la clave sale del entorno; nunca se imprime

    plan = [ par for par in demos.plan_fixtures()
             if not opciones.solo or opciones.solo in par[0] ]
    existentes = {p.stem for p in DIRECTORIO_FIXTURES.glob("*.json")}
    DIRECTORIO_FIXTURES.mkdir(exist_ok=True)

    totales = {"entrada": 0, "salida": 0, "cache": 0, "llamadas": 0, "errores": 0}
    pendientes = list(plan)
    while pendientes:
        nombre, peticion = pendientes[0]
        if nombre.startswith("m5-cache"):
            # Las dos llamadas de caché van seguidas y en orden, para que la
            # segunda pueda reutilizar el prefijo de la primera.
            lote = [p for p in pendientes if p[0].startswith("m5-cache")]
            pendientes = [p for p in pendientes if not p[0].startswith("m5-cache")]
        else:
            lote = pendientes[:4]
            pendientes = pendientes[4:]

        with ThreadPoolExecutor(max_workers=min(4, len(lote))) as executor:
            resultados = list(executor.map(lambda par: _congelar_una(cliente, par[0], par[1]), lote))

        for (nombre_lote, _), meta in zip(lote, resultados):
            if nombre_lote in existentes and not opciones.forzar:
                print(f"  omitida (ya existe): {nombre_lote}")
                continue
            ruta = DIRECTORIO_FIXTURES / f"{nombre_lote}.json"
            ruta.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"  {nombre_lote}: {_resumen(meta)}")
            if "error" in meta:
                totales["errores"] += 1
            else:
                uso = (meta.get("respuesta") or {}).get("usage") or {}
                totales["llamadas"] += 1
                totales["entrada"] += uso.get("input_tokens", 0)
                totales["salida"] += uso.get("output_tokens", 0)
                totales["cache"] += (uso.get("input_tokens_details") or {}).get("cached_tokens", 0)

    entrada_limpia = max(0, totales["entrada"] - totales["cache"])
    coste = (
        entrada_limpia * PRECIO_ENTRADA_POR_M / 1_000_000
        + totales["salida"] * PRECIO_SALIDA_POR_M / 1_000_000
        + totales["cache"] * PRECIO_CACHE_POR_M / 1_000_000
    )
    print(
        f"\nTotal: {totales['llamadas']} llamadas (+{totales['errores']} errores grabados) · "
        f"entrada {totales['entrada']} tok (cache {totales['cache']}) · salida {totales['salida']} tok"
    )
    print(f"Gasto estimado con la tarifa estándar publicada: {coste:.4f} USD")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())