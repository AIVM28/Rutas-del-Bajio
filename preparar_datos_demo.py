
"""Prepara los datos iniciales para la demostración de Rutas del Bajío."""

import argparse
from decimal import Decimal
from pathlib import Path

from inventario.material import Material
from inventario.gestor_inventario import GestorInventario
from inventario.persistencia_inventario import PersistenciaInventario

from rutas_app.cliente import Cliente
from rutas_app.ruta import Ruta
from rutas_app.pedido import Pedido
from rutas_app.gestor_clientes import GestorClientes
from rutas_app.gestor_rutas import GestorRutas
from rutas_app.gestor_pedidos import GestorPedidos

from produccion.bom import BOM
from produccion.gestor_produccion import GestorProduccion
from produccion.persistencia_produccion import PersistenciaProduccion


ARCHIVOS_INICIALES = [
    "materiales.csv",
    "movimientos_inventario.csv",
    "clientes.csv",
    "rutas.csv",
    "pedidos.csv",
    "ordenes_produccion.csv",
    "bom.csv",
    "inspecciones_calidad.csv",
]


def obtener_directorio_datos() -> Path:
    """Obtiene el directorio donde se prepararán los datos."""
    parser = argparse.ArgumentParser(
        description="Prepara los datos de demostración."
    )
    parser.add_argument(
        "--datos-dir",
        default="datos_demo",
        help="Directorio donde se almacenarán los CSV."
    )

    argumentos = parser.parse_args()
    directorio = Path(argumentos.datos_dir)

    if not directorio.is_absolute():
        directorio = Path(__file__).resolve().parent / directorio

    directorio.mkdir(parents=True, exist_ok=True)

    return directorio


def validar_directorio(directorio: Path) -> None:
    """Evita sobrescribir una demostración previamente preparada."""
    existentes = [
        nombre
        for nombre in ARCHIVOS_INICIALES
        if (directorio / nombre).exists()
    ]

    if existentes:
        raise RuntimeError(
            "El directorio ya contiene archivos de datos: "
            + ", ".join(existentes)
            + ". Utiliza un directorio vacío para preparar la demostración."
        )


def preparar_datos(directorio: Path) -> None:
    """Registra los catálogos y el pedido inicial del escenario."""

    print("Preparando datos de Rutas del Bajío...")
    print(f"Directorio: {directorio}")

    # --------------------------------------------------
    # P1 - INVENTARIO
    # --------------------------------------------------

    persistencia_inventario = PersistenciaInventario(
        ruta_materiales=directorio / "materiales.csv",
        ruta_movimientos=directorio / "movimientos_inventario.csv"
    )

    gestor_inventario = GestorInventario(
        persistencia=persistencia_inventario
    )

    materiales = [
        Material(
            "MP-001",
            "Lámina de acero calibre 20",
            "Kg",
            Decimal("450"),
            Decimal("200")
        ),
        Material(
            "MP-002",
            "Tornillo hexagonal 1/4",
            "pieza",
            Decimal("12000"),
            Decimal("5000")
        ),
        Material(
            "MP-003",
            "Pintura industrial gris RAL 7035",
            "litro",
            Decimal("80"),
            Decimal("100")
        ),
        Material(
            "MP-004",
            "Cable eléctrico calibre 12 AWG",
            "metro",
            Decimal("300"),
            Decimal("150")
        )
    ]

    for material in materiales:
        gestor_inventario.registrar_material(material)

    # --------------------------------------------------
    # P2 - CLIENTES, RUTAS Y PEDIDOS
    # --------------------------------------------------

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

    cliente = Cliente(
        "CLI-010",
        "Constructora Guanajuato S.A.",
        "Guanajuato",
        "4771234567"
    )

    gestor_clientes.agregar_cliente(cliente)

    rutas = [
        Ruta(
            "RUT-01",
            "Celaya",
            "Guanajuato Capital",
            95.0,
            80,
            "Rutas del Bajío"
        ),
        Ruta(
            "RUT-02",
            "León",
            "Querétaro",
            170.0,
            140,
            "Rutas del Bajío"
        )
    ]

    for ruta in rutas:
        gestor_rutas.agregar_ruta(ruta)

    pedido = Pedido(
        folio="PED-0101",
        cliente=cliente,
        producto="GAB-400",
        cantidad=20,
        origen="Celaya",
        destino="Guanajuato Capital",
        fecha="2026-10-19"
    )

    gestor_pedidos.agregar_pedido(pedido)

    # --------------------------------------------------
    # P3 - PRODUCCIÓN Y CALIDAD
    # --------------------------------------------------

    persistencia_produccion = PersistenciaProduccion(
        directorio=directorio
    )

    gestor_produccion = GestorProduccion(
        gestor_inventario,
        gestor_pedidos,
        persistencia=persistencia_produccion
    )

    bom = BOM(
        id_bom="BOM-GAB-400",
        producto="GAB-400",
        materiales={
            "MP-001": Decimal("6"),
            "MP-002": Decimal("16"),
            "MP-003": Decimal("0.5"),
            "MP-004": Decimal("3")
        }
    )

    gestor_produccion.registrar_bom(bom)

    # --------------------------------------------------
    # RESUMEN
    # --------------------------------------------------

    print("\nDatos preparados correctamente.")
    print("\nResumen:")

    print(
        f"Materiales registrados: "
        f"{len(gestor_inventario.listar_materiales())}"
    )

    print(
        f"Movimientos iniciales: "
        f"{len(gestor_inventario.consultar_movimientos())}"
    )

    print(
        f"Clientes registrados: "
        f"{len(gestor_clientes.listar_clientes())}"
    )

    print(
        f"Rutas registradas: "
        f"{len(gestor_rutas.listar_rutas())}"
    )

    print(
        f"Pedidos registrados: "
        f"{len(gestor_pedidos.listar_pedidos())}"
    )

    print(
        f"Listas de materiales: "
        f"{len(gestor_produccion.listar_boms())}"
    )

    print(
        f"Estaciones registradas: "
        f"{len(gestor_produccion.listar_estaciones())}"
    )


def main() -> None:
    directorio = obtener_directorio_datos()
    validar_directorio(directorio)
    preparar_datos(directorio)


if __name__ == "__main__":
    main()
