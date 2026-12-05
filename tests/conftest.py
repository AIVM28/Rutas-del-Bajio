"""Fixtures compartidas con datos del caso para la suite de pytest."""

from decimal import Decimal
import pytest

from inventario.gestor_inventario import GestorInventario
from inventario.material import Material
from inventario.persistencia_inventario import PersistenciaInventario
from produccion.bom import BOM
from produccion.gestor_produccion import GestorProduccion
from produccion.persistencia_produccion import PersistenciaProduccion
from rutas_app.cliente import Cliente
from rutas_app.gestor_clientes import GestorClientes
from rutas_app.gestor_pedidos import GestorPedidos
from rutas_app.gestor_rutas import GestorRutas
from rutas_app.pedido import Pedido
from rutas_app.ruta import Ruta


@pytest.fixture
def gestor_inventario(tmp_path):
    """Crea un GestorInventario aislado con materiales MP-001 a MP-004."""
    persistencia = PersistenciaInventario(
        ruta_materiales=tmp_path / "materiales.csv",
        ruta_movimientos=tmp_path / "movimientos_inventario.csv",
    )
    gestor = GestorInventario(persistencia=persistencia)

    materiales = [
        Material(
            "MP-001",
            "Lámina de acero calibre 20",
            "lamina",
            Decimal("100"),
            Decimal("20"),
        ),
        Material(
            "MP-002",
            "Tornillo hexagonal 1/4",
            "pieza",
            Decimal("500"),
            Decimal("100"),
        ),
        Material(
            "MP-003",
            "Pintura industrial gris RAL 7035",
            "litro",
            Decimal("60"),
            Decimal("10"),
        ),
        Material(
            "MP-004",
            "Cable eléctrico calibre 12 AWG",
            "metro",
            Decimal("300"),
            Decimal("50"),
        ),
    ]
    for material in materiales:
        gestor.registrar_material(material)

    return gestor


@pytest.fixture
def gestores_p2(tmp_path):
    """Crea gestores de clientes, rutas y pedidos aislados con el caso PED-0101."""
    gestor_clientes = GestorClientes(tmp_path / "clientes.csv")
    gestor_rutas = GestorRutas(tmp_path / "rutas.csv")
    gestor_pedidos = GestorPedidos(
        gestor_clientes,
        gestor_rutas,
        tmp_path / "pedidos.csv",
    )

    cliente = Cliente(
        "CLI-01",
        "Constructora Guanajuato S.A.",
        "Guanajuato",
        "4771234567",
    )
    gestor_clientes.agregar_cliente(cliente)

    ruta = Ruta(
        "RUT-01",
        "Celaya",
        "Guanajuato",
        95.0,
        80,
        "Rutas del Bajío",
    )
    gestor_rutas.agregar_ruta(ruta)

    ruta_invalida = Ruta(
        "RUT-02",
        "León",
        "Querétaro",
        170.0,
        140,
        "Rutas del Bajío",
    )
    gestor_rutas.agregar_ruta(ruta_invalida)

    pedido = Pedido(
        folio="PED-0101",
        cliente=cliente,
        producto="GAB-400",
        cantidad=20,
        origen="Celaya",
        destino="Guanajuato",
        fecha="2026-12-08",
    )
    gestor_pedidos.agregar_pedido(pedido)

    return gestor_clientes, gestor_rutas, gestor_pedidos


@pytest.fixture
def gestor_produccion(tmp_path, gestor_inventario, gestores_p2):
    """Crea GestorProduccion integrado con P1, P2 y la BOM de GAB-400."""
    _, _, gestor_pedidos = gestores_p2
    persistencia = PersistenciaProduccion(directorio=tmp_path)
    gestor = GestorProduccion(
        gestor_inventario=gestor_inventario,
        gestor_pedidos=gestor_pedidos,
        persistencia=persistencia,
    )

    bom = BOM(
        id_bom="BOM-GAB-400",
        producto="GAB-400",
        materiales={
            "MP-001": Decimal("2"),
            "MP-002": Decimal("10"),
            "MP-003": Decimal("1"),
            "MP-004": Decimal("5"),
        },
    )
    gestor.registrar_bom(bom)
    return gestor
