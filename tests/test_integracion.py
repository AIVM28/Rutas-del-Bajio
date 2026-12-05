"""Pruebas de integración de los 4 puntos entre P1, P2 y P3."""

from decimal import Decimal
import pytest

from inventario.excepciones import StockInsuficienteError
from produccion.calidad import InspeccionCalidad
from produccion.excepciones import DatosProduccionInvalidosError
from produccion.orden_produccion import OrdenProduccion


def test_punto1_orden_vinculada_a_pedido_y_validaciones(gestor_produccion):
    """Punto 1: Pedido -> Orden de producción (válida, sin pedido e inconsistente)."""
    # Orden sin pedido (reposición de inventario) es válida
    orden_stock = OrdenProduccion("ORD-STOCK", None, "GAB-400", 5)
    gestor_produccion.registrar_orden(orden_stock)
    assert gestor_produccion.buscar_orden("ORD-STOCK").id_pedido is None

    # Orden con pedido inexistente debe rechazarse
    orden_invalida = OrdenProduccion("ORD-ERR", "PED-9999", "GAB-400", 20)
    with pytest.raises(DatosProduccionInvalidosError):
        gestor_produccion.registrar_orden(orden_invalida)


def test_punto2_liberacion_todo_o_nada_sin_descuentos_parciales(
    gestor_inventario,
    gestor_produccion,
):
    """Punto 2: Orden -> Inventario bajo regla todo o nada."""
    # PED-0101 pide 20 unidades de GAB-400.
    # Requerimiento MP-001: 40 (hay 100), MP-002: 200 (hay 500),
    # MP-003: 20 (hay 60), MP-004: 100 (hay 300).
    # Dejamos MP-004 en 99 para forzar fallo en el último material.
    gestor_inventario.registrar_salida(
        "MP-004",
        Decimal("201"),
        "Ajuste para prueba todo o nada",
    )
    assert gestor_inventario.buscar_material("MP-004").stock_actual == Decimal("99")

    orden = OrdenProduccion("ORD-0101", "PED-0101", "GAB-400", 20)
    gestor_produccion.registrar_orden(orden)

    with pytest.raises(StockInsuficienteError):
        gestor_produccion.liberar_orden("ORD-0101")

    # Ningún material debió descontarse y la orden debe seguir pendiente
    assert gestor_produccion.buscar_orden("ORD-0101").estado == "pendiente"
    assert gestor_inventario.buscar_material("MP-001").stock_actual == Decimal("100")
    assert gestor_inventario.buscar_material("MP-002").stock_actual == Decimal("500")
    assert gestor_inventario.buscar_material("MP-003").stock_actual == Decimal("60")
    assert gestor_inventario.buscar_material("MP-004").stock_actual == Decimal("99")


def test_punto4_flujo_completo_punta_a_punta_habilita_entrega(
    gestor_inventario,
    gestores_p2,
    gestor_produccion,
):
    """Puntos 1, 2, 3 y 4: Flujo completo desde PED-0101 hasta tránsito."""
    _, _, gestor_pedidos = gestores_p2

    orden = OrdenProduccion("ORD-0101", "PED-0101", "GAB-400", 20)
    gestor_produccion.registrar_orden(orden)

    movimientos = gestor_produccion.liberar_orden("ORD-0101")
    assert len(movimientos) == 4
    assert gestor_produccion.buscar_orden("ORD-0101").estado == "liberada"
    assert gestor_inventario.buscar_material("MP-001").stock_actual == Decimal("60")

    gestor_produccion.iniciar_orden("ORD-0101")

    # Antes de terminar inspecciones, no puede asignarse ruta ni iniciar tránsito
    with pytest.raises(DatosProduccionInvalidosError):
        gestor_produccion.asignar_ruta_pedido("PED-0101", "RUT-01")

    # Inspección completa en EST-03, EST-04 y EST-06 para las 20 unidades
    contador = 1
    for unidad in range(1, 21):
        for estacion in ("EST-03", "EST-04", "EST-06"):
            gestor_produccion.registrar_inspeccion(
                InspeccionCalidad(
                    f"INSP-{contador:03d}",
                    "ORD-0101",
                    unidad,
                    estacion,
                    "APROBADO",
                )
            )
            contador += 1

    gestor_produccion.finalizar_orden("ORD-0101")
    assert gestor_produccion.buscar_orden("ORD-0101").estado == "terminada"
    assert gestor_produccion.puede_entregarse("ORD-0101") is True

    # Ahora sí habilita asignación de ruta y tránsito en P2
    gestor_produccion.asignar_ruta_pedido("PED-0101", "RUT-01")
    gestor_produccion.iniciar_transito_pedido("PED-0101")
    pedido_final = gestor_pedidos.buscar_pedido("PED-0101")
    assert pedido_final.situacion == "en_transito"
    assert pedido_final.ruta.clave == "RUT-01"
