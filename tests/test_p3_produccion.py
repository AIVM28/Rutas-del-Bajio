"""Pruebas de capacidad, calidad y transición de estados para P3 (Producción)."""

from decimal import Decimal
import pytest

from produccion.calidad import InspeccionCalidad
from produccion.excepciones import DatosProduccionInvalidosError
from produccion.orden_produccion import OrdenProduccion


def test_capacidad_estaciones_y_cuello_botella(gestor_produccion):
    """Verifica tiempo de flujo, cuello de botella, capacidad/hora y lote PED-0101."""
    assert gestor_produccion.calcular_tiempo_flujo() == 50
    cuello = gestor_produccion.obtener_cuello_botella()
    assert cuello.id_estacion == "EST-03"
    assert cuello.tiempo_estandar_minutos == 12
    assert gestor_produccion.calcular_capacidad_hora() == Decimal("5")

    # Valores límite de lote: N=1 (50 min) y N=20 (50 + 19*12 = 278 min)
    assert gestor_produccion.calcular_tiempo_estimado_lote(1) == 50
    assert gestor_produccion.calcular_tiempo_estimado_lote(20) == 278

    utilizacion = gestor_produccion.calcular_utilizacion_estaciones()
    assert utilizacion["EST-03"] == Decimal("100")


def test_calcular_tiempo_estimado_lote_invalido(gestor_produccion):
    """Valores límite inválidos para tamaño de lote."""
    with pytest.raises(ValueError):
        gestor_produccion.calcular_tiempo_estimado_lote(0)


def test_takt_time_valido_e_invalido(gestor_produccion):
    """Partición válida e inválida para cálculo de takt time."""
    assert gestor_produccion.calcular_takt_time(Decimal("480"), 20) == Decimal("24")
    with pytest.raises(ValueError):
        gestor_produccion.calcular_takt_time(Decimal("0"), 20)


def test_transiciones_orden_produccion_y_inspeccion_limites(gestor_produccion):
    """Transición de estados de OrdenProduccion y límites en numero_unidad."""
    orden = OrdenProduccion("ORD-01", None, "GAB-400", 2)
    gestor_produccion.registrar_orden(orden)

    # No se puede iniciar sin liberar
    with pytest.raises(ValueError):
        gestor_produccion.iniciar_orden("ORD-01")

    gestor_produccion.liberar_orden("ORD-01")
    assert gestor_produccion.buscar_orden("ORD-01").estado == "liberada"

    # No se puede cancelar una orden ya liberada
    with pytest.raises(ValueError):
        gestor_produccion.cancelar_orden("ORD-01")

    gestor_produccion.iniciar_orden("ORD-01")
    assert gestor_produccion.buscar_orden("ORD-01").estado == "en_proceso"

    # Valor límite inválido en numero_unidad: 0 y cantidad + 1 (3)
    with pytest.raises(ValueError):
        InspeccionCalidad("INSP-0", "ORD-01", 0, "EST-03", "APROBADO")

    with pytest.raises(DatosProduccionInvalidosError):
        gestor_produccion.registrar_inspeccion(
            InspeccionCalidad("INSP-3", "ORD-01", 3, "EST-03", "APROBADO")
        )
