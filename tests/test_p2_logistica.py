"""Pruebas de transición de estados, valores límite y reglas para P2 (Logística)."""

import pytest

from rutas_app.excepciones import (
    ReferenciaInvalidaError,
    TransicionInvalidaError,
)
from rutas_app.pedido import Pedido


@pytest.mark.parametrize("cantidad_invalida", [0, -1, True])
def test_pedido_cantidad_invalida_lanza_value_error(gestores_p2, cantidad_invalida):
    """Valores límite y partición inválida en la cantidad del pedido."""
    gestor_clientes, _, _ = gestores_p2
    cliente = gestor_clientes.buscar_cliente("CLI-01")
    with pytest.raises(ValueError):
        Pedido(
            folio="PED-ERR",
            cliente=cliente,
            producto="GAB-400",
            cantidad=cantidad_invalida,
            origen="Celaya",
            destino="Guanajuato",
            fecha="2026-12-08",
        )


def test_pedido_cantidad_limite_minimo_uno(gestores_p2):
    """Valor límite inferior válido: cantidad igual a 1."""
    gestor_clientes, _, gestor_pedidos = gestores_p2
    cliente = gestor_clientes.buscar_cliente("CLI-01")
    pedido = Pedido(
        folio="PED-MIN",
        cliente=cliente,
        producto="GAB-400",
        cantidad=1,
        origen="Celaya",
        destino="Guanajuato",
        fecha="2026-12-08",
    )
    gestor_pedidos.agregar_pedido(pedido)
    assert gestor_pedidos.buscar_pedido("PED-MIN").cantidad == 1


def test_asignar_ruta_incompatible_lanza_referencia_invalida(gestores_p2):
    """Tabla de decisión: ruta con distinto origen/destino debe rechazarse."""
    _, _, gestor_pedidos = gestores_p2
    with pytest.raises(ReferenciaInvalidaError):
        gestor_pedidos.asignar_ruta("PED-0101", "RUT-02")


def test_transicion_estados_pedido_flujo_completo(gestores_p2):
    """Transición de estados válida: pendiente -> en_transito -> entregado."""
    _, _, gestor_pedidos = gestores_p2
    gestor_pedidos.asignar_ruta("PED-0101", "RUT-01")
    gestor_pedidos.cambiar_estado("PED-0101", "en_transito")
    assert gestor_pedidos.buscar_pedido("PED-0101").situacion == "en_transito"

    gestor_pedidos.cambiar_estado("PED-0101", "entregado")
    assert gestor_pedidos.buscar_pedido("PED-0101").situacion == "entregado"


def test_transicion_estados_pedido_invalida(gestores_p2):
    """Transición de estados inválida: no permite saltar ni reabrir cancelado."""
    _, _, gestor_pedidos = gestores_p2
    with pytest.raises(TransicionInvalidaError):
        gestor_pedidos.cambiar_estado("PED-0101", "entregado")

    gestor_pedidos.cancelar_pedido("PED-0101")
    with pytest.raises(TransicionInvalidaError):
        gestor_pedidos.cambiar_estado("PED-0101", "en_transito")
