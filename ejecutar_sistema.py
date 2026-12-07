"""Punto de entrada del sistema integrado Rutas del Bajío."""

import argparse
from pathlib import Path

from inventario.gestor_inventario import GestorInventario
from inventario.persistencia_inventario import PersistenciaInventario

from rutas_app.gestor_clientes import GestorClientes
from rutas_app.gestor_rutas import GestorRutas
from rutas_app.gestor_pedidos import GestorPedidos

from produccion.gestor_produccion import GestorProduccion
from produccion.persistencia_produccion import PersistenciaProduccion


def obtener_directorio_datos() -> Path:
    """Obtiene el directorio de datos indicado desde la terminal."""

    parser = argparse.ArgumentParser(
        description="Inicializa el sistema Rutas del Bajío."
    )

    parser.add_argument(
        "--datos-dir",
        default="datos",
        help="Directorio donde se encuentran los archivos CSV."
    )

    argumentos = parser.parse_args()

    directorio = Path(argumentos.datos_dir)

    if not directorio.is_absolute():
        directorio = Path(__file__).resolve().parent / directorio

    directorio.mkdir(parents=True, exist_ok=True)

    return directorio


def main() -> None:
    """Inicializa e integra los tres módulos del sistema."""

    directorio_datos = obtener_directorio_datos()

    print("Iniciando sistema Rutas del Bajío...")
    print(f"Directorio de datos: {directorio_datos}")

    # P1: Inventario.
    persistencia_inventario = PersistenciaInventario(
        ruta_materiales=directorio_datos / "materiales.csv",
        ruta_movimientos=(
            directorio_datos / "movimientos_inventario.csv"
        )
    )

    gestor_inventario = GestorInventario(
        persistencia=persistencia_inventario
    )

    # P2: Clientes, rutas y pedidos.
    gestor_clientes = GestorClientes(
        directorio_datos / "clientes.csv"
    )

    gestor_rutas = GestorRutas(
        directorio_datos / "rutas.csv"
    )

    gestor_pedidos = GestorPedidos(
        gestor_clientes,
        gestor_rutas,
        ruta_archivo=directorio_datos / "pedidos.csv"
    )

    # P3: Producción y calidad.
    persistencia_produccion = PersistenciaProduccion(
        directorio=directorio_datos
    )

    gestor_produccion = GestorProduccion(
        gestor_inventario,
        gestor_pedidos,
        persistencia=persistencia_produccion
    )

    # Mostrar resumen de los registros cargados.
    print("\nSistema inicializado correctamente.")
    print("\nResumen de información cargada:")

    print(
        f"Materiales registrados: "
        f"{len(gestor_inventario.materiales)}"
    )
    print(
        f"Movimientos de inventario: "
        f"{len(gestor_inventario.movimientos)}"
    )
    print(
        f"Clientes registrados: "
        f"{len(gestor_clientes.clientes)}"
    )
    print(
        f"Rutas registradas: "
        f"{len(gestor_rutas.rutas)}"
    )
    print(
        f"Pedidos registrados: "
        f"{len(gestor_pedidos.pedidos)}"
    )
    print(
        f"Órdenes de producción: "
        f"{len(gestor_produccion.ordenes)}"
    )
    print(
        f"Listas de materiales (BOM): "
        f"{len(gestor_produccion.boms)}"
    )
    print(
        f"Estaciones registradas: "
        f"{len(gestor_produccion.estaciones)}"
    )
    print(
        f"Inspecciones de calidad: "
        f"{len(gestor_produccion.inspecciones)}"
    )


if __name__ == "__main__":
    main()