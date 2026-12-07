"""Ejecuta la demostración integrada de Rutas del Bajío."""

import argparse
from pathlib import Path

from inventario.gestor_inventario import GestorInventario
from inventario.persistencia_inventario import PersistenciaInventario

from rutas_app.gestor_clientes import GestorClientes
from rutas_app.gestor_rutas import GestorRutas
from rutas_app.gestor_pedidos import GestorPedidos

from produccion.gestor_produccion import GestorProduccion
from produccion.persistencia_produccion import PersistenciaProduccion
from produccion.orden_produccion import OrdenProduccion
from produccion.calidad import InspeccionCalidad


ID_PEDIDO = "PED-0101"
ID_ORDEN = "ORD-0101"
ID_RUTA = "RUT-01"
CANTIDAD_UNIDADES = 20

ESTACIONES_CALIDAD = ("EST-03", "EST-04", "EST-06")


def obtener_directorio_datos() -> Path:
    """Obtiene el directorio de datos desde la terminal."""

    parser = argparse.ArgumentParser(
        description="Ejecuta la demostración integrada."
    )

    parser.add_argument(
        "--datos-dir",
        default="datos_demo",
        help="Directorio que contiene los datos de demostración."
    )

    argumentos = parser.parse_args()
    directorio = Path(argumentos.datos_dir)

    if not directorio.is_absolute():
        directorio = Path(__file__).resolve().parent / directorio

    return directorio


def inicializar_gestores(directorio: Path):
    """Inicializa P1, P2 y P3 utilizando el mismo directorio."""

    persistencia_inventario = PersistenciaInventario(
        ruta_materiales=directorio / "materiales.csv",
        ruta_movimientos=directorio / "movimientos_inventario.csv"
    )

    gestor_inventario = GestorInventario(
        persistencia=persistencia_inventario
    )

    gestor_clientes = GestorClientes(
        directorio / "clientes.csv"
    )

    gestor_rutas = GestorRutas(
        directorio / "rutas.csv"
    )

    gestor_pedidos = GestorPedidos(
        gestor_clientes,
        gestor_rutas,
        directorio / "pedidos.csv"
    )

    persistencia_produccion = PersistenciaProduccion(
        directorio=directorio
    )

    gestor_produccion = GestorProduccion(
        gestor_inventario,
        gestor_pedidos,
        persistencia=persistencia_produccion
    )

    return gestor_inventario, gestor_pedidos, gestor_produccion


def obtener_pedido(gestor_pedidos, folio: str):
    """Obtiene un pedido o detiene la demostración si no existe."""

    pedido = gestor_pedidos.buscar_pedido(folio)

    if pedido is None:
        raise RuntimeError(
            f"No se encontró el pedido {folio}."
        )

    return pedido


def obtener_orden(gestor_produccion, id_orden: str):
    """Obtiene una orden de producción o detiene la demostración."""

    orden = gestor_produccion.buscar_orden(id_orden)

    if orden is None:
        raise RuntimeError(
            f"No se encontró la orden {id_orden}."
        )

    return orden


def obtener_cliente_pedido(pedido):
    """Comprueba que el pedido tenga un cliente asociado."""

    cliente = pedido.cliente

    if cliente is None:
        raise RuntimeError(
            f"El pedido {pedido.folio} no tiene un cliente asociado."
        )

    return cliente


def obtener_ruta_pedido(pedido):
    """Comprueba que el pedido tenga una ruta asignada."""

    ruta = pedido.ruta

    if ruta is None:
        raise RuntimeError(
            f"El pedido {pedido.folio} todavía no tiene una ruta asignada."
        )

    return ruta


def validar_escenario(
    gestor_inventario,
    gestor_pedidos,
    gestor_produccion
) -> None:
    """Comprueba que el escenario esté preparado y sin ejecutar."""

    pedido = obtener_pedido(
        gestor_pedidos,
        ID_PEDIDO
    )

    if pedido.situacion != "pendiente":
        raise RuntimeError(
            "El pedido ya fue procesado o cambió de estado. "
            "Prepara un directorio nuevo para repetir la demostración."
        )

    if gestor_produccion.listar_ordenes():
        raise RuntimeError(
            "Ya existen órdenes de producción en este directorio."
        )

    if gestor_produccion.listar_inspecciones():
        raise RuntimeError(
            "Ya existen inspecciones en este directorio."
        )

    if len(gestor_inventario.consultar_movimientos()) != 4:
        raise RuntimeError(
            "El inventario no tiene únicamente los cuatro "
            "movimientos iniciales esperados."
        )

    if (
        pedido.producto != "GAB-400"
        or pedido.cantidad != CANTIDAD_UNIDADES
    ):
        raise RuntimeError(
            "El pedido no coincide con el escenario esperado."
        )


