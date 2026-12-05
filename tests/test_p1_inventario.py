"""Pruebas unitarias y de valores límite para el módulo P1 (Inventario)."""

from decimal import Decimal
import pytest

from inventario.excepciones import (
    CantidadInvalidaError,
    MaterialDuplicadoError,
    MaterialInactivoError,
    MaterialNoEncontradoError,
    StockInsuficienteError,
)
from inventario.material import Material


def test_registrar_material_duplicado_lanza_error(gestor_inventario):
    """Partición inválida: no permite registrar un ID de material repetido."""
    duplicado = Material(
        "MP-001",
        "Lámina duplicada",
        "lamina",
        Decimal("10"),
        Decimal("5"),
    )
    with pytest.raises(MaterialDuplicadoError):
        gestor_inventario.registrar_material(duplicado)


@pytest.mark.parametrize("cantidad_invalida", [Decimal("0"), Decimal("-5"), True])
def test_registrar_entrada_cantidad_invalida(gestor_inventario, cantidad_invalida):
    """Valores límite y partición inválida: cantidades <= 0 o booleanos."""
    with pytest.raises(CantidadInvalidaError):
        gestor_inventario.registrar_entrada(
            "MP-001",
            cantidad_invalida,
            "Compra de prueba",
        )


def test_registrar_salida_stock_exacto_y_stock_critico(gestor_inventario):
    """Valor límite: retirar hasta dejar stock_actual == stock_minimo activa alerta."""
    # MP-001 tiene stock_actual=100 y stock_minimo=20. Retirar 80 deja exactamente 20.
    mov = gestor_inventario.registrar_salida(
        "MP-001",
        Decimal("80"),
        "Consumo límite",
    )
    assert mov.stock_posterior == Decimal("20")

    criticos = [m.id_material for m in gestor_inventario.consultar_stock_critico()]
    assert "MP-001" in criticos


def test_registrar_salida_excede_stock_en_un_centavo(gestor_inventario):
    """Valor límite: solicitar stock_actual + 0.01 falla sin modificar existencias."""
    with pytest.raises(StockInsuficienteError):
        gestor_inventario.registrar_salida(
            "MP-003",
            Decimal("60.01"),
            "Exceso límite",
        )
    assert gestor_inventario.buscar_material("MP-003").stock_actual == Decimal("60")


def test_material_dado_de_baja_rechaza_movimientos(gestor_inventario):
    """Partición inválida: un material inactivo no admite entradas ni salidas."""
    gestor_inventario.dar_baja_material("MP-004")
    with pytest.raises(MaterialInactivoError):
        gestor_inventario.registrar_entrada("MP-004", Decimal("5"), "Reingreso")


def test_buscar_material_inexistente(gestor_inventario):
    """Partición inválida: consultar un ID inexistente lanza MaterialNoEncontradoError."""
    with pytest.raises(MaterialNoEncontradoError):
        gestor_inventario.buscar_material("MP-999")
