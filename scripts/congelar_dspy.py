#!/usr/bin/env python3
"""Compara un programa DSPy y su compilación con Ollama local."""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
NUM_PRUEBAS_BUSQUEDA = 4
NUM_CANDIDATOS = 3


def _cargar_conjuntos(dspy, datos, evaluacion):
    conjuntos = {}
    consultas = set()
    ids = set()
    for grupo in ("desarrollo", "comprobacion", "prueba"):
        ruta = evaluacion.DIRECTORIO_EVALS / f"m11-{grupo}.jsonl"
        crudos = [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines() if linea.strip()]
        ejemplos = []
        for crudo in crudos:
            if crudo["id"] in ids or crudo["consulta"] in consultas:
                raise ValueError(f"caso repetido entre conjuntos: {crudo['id']}")
            ids.add(crudo["id"])
            consultas.add(crudo["consulta"])
            nombres = crudo.get("fuentes") or ["politica-v1"]
            documentos = "\n\n".join(datos.documento(nombre) for nombre in nombres)
            pedido_id = crudo.get("pedido")
            consulta = crudo["consulta"]
            if pedido_id:
                pedido = datos.pedido(pedido_id)
                consulta += (
                    f"\n\n(Datos del pedido {pedido_id}: estado {pedido['estado']}, "
                    f"fecha {pedido['fecha']}.)"
                )
            esperado = crudo["esperado"]
            fuente = esperado.get("fuente_debe_contener") or " ".join(
                esperado.get("cifras_deben_contener", [])
            ) or "documento del caso"
            ejemplos.append(
                dspy.Example(
                    consulta=consulta,
                    documentos=documentos,
                    categoria=esperado["categoria"],
                    decision=esperado["decision"],
                    fuente=fuente,
                ).with_inputs("consulta", "documentos")
            )
        if len(ejemplos) < 12:
            raise ValueError(f"evals/m11-{grupo}.jsonl tiene {len(ejemplos)} casos; se requieren 12")
        conjuntos[grupo] = ejemplos
    return conjuntos


def _metrica(example, pred, trace=None) -> float:
    fuente_esperada = str(getattr(example, "fuente", "")).casefold()
    fuente_obtenida = str(getattr(pred, "fuente", "") or "").casefold()
    fuente_correcta = (
        bool(fuente_obtenida.strip())
        if fuente_esperada == "documento del caso"
        else fuente_esperada in fuente_obtenida
    )
    pruebas = [
        getattr(pred, "decision", None) == example.decision,
        getattr(pred, "categoria", None) == example.categoria,
        fuente_correcta,
    ]
    return sum(pruebas) / len(pruebas)


def _evaluar(programa, ejemplos, metric):
    puntuacion = 0.0
    errores = []
    for example in ejemplos:
        try:
            pred = programa(consulta=example.consulta, documentos=example.documentos)
            puntuacion += metric(example, pred)
        except Exception as exc:  # se conserva como error medido del caso
            errores.append(f"{example.consulta[:36]}: {type(exc).__name__}")
    return puntuacion / len(ejemplos), errores


def _compilar(optimizador, programa, trainset, valset):
    return optimizador.compile(
        programa,
        trainset=trainset,
        valset=valset,
        num_trials=NUM_PRUEBAS_BUSQUEDA,
        minibatch=True,
        minibatch_size=4,
        minibatch_full_eval_steps=5,
    )


def _instruccion(programa) -> str:
    candidatos = (
        getattr(getattr(programa, "signature", None), "instructions", None),
        getattr(getattr(getattr(programa, "predict", None), "signature", None), "instructions", None),
    )
    return next((str(texto).strip() for texto in candidatos if str(texto or "").strip()), "")


def _ejemplos_elegidos(programa) -> list[dict[str, str]]:
    predictor = getattr(programa, "predict", programa)
    demos = getattr(predictor, "demos", []) or []
    return [
        {"consulta": str(getattr(demo, "consulta", "")),
         "decision": str(getattr(demo, "decision", "")),
         "categoria": str(getattr(demo, "categoria", ""))}
        for demo in demos
    ]


