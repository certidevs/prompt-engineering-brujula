#!/usr/bin/env python3
"""Ejecuta una optimización pequeña y registrada con DSPy (extra opcional).

Requisitos:

    uv sync --locked --extra dspy

y ``OPENAI_API_KEY`` en el entorno (o en el --env-file). La clave nunca se
imprime ni se guarda.

Uso:

    uv run python scripts/congelar_dspy.py --env-file /ruta/al/.env

La lección tutorial-prompt-engineering-dspy-optimizadores separa los
conjuntos: desarrollo (train), comprobación (dev) y prueba (test). Aquí se
usan los tres tal cual: MIPROv2 entrena con desarrollo y las métricas se
leen después en comprobación y prueba, sin afirmar mejora universal. El
registro de la ejecución queda en fixtures/m11-optimizador-registro.json
con llamadas, tokens y métricas medidas.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

MODELO = "gpt-6-luna"


def _cargar_env(ruta: str | None) -> None:
    if not ruta:
        return
    for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, _, valor = linea.partition("=")
        os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


def _compilar(optimizador, programa, trainset, devset):
    """Compila con desarrollo y reserva dev para la selección de candidatos."""
    return optimizador.compile(
        programa, trainset=trainset, valset=devset, minibatch=False
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--env-file", help="fichero .env con OPENAI_API_KEY (no se imprime)")
    parser.add_argument("--demos", type=int, default=1, help="demos bootstrapped por ejemplo")
    parser.add_argument("--hilo", type=int, default=8, help="hilos de la optimización")
    opciones = parser.parse_args()

    _cargar_env(opciones.env_file)
    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        print("falta OPENAI_API_KEY", file=sys.stderr)
        return 1

    try:
        import dspy
    except ImportError:
        print("DSPy no instalado: uv sync --locked --extra dspy", file=sys.stderr)
        return 1

    from brujula_prompt import datos, evaluacion

    # LM que cuenta llamadas y tokens con la propia API de DSPy 3.5
    # (dspy.LM.__call__ devuelve una Response con su usage).
    class LMAuditada(dspy.LM):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.contador_llamadas = 0
            self.contador_entrada = 0
            self.contador_salida = 0

        def __call__(self, prompt=None, **options):
            resultado = super().__call__(prompt, **options)
            self.contador_llamadas += 1
            respuestas = resultado if isinstance(resultado, list) else [resultado]
            for respuesta in respuestas:
                uso = getattr(respuesta, "usage", None)
                if uso is None:
                    continue
                self.contador_entrada += (
                    getattr(uso, "input_tokens", 0)
                    or getattr(uso, "prompt_tokens", 0)
                    or 0
                )
                self.contador_salida += (
                    getattr(uso, "output_tokens", 0)
                    or getattr(uso, "completion_tokens", 0)
                    or 0
                )
            return resultado

    kwargs_lm = {"api_key": api_key}
    base_url = os.environ.get("BRUJULA_BASE_URL")
    if base_url and "api.openai.com" not in base_url:
        kwargs_lm["api_base"] = base_url
    lm = LMAuditada(f"openai/{MODELO}", reasoning_effort="low", **kwargs_lm)
    dspy.configure(lm=lm)

    class FirmaDecisionConDocumentos(dspy.Signature):
        """Clasifica una consulta de Brújula y decide según los documentos dados."""

        consulta: str = dspy.InputField(desc="Mensaje del cliente")
        documentos: str = dspy.InputField(desc="Documentos fuente del caso")
        categoria: str = dspy.OutputField(desc="devoluciones | presupuesto | pedido | otro")
        decision: str = dspy.OutputField(desc="aceptar | rechazar | informar | abstenerse")
        fuente: str = dspy.OutputField(desc="Documento y apartado que respaldan la respuesta")

    programa = dspy.Predict(FirmaDecisionConDocumentos)

    def construir_conjunto(grupo: str) -> list:
        casos = evaluacion.cargar_casos(grupo)
        ejemplos = []
        for caso in casos:
            documentos = "\n\n".join(
                datos.documento(nombre) if getattr(caso, "fuentes", None) else datos.politica(1)
                for nombre in (caso.fuentes or ["politica-v1"])
            )
            pedido_id = None
            ruta = evaluacion.DIRECTORIO_EVALS / f"{grupo}.jsonl"
            for linea in ruta.read_text(encoding="utf-8").splitlines():
                if not linea.strip():
                    continue
                crudo = json.loads(linea)
                if crudo.get("id") == caso.id:
                    pedido_id = crudo.get("pedido")
            consulta = caso.consulta
            if pedido_id:
                pedido = datos.pedido(pedido_id)
                consulta += f"\n\n(Datos del pedido {pedido_id}: estado {pedido['estado']}, fecha {pedido['fecha']}.)"
            ejemplos.append(
                dspy.Example(
                    consulta=consulta,
                    documentos=documentos,
                    esperado=dict(caso.esperado, _fuentes=caso.fuentes or ["politica-v1"]),
                ).with_inputs("consulta", "documentos")
            )
        return ejemplos

    def metrica(example, pred, trace=None) -> float:
        """Métrica medida sobre los campos que emite la firma.

        La firma DSPy produce categoria, decision y fuente (no cita ni
        respuesta), así que la métrica comprueba esos tres contra el caso:
        decisión, categoría y apartado fuente. Fracción de criterios
        superados; no se inventan puntuaciones.
        """
        esperado = example.esperado
        comprobaciones = [("decision", getattr(pred, "decision", None) == esperado.get("decision"))]
        if "categoria" in esperado:
            comprobaciones.append(("categoria", getattr(pred, "categoria", None) == esperado["categoria"]))
        fragmento = esperado.get("fuente_debe_contener")
        if fragmento:
            comprobaciones.append(
                ("fuente", fragmento.lower() in (getattr(pred, "fuente", "") or "").lower())
            )
        if esperado.get("debe_abstenerse"):
            comprobaciones.append(("abstencion", getattr(pred, "decision", None) == "abstenerse"))
        superadas = sum(1 for _, ok in comprobaciones if ok)
        return superadas / len(comprobaciones)

    trainset = construir_conjunto("desarrollo")
    devset = construir_conjunto("comprobacion")
    testset = construir_conjunto("prueba")

    def evaluar(programa_o, conjunto) -> tuple[float, int]:
        aciertos = 0.0
        errores = 0
        for ejemplo in conjunto:
            try:
                pred = programa_o(consulta=ejemplo.consulta, documentos=ejemplo.documentos)
                aciertos += metrica(ejemplo, pred)
            except Exception:
                errores += 1
        return aciertos / max(1, len(conjunto)), errores

    antes_dev, err_dev = evaluar(programa, devset)
    antes_test, err_test = evaluar(programa, testset)
    print(f"Antes: dev {antes_dev:.2f} · test {antes_test:.2f}")

    inicio = time.monotonic()
    optimizador = dspy.MIPROv2(
        metric=metrica,
        max_bootstrapped_demos=opciones.demos,
        max_labeled_demos=opciones.demos,
        auto="light",
        num_threads=opciones.hilo,
        seed=9,
    )
    optimizado = _compilar(optimizador, programa, trainset, devset)
    minutos = (time.monotonic() - inicio) / 60

    despues_dev, err_dev2 = evaluar(optimizado, devset)
    despues_test, err_test2 = evaluar(optimizado, testset)
    print(f"Después: dev {despues_dev:.2f} · test {despues_test:.2f} · {minutos:.1f} min")

    def instruccion_de(programa_o) -> str:
        """Instrucción efectiva del programa (la que produce el optimizador)."""
        for candidato in (
            getattr(getattr(programa_o, "signature", None), "instructions", None),
            getattr(getattr(getattr(programa_o, "predict", None), "signature", None), "instructions", None),
        ):
            texto = str(candidato or "").strip()
            if texto:
                return texto[:200]
        return ""

    # El programa optimizado se guarda completo (instrucción y demos) para
    # poder comparar qué cambió el optimizador.
    ruta_programa = RAIZ / "fixtures" / "m11-programa-optimizado.json"
    try:
        optimizado.save(str(ruta_programa))
        guardo_programa = True
    except Exception:
        guardo_programa = False

    registro = {
        "fixture": "m11-optimizador-registro",
        "fecha": datetime.now(timezone.utc).date().isoformat(),
        "optimizador": "MIPROv2 (auto='light', demos pequeñas, semilla 9)",
        "modelo": MODELO,
        "conjuntos": {"train": len(trainset), "dev": len(devset), "test": len(testset)},
        "llamadas": lm.contador_llamadas,
        "tokens_entrada": lm.contador_entrada,
        "tokens_salida": lm.contador_salida,
        "minutos_optimizacion": round(minutos, 1),
        "metrica_antes": f"dev {antes_dev:.2f} · test {antes_test:.2f}",
        "metrica_despues": f"dev {despues_dev:.2f} · test {despues_test:.2f}",
        "metrica_nota": "fracción de criterios superados por caso (decisión, categoría y fuente)",
        "errores": err_dev + err_test + err_dev2 + err_test2,
        "programa_optimizado": "fixtures/m11-programa-optimizado.json" if guardo_programa else "no guardado",
        "nota": "Si antes y después coinciden, el optimizador no mejoró en dev/test; se conserva la medida, no la mejora.",
        "instruccion_antes": instruccion_de(programa),
        "instruccion_despues": instruccion_de(optimizado),
    }
    ruta = RAIZ / "fixtures" / "m11-optimizador-registro.json"
    ruta.write_text(json.dumps(registro, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Registro escrito en {ruta.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
