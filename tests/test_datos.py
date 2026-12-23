"""Pruebas de coherencia de los datos sintéticos y del prefijo de caché."""

import json

from brujula_prompt import datos


def test_pedidos_referencian_clientes_y_productos_existentes():
    clientes = {c["cliente_id"] for c in datos.clientes()}
    productos = {p["producto_id"] for p in datos.productos()}
    for pedido in datos.pedidos():
        assert pedido["cliente_id"] in clientes
    for linea in datos.lineas_pedido():
        assert linea["producto_id"] in productos


def test_importe_pedido_calculado():
    # 50901: Botas Aneto 1 × 129,90 sin descuento.
    assert datos.importe_pedido("50901") == 129.9
    # 50902: Chaqueta Posets 1 × 179,0 con 0,1 de descuento.
    assert datos.importe_pedido("50902") == 161.1


def test_estados_de_pedido_conocidos():
    estados = {p["estado"] for p in datos.pedidos()}
    assert estados <= {"Entregado", "Devuelto", "Cancelado"}


def test_prefijo_estable_suficientemente_largo():
    """El prefijo de la lección de caché debe rozar o pasar 1.024 tokens.

    Con texto en español, ~3 caracteres por token es una cota optimista;
    exigimos al menos 3.500 caracteres para tener margen.
    """
    prefijo = datos.prefijo_estable()
    assert len(prefijo) >= 3500
    assert "Política de devoluciones (Versión 1)" in prefijo
    assert "Política de devoluciones (Versión 2)" in prefijo


def test_la_segunda_consulta_reutilizo_caché():
    """Dato real congelado: la segunda llamada marcó cached_tokens > 0."""
    ruta = datos.DIRECTORIO_DATOS.parent / "fixtures" / "m5-cache-consulta-2.json"
    fixture = json.loads(ruta.read_text(encoding="utf-8"))
    detalles = (fixture["respuesta"].get("usage") or {}).get("input_tokens_details") or {}
    assert detalles.get("cached_tokens", 0) > 0


def test_documento_por_nombre():
    assert "30 días naturales" in datos.documento("politica-v1")
    assert "15 días naturales" in datos.documento("politica-v2")
    assert "14.400" in datos.documento("presupuesto-norte")
    assert "15.800" in datos.documento("presupuesto-sierra")