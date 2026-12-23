"""Ejemplos de DSPy para el módulo 11.

DSPy es un extra opcional porque pesa (litellm y sus dependencias):

    uv sync --locked --extra dspy

Sin el extra instalado, las demos del módulo 11 ejecutan la misma tarea con
el proveedor fixture y muestran el código DSPy correspondiente.
"""

from __future__ import annotations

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


class FirmaDecision(dspy.Signature):
    """Clasifica una consulta de Brújula y decide según la política de la tienda."""

    consulta: str = dspy.InputField(desc="Mensaje del cliente")
    documentos: str = dspy.InputField(desc="Texto de la política que se puede citar")
    categoria: str = dspy.OutputField(desc="devoluciones | presupuesto | pedido | otro")
    decision: str = dspy.OutputField(desc="aceptar | rechazar | informar | abstenerse")
    fuente: str = dspy.OutputField(desc="Documento y apartado que respaldan la respuesta")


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
        """Clasifica una consulta de Brújula y decide según la política de la tienda."""

        consulta: str = dspy.InputField(desc="Mensaje del cliente")
        documentos: str = dspy.InputField(desc="Texto de la política que se puede citar")
        categoria: str = dspy.OutputField(desc="devoluciones | presupuesto | pedido | otro")
        decision: str = dspy.OutputField(desc="aceptar | rechazar | informar | abstenerse")
        fuente: str = dspy.OutputField(desc="Documento y apartado que respaldan la respuesta")

    return FirmaDecision


def predecir(consulta: str, documentos: str, cliente):
    """Ejecuta la firma con el cliente real, sin pasar por el cliente fixture."""
    if not DSPY_DISPONIBLE:
        raise RuntimeError(
            "DSPy no está instalado: uv sync --locked --extra dspy"
        )
    import dspy

    lm = dspy.LM(
        f"openai/{cliente.modelo}",
        api_key=cliente.api_key,
        api_base=cliente.base_url,
    )
    dspy.configure(lm=lm)
    programa = dspy.Predict(firma())
    return programa(consulta=consulta, documentos=documentos)
