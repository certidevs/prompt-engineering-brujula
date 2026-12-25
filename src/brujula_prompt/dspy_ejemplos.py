"""Ejemplos de DSPy para el módulo 11.

DSPy es un extra opcional porque pesa (litellm y sus dependencias):

    uv sync --locked --extra dspy

Sin el extra instalado, las demos del módulo 11 ejecutan la misma tarea con
el proveedor fixture y muestran el código DSPy correspondiente.
"""

from __future__ import annotations

from .configuracion import api_base_dspy, modelo_dspy

try:  # pragma: no cover - depende del extra opcional
    import dspy  # noqa: F401

    DSPY_DISPONIBLE = True
except ImportError:  # pragma: no cover
    dspy = None  # type: ignore[assignment]
    DSPY_DISPONIBLE = False

# Código que la lección tutorial-prompt-engineering-dspy-introduccion muestra
# y ejecuta en modo real. Se conserva como texto para poder imprimirlo también
# sin DSPy instalado.
FIRMA_CODIGO = '''import dspy
from brujula_prompt.configuracion import api_base_dspy, modelo_dspy


class FirmaDecision(dspy.Signature):
    """Clasifica con los documentos y cita el apartado concreto.

    El campo decision debe ser exactamente aceptar, rechazar o abstenerse.
    Usa aceptar en devoluciones solo si el producto no se usó, está dentro de
    30 días y hay comprobante. Usa rechazar si incumple una condición o el
    documento excluye el servicio. Usa abstenerse si falta un dato necesario,
    por ejemplo el precio; no uses informar ni inventes el dato.
    """

    consulta: str = dspy.InputField(
        desc="Mensaje ficticio del cliente, con datos del caso"
    )
    documentos: str = dspy.InputField(
        desc="Política o presupuesto ficticio de Brújula"
    )
    categoria: str = dspy.OutputField(desc="devoluciones | presupuesto | pedido | otro")
    decision: str = dspy.OutputField(
        desc="Escribe exactamente aceptar, rechazar o abstenerse según la Signature"
    )
    fuente: str = dspy.OutputField(
        desc="cita el plazo o la condición concreta, o indica el dato ausente"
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
programa = dspy.Predict(FirmaDecision)
'''


def firma():
    """Devuelve la firma DSPy; exige el extra instalado."""
    if not DSPY_DISPONIBLE:
        raise RuntimeError(
            "DSPy no está instalado: uv sync --locked --extra dspy "
            "(la demostración sin red no lo necesita)"
        )
    import dspy

    class FirmaDecision(dspy.Signature):
        """Clasifica con los documentos y cita el apartado concreto.

        El campo decision debe ser exactamente aceptar, rechazar o abstenerse.
        Usa aceptar en devoluciones solo si el producto no se usó, está dentro de
        30 días y hay comprobante. Usa rechazar si incumple una condición o el
        documento excluye el servicio. Usa abstenerse si falta un dato necesario,
        por ejemplo el precio; no uses informar ni inventes el dato.
        """

        consulta: str = dspy.InputField(
            desc="Mensaje ficticio del cliente, con datos del caso"
        )
        documentos: str = dspy.InputField(
            desc="Política o presupuesto ficticio de Brújula"
        )
        categoria: str = dspy.OutputField(desc="devoluciones | presupuesto | pedido | otro")
        decision: str = dspy.OutputField(
            desc="Escribe exactamente aceptar, rechazar o abstenerse según la Signature"
        )
        fuente: str = dspy.OutputField(
            desc="cita el plazo o la condición concreta, o indica el dato ausente"
        )

    return FirmaDecision


def predecir(consulta: str, documentos: str, cliente):
    """Ejecuta la firma con Ollama local o con el proveedor API elegido."""
    if not DSPY_DISPONIBLE:
        raise RuntimeError(
            "DSPy no está instalado: uv sync --locked --extra dspy"
        )
    import dspy

    from .cliente import ClienteOllama

    if isinstance(cliente, ClienteOllama):
        lm = dspy.LM(
            f"ollama_chat/{modelo_dspy()}",
            api_base=api_base_dspy(cliente.base_url),
            api_key="ollama",
            temperature=0,
            max_tokens=1024,
            reasoning_effort="none",
            cache=False,
        )
    else:
        lm = dspy.LM(
            f"openai/{modelo_dspy()}",
            api_key=cliente.api_key,
            api_base=cliente.base_url,
        )
    dspy.configure(lm=lm)
    programa = dspy.Predict(firma())
    return programa(consulta=consulta, documentos=documentos)
