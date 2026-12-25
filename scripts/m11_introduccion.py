"""Ejecuta una firma DSPy local con un caso suficiente y otro incompleto."""

from __future__ import annotations

import io
import textwrap

import dspy

from brujula_prompt.configuracion import api_base_dspy, modelo_dspy


class FirmaDecision(dspy.Signature):
    """Clasifica con los documentos y cita el apartado concreto.

    El campo decision debe ser exactamente aceptar, rechazar o abstenerse.
    Usa aceptar en devoluciones solo si el producto no se usó, está dentro de
    30 días y hay comprobante. Usa rechazar si incumple una condición o el
    documento excluye el servicio. Usa abstenerse si falta un dato necesario,
    por ejemplo el precio; no uses informar ni inventes el dato.
    """

    consulta: str = dspy.InputField(desc="Consulta ficticia del cliente, con datos del caso")
    documentos: str = dspy.InputField(desc="Política o presupuesto ficticio de Brújula")
    categoria: str = dspy.OutputField(desc="devoluciones | presupuesto | pedido | otro")
    decision: str = dspy.OutputField(
        desc="Escribe exactamente aceptar, rechazar o abstenerse según la Signature"
    )
    fuente: str = dspy.OutputField(
        desc="cita el plazo o la condición concreta; indica el dato ausente si falta"
    )


modelo = modelo_dspy()
lm = dspy.LM(
    f"ollama_chat/{modelo}",
    api_base=api_base_dspy(),
    api_key="ollama",
    temperature=0,
    max_tokens=1024,
    reasoning_effort="none",
    cache=False,
)
dspy.configure(lm=lm)
predictor = dspy.Predict(FirmaDecision)

casos = [
    (
        "Consulta con datos",
        "Tengo unas botas sin usar, entregadas hace 14 días, y conservo el comprobante. "
        "¿Puedo devolverlas?",
        "Política de devoluciones v1: los productos sin usar se devuelven dentro de "
        "30 días naturales desde la entrega y requieren comprobante.",
        "devoluciones",
        "aceptar",
    ),
    (
        "Consulta con dato ausente",
        "¿Cuánto cuesta el seguro ampliado para un paquete de más de 300 euros?",
        "Presupuesto ficticio: Norte Express ofrece seguro ampliado para paquetes "
        "de más de 300 euros. El documento no indica su precio.",
        "presupuesto",
        "abstenerse",
    ),
]

for titulo, consulta, documentos, categoria_esperada, decision_esperada in casos:
    resultado = predictor(consulta=consulta, documentos=documentos)
    valores = {
        "categoria": str(resultado.categoria).strip(),
        "decision": str(resultado.decision).strip().lower(),
        "fuente": str(resultado.fuente).strip(),
    }
    print(f"{titulo} · DSPY_MODEL={modelo}")
    for campo, valor in valores.items():
        print(f"{campo}={valor}")
    campos_presentes = all(valores.values())
    categoria_correcta = valores["categoria"] == categoria_esperada
    decision_correcta = valores["decision"] == decision_esperada
    cita_concreta = (
        "30" in valores["fuente"] and "comprobante" in valores["fuente"].lower()
        if decision_esperada == "aceptar"
        else "precio" in valores["fuente"].lower()
    )
    if not campos_presentes or not categoria_correcta or not decision_correcta or not cita_concreta:
        raise SystemExit(
            f"Comprobación FALLA: campos={campos_presentes}, categoría={categoria_correcta}, "
            f"decisión={decision_correcta}, fuente={cita_concreta}"
        )
    print("Comprobación OK: categoría, decisión y fuente comprobadas")

historia = io.StringIO()
dspy.inspect_history(n=2, file=historia)
marca = "In adhering to this structure, your objective is:"
instruccion = historia.getvalue().rsplit(marca, 1)[-1].split("User message:", 1)[0]
print("Instrucción de la Signature vista con dspy.inspect_history:")
texto = " ".join(instruccion.split())
for linea in textwrap.wrap(texto, width=88):
    print(linea)