def ejecutar_demostracion(directorio: Path) -> None:
    """Ejecuta el proceso integrado de inventario a logística."""

    if not directorio.exists():
        raise FileNotFoundError(
            f"No existe el directorio: {directorio}. "
            "Primero prepara los datos de demostración."
        )

    print("=" * 60)
    print("DEMOSTRACIÓN INTEGRADA - RUTAS DEL BAJÍO")
    print("=" * 60)

    print(f"\nDirectorio de datos: {directorio}")

    (
        gestor_inventario,
        gestor_pedidos,
        gestor_produccion
    ) = inicializar_gestores(directorio)

    validar_escenario(
        gestor_inventario,
        gestor_pedidos,
        gestor_produccion
    )

    # --------------------------------------------------
    # 1. CONSULTAR PEDIDO E INVENTARIO
    # --------------------------------------------------

    print("\n1. PEDIDO E INVENTARIO")

    pedido = obtener_pedido(
        gestor_pedidos,
        ID_PEDIDO
    )

    cliente = obtener_cliente_pedido(pedido)

    print(f"Pedido: {pedido.folio}")
    print(f"Cliente: {cliente.nombre}")
    print(f"Producto: {pedido.producto}")
    print(f"Cantidad: {pedido.cantidad}")
    print(f"Estado: {pedido.situacion}")

    print("\nExistencias iniciales:")

    for material in gestor_inventario.listar_materiales():
        print(
            f"{material.id_material}: "
            f"{material.stock_actual} {material.unidad_medida}"
        )

    # --------------------------------------------------
    # 2. REGISTRAR ORDEN DE PRODUCCIÓN
    # --------------------------------------------------

    print("\n2. REGISTRO DE ORDEN DE PRODUCCIÓN")

    orden = OrdenProduccion(
        id_orden=ID_ORDEN,
        id_pedido=ID_PEDIDO,
        producto="GAB-400",
        cantidad=CANTIDAD_UNIDADES
    )

    gestor_produccion.registrar_orden(orden)

    print(f"Orden registrada: {ID_ORDEN}")
    print(f"Estado inicial: {orden.estado}")

    # --------------------------------------------------
    # 3. LIBERAR ORDEN Y CONSUMIR MATERIALES
    # --------------------------------------------------

    print("\n3. LIBERACIÓN Y CONSUMO DE MATERIALES")

    movimientos = gestor_produccion.liberar_orden(ID_ORDEN)

    print(f"Orden liberada: {ID_ORDEN}")
    print(f"Movimientos de salida generados: {len(movimientos)}")

    for movimiento in movimientos:
        print(
            f"{movimiento.id_material}: "
            f"salida de {movimiento.cantidad}"
        )

    print("\nExistencias después del consumo:")

    for material in gestor_inventario.listar_materiales():
        print(
            f"{material.id_material}: "
            f"{material.stock_actual} {material.unidad_medida}"
        )

    # --------------------------------------------------
    # 4. INICIAR PRODUCCIÓN
    # --------------------------------------------------

    print("\n4. INICIO DE PRODUCCIÓN")

    gestor_produccion.iniciar_orden(ID_ORDEN)

    orden = obtener_orden(
        gestor_produccion,
        ID_ORDEN
    )

    print(f"Orden: {orden.id_orden}")
    print(f"Estado: {orden.estado}")

    # --------------------------------------------------
    # 5. REGISTRAR INSPECCIONES DE CALIDAD
    # --------------------------------------------------

    print("\n5. INSPECCIONES DE CALIDAD")

    contador = 1

    for numero_unidad in range(1, CANTIDAD_UNIDADES + 1):

        for estacion in ESTACIONES_CALIDAD:

            inspeccion = InspeccionCalidad(
                id_inspeccion=f"INS-{contador:03d}",
                id_orden=ID_ORDEN,
                numero_unidad=numero_unidad,
                id_estacion=estacion,
                resultado="APROBADO"
            )

            gestor_produccion.registrar_inspeccion(inspeccion)

            contador += 1

    inspecciones = gestor_produccion.listar_inspecciones(
        ID_ORDEN
    )

    print(f"Unidades inspeccionadas: {CANTIDAD_UNIDADES}")
    print(f"Estaciones de control: {len(ESTACIONES_CALIDAD)}")
    print(f"Inspecciones registradas: {len(inspecciones)}")
    print("Resultados: todas las inspecciones fueron APROBADO.")

    # --------------------------------------------------
    # 6. FINALIZAR ORDEN
    # --------------------------------------------------

    print("\n6. FINALIZACIÓN DE PRODUCCIÓN")

    gestor_produccion.finalizar_orden(ID_ORDEN)

    orden = obtener_orden(
        gestor_produccion,
        ID_ORDEN
    )

    print(f"Orden: {orden.id_orden}")
    print(f"Estado final: {orden.estado}")

    # --------------------------------------------------
    # 7. VALIDAR AUTORIZACIÓN DE ENTREGA
    # --------------------------------------------------

    print("\n7. VALIDACIÓN DE CALIDAD PARA ENTREGA")

    autorizada = gestor_produccion.puede_entregarse(
        ID_ORDEN
    )

    print(f"¿Puede entregarse la producción?: {autorizada}")

    if not autorizada:
        raise RuntimeError(
            "La producción no cumple las condiciones de entrega."
        )

    # --------------------------------------------------
    # 8. ASIGNAR RUTA
    # --------------------------------------------------

    print("\n8. ASIGNACIÓN DE RUTA")

    gestor_produccion.asignar_ruta_pedido(
        ID_PEDIDO,
        ID_RUTA
    )

    pedido = obtener_pedido(
        gestor_pedidos,
        ID_PEDIDO
    )

    ruta = obtener_ruta_pedido(pedido)

    print(f"Pedido: {pedido.folio}")
    print(f"Ruta asignada: {ruta.clave}")

    print(
        f"Recorrido: {ruta.origen} - "
        f"{ruta.destino}"
    )

    # --------------------------------------------------
    # 9. INICIAR TRÁNSITO
    # --------------------------------------------------

    print("\n9. INICIO DE TRÁNSITO")

    gestor_produccion.iniciar_transito_pedido(
        ID_PEDIDO
    )

    pedido = obtener_pedido(
        gestor_pedidos,
        ID_PEDIDO
    )

    ruta = obtener_ruta_pedido(pedido)

    print(f"Pedido: {pedido.folio}")
    print(f"Estado: {pedido.situacion}")
    print(f"Ruta: {ruta.clave}")

        # --------------------------------------------------
    # 10. CONFIRMAR RECEPCIÓN EN DESTINO
    # --------------------------------------------------

    print("\n10. CONFIRMACIÓN DE RECEPCIÓN")

    pedido = obtener_pedido(
        gestor_pedidos,
        ID_PEDIDO
    )

    if pedido.situacion != "en_transito":
        raise RuntimeError(
            "No se puede confirmar la recepción: "
            "el pedido no está en tránsito."
        )

    print(f"Llegada simulada al destino: {pedido.destino}")

    gestor_pedidos.cambiar_estado(
        ID_PEDIDO,
        "entregado"
    )

    pedido = obtener_pedido(
        gestor_pedidos,
        ID_PEDIDO
    )

    if pedido.situacion != "entregado":
        raise RuntimeError(
            "No se pudo confirmar la recepción del pedido."
        )

    print(f"Pedido: {pedido.folio}")
    print("Recepción confirmada correctamente.")
    print(f"Estado final: {pedido.situacion}")

    # --------------------------------------------------
    # RESUMEN FINAL
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("DEMOSTRACIÓN FINALIZADA CORRECTAMENTE")
    print("=" * 60)

    print(f"Pedido: {ID_PEDIDO}")
    print(f"Orden: {ID_ORDEN}")
    print("Producto: GAB-400")
    print(f"Unidades producidas: {CANTIDAD_UNIDADES}")
    print(f"Inspecciones: {len(inspecciones)}")
    print(f"Estado de producción: {orden.estado}")
    print(f"Autorización de entrega: {autorizada}")
    print(f"Ruta: {ruta.clave}")
    print(f"Estado del pedido: {pedido.situacion}")


def main() -> None:
    directorio = obtener_directorio_datos()
    ejecutar_demostracion(directorio)


if __name__ == "__main__":
    main()