def main() -> int:
    inicio_total = time.monotonic()
    import dspy

    from brujula_prompt import configuracion, datos, evaluacion

    # La caché vive solo durante esta corrida y evita repetir evaluaciones idénticas.
    dspy.configure_cache(enable_disk_cache=False, enable_memory_cache=True)

    class LMContada(dspy.LM):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.llamadas = 0

        def __call__(self, *args, **kwargs):
            self.llamadas += 1
            return super().__call__(*args, **kwargs)

    modelo = configuracion.modelo_dspy()
    lm = LMContada(
        f"ollama_chat/{modelo}",
        api_base=configuracion.api_base_dspy(),
        api_key="ollama",
        temperature=0,
        max_tokens=1024,
        # Qwen3.5 deja la respuesta visible vacía si se agota max_tokens pensando.
        # Ollama acepta reasoning_effort="none" en el endpoint compatible con OpenAI.
        reasoning_effort="none",
    )
    dspy.configure(lm=lm)

    class FirmaDecision(dspy.Signature):
        """Clasifica con los documentos y cita el apartado concreto.

        En devoluciones, acepta solo si no se usó, está dentro de 30 días y hay comprobante.
        Rechaza solo si el documento incumple una condición o excluye el servicio.
        Si falta un dato necesario, como un precio, abstente; no lo inventes.
        """

        consulta: str = dspy.InputField(desc="Consulta ficticia del cliente, con datos del caso")
        documentos: str = dspy.InputField(desc="Política o presupuesto de Brújula")
        categoria: str = dspy.OutputField(desc="devoluciones | presupuesto | pedido | otro")
        decision: str = dspy.OutputField(
            desc="aceptar | rechazar | informar | abstenerse; aplica la regla declarada"
        )
        fuente: str = dspy.OutputField(
            desc="cita el plazo o la condición concreta, o indica el dato ausente"
        )

    programa_base = dspy.Predict(FirmaDecision)
    conjuntos = _cargar_conjuntos(dspy, datos, evaluacion)
    desarrollo = conjuntos["desarrollo"]
    comprobacion = conjuntos["comprobacion"]
    prueba = conjuntos["prueba"]

    dev_base, err_dev_base = _evaluar(programa_base, comprobacion, _metrica)
    llamada_inicio = lm.llamadas
    inicio = time.monotonic()
    optimizador = dspy.MIPROv2(
        metric=_metrica,
        max_bootstrapped_demos=0,
        max_labeled_demos=1,
        auto=None,
        num_candidates=NUM_CANDIDATOS,
        num_threads=1,
        seed=9,
        verbose=False,
    )
    compilado = _compilar(optimizador, programa_base, desarrollo, comprobacion)
    segundos = time.monotonic() - inicio
    llamadas_busqueda = lm.llamadas - llamada_inicio

    dev_compilado, err_dev_compilado = _evaluar(compilado, comprobacion, _metrica)
    # La prueba final se lee solo después de elegir el candidato con comprobación.
    test_base, err_test_base = _evaluar(programa_base, prueba, _metrica)
    test_compilado, err_test_compilado = _evaluar(compilado, prueba, _metrica)
    instruccion_base = _instruccion(programa_base)
    instruccion_compilada = _instruccion(compilado)
    demos = _ejemplos_elegidos(compilado)
    segundos_total = time.monotonic() - inicio_total

    registro = {
        "fecha": datetime.now(timezone.utc).date().isoformat(),
        "modelo": modelo,
        "optimizador": (
            f"MIPROv2 ({NUM_CANDIDATOS} candidato, {NUM_PRUEBAS_BUSQUEDA} prueba, "
            "max_bootstrapped_demos=0)"
        ),
        "conjuntos": {nombre: len(casos) for nombre, casos in conjuntos.items()},
        "metricas": {
            "comprobacion_base": round(dev_base, 3),
            "comprobacion_compilado": round(dev_compilado, 3),
            "prueba_base": round(test_base, 3),
            "prueba_compilado": round(test_compilado, 3),
        },
        "errores": {
            "comprobacion_base": err_dev_base,
            "comprobacion_compilado": err_dev_compilado,
            "prueba_base": err_test_base,
            "prueba_compilado": err_test_compilado,
        },
        "segundos_busqueda": round(segundos, 1),
        "segundos_total": round(segundos_total, 1),
        "llamadas_busqueda": llamadas_busqueda,
        "instruccion_base": instruccion_base,
        "instruccion_compilada": instruccion_compilada,
        "ejemplos_elegidos": demos,
    }
    ruta = RAIZ / "fixtures" / "m11-optimizador-registro.json"
    ruta.write_text(json.dumps(registro, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"DSPY_MODEL={modelo}")
    print("Conjuntos: desarrollo=12+; comprobación=12+; prueba=12+ (sin consultas repetidas)")
    print("| conjunto      | base  | compilado | errores base | errores compilado |")
    print(f"| comprobación  | {dev_base:.2f} | {dev_compilado:.2f}      | {len(err_dev_base):<12} | {len(err_dev_compilado):<17} |")
    print(f"| prueba        | {test_base:.2f} | {test_compilado:.2f}      | {len(err_test_base):<12} | {len(err_test_compilado):<17} |")
    print(f"Búsqueda: {segundos / 60:.2f} min · {llamadas_busqueda} llamadas · {NUM_PRUEBAS_BUSQUEDA} pruebas")
    print(f"Ejecución completa: {segundos_total:.1f} s")
    print(f"Instrucción base: {instruccion_base}")
    print(f"Instrucción compilada: {instruccion_compilada}")
    if demos:
        for numero, demo in enumerate(demos, start=1):
            print(f"Ejemplo elegido {numero}: {demo}")
    elif instruccion_compilada != instruccion_base:
        print("Ejemplos elegidos: ninguno; MIPROv2 cambió la instrucción")
    else:
        print("Ejemplos elegidos: ninguno; MIPROv2 mantuvo la instrucción")
    print(f"Registro escrito: {ruta.relative_to(RAIZ)}")
    if segundos > 15 * 60:
        print("LÍMITE SUPERADO: reduce num_candidates o num_trials")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
