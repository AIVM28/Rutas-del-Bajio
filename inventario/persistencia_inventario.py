
"""Administra la persistencia del inventario mediante archivos CSV."""

import csv
import os
import shutil
import tempfile
from pathlib import Path

from .material import Material
from .movimiento_inventario import MovimientoInventario
from .excepciones import PersistenciaInventarioError


class PersistenciaInventario:
    """Administra la lectura y escritura de los archivos CSV de inventario.

    Attributes:
        CAMPOS_MATERIALES (list[str]): Columnas requeridas en materiales.csv.
        CAMPOS_MOVIMIENTOS (list[str]): Columnas requeridas en
            movimientos_inventario.csv.
        ruta_materiales (Path): Ubicación del archivo de materiales.
        ruta_movimientos (Path): Ubicación del historial de movimientos.
    """

    CAMPOS_MATERIALES: list[str] = [
        "id_material",
        "nombre",
        "unidad_medida",
        "stock_actual",
        "stock_minimo",
        "activo"
    ]

    CAMPOS_MOVIMIENTOS: list[str] = [
        "id_movimiento",
        "id_material",
        "tipo_movimiento",
        "cantidad",
        "stock_previo",
        "stock_posterior",
        "fecha_hora",
        "motivo",
        "id_orden"
    ]

    ruta_materiales: Path
    ruta_movimientos: Path

    def __init__(
        self,
        ruta_materiales: str | Path | None = None,
        ruta_movimientos: str | Path | None = None
    ) -> None:
        """Inicializa las rutas de los archivos de inventario.

        Args:
            ruta_materiales (str | Path | None): Ubicación del CSV de
                materiales. Si es None, utiliza datos/materiales.csv.
            ruta_movimientos (str | Path | None): Ubicación del CSV de
                movimientos. Si es None, utiliza
                datos/movimientos_inventario.csv.
        """

        directorio_datos = (
            Path(__file__).resolve().parent.parent / "datos"
        )

        if ruta_materiales is None:
            ruta_materiales = directorio_datos / "materiales.csv"

        if ruta_movimientos is None:
            ruta_movimientos = (
                directorio_datos / "movimientos_inventario.csv"
            )

        self.ruta_materiales = Path(ruta_materiales)
        self.ruta_movimientos = Path(ruta_movimientos)

    def _leer_registros(
        self,
        ruta_archivo: Path,
        campos: list[str]
    ) -> list[dict[str, str]]:
        """Lee los registros de un archivo CSV y valida su estructura.

        Args:
            ruta_archivo (Path): Ubicación del archivo que se leerá.
            campos (list[str]): Columnas que debe contener el archivo.

        Returns:
            list[dict[str, str]]: Registros recuperados del archivo CSV.
                Si el archivo no existe, devuelve una lista vacía.

        Raises:
            PersistenciaInventarioError: Si el encabezado, las filas o la
                lectura del archivo presentan problemas.
        """

        if not ruta_archivo.exists():
            return []

        try:
            with ruta_archivo.open(
                "r", encoding="utf-8", newline=""
            ) as archivo:

                lector = csv.DictReader(archivo)

                if lector.fieldnames != campos:
                    raise PersistenciaInventarioError(
                        f"El encabezado de {ruta_archivo.name} no es válido."
                    )

                registros = []

                for numero_linea, fila in enumerate(lector, start=2):
                    if None in fila or any(
                        valor is None for valor in fila.values()
                    ):
                        raise PersistenciaInventarioError(
                            f"Fila incompleta en {ruta_archivo.name}, "
                            f"línea {numero_linea}."
                        )

                    registros.append(fila)

                return registros

        except (OSError, csv.Error) as error:
            raise PersistenciaInventarioError(
                f"No fue posible leer {ruta_archivo.name}: {error}"
            ) from error

    def cargar_materiales(self) -> list[Material]:
        """Carga los materiales registrados en el archivo CSV.

        Returns:
            list[Material]: Materiales recuperados del archivo.

        Raises:
            PersistenciaInventarioError: Si existen registros inválidos,
                identificadores duplicados o problemas de lectura.
        """

        registros = self._leer_registros(
            self.ruta_materiales,
            self.CAMPOS_MATERIALES
        )

        materiales = []
        identificadores = set()

        for numero_linea, registro in enumerate(registros, start=2):
            try:
                material = Material.from_dict(registro)

                if material.id_material in identificadores:
                    raise PersistenciaInventarioError(
                        f"Material duplicado en la línea {numero_linea}: "
                        f"{material.id_material}."
                    )

                identificadores.add(material.id_material)
                materiales.append(material)

            except (KeyError, ValueError, TypeError, ArithmeticError) as error:
                raise PersistenciaInventarioError(
                    f"Registro de material inválido en la línea "
                    f"{numero_linea}: {error}"
                ) from error

        return materiales

    def cargar_movimientos(
        self,
        materiales: list[Material]
    ) -> list[MovimientoInventario]:
        """Carga el historial de movimientos y valida sus referencias.

        Args:
            materiales (list[Material]): Materiales previamente cargados.

        Returns:
            list[MovimientoInventario]: Movimientos recuperados del CSV.

        Raises:
            PersistenciaInventarioError: Si existen registros inválidos,
                movimientos duplicados o referencias inexistentes.
        """

        registros = self._leer_registros(
            self.ruta_movimientos,
            self.CAMPOS_MOVIMIENTOS
        )

        identificadores_materiales = {
            material.id_material for material in materiales
        }

        movimientos = []
        identificadores_movimientos = set()

        for numero_linea, registro in enumerate(registros, start=2):
            try:
                movimiento = MovimientoInventario.from_dict(registro)

                if movimiento.id_movimiento in identificadores_movimientos:
                    raise PersistenciaInventarioError(
                        f"Movimiento duplicado en la línea {numero_linea}: "
                        f"{movimiento.id_movimiento}."
                    )

                if movimiento.id_material not in identificadores_materiales:
                    raise PersistenciaInventarioError(
                        f"El movimiento de la línea {numero_linea} "
                        f"referencia un material inexistente: "
                        f"{movimiento.id_material}."
                    )

                identificadores_movimientos.add(
                    movimiento.id_movimiento
                )
                movimientos.append(movimiento)

            except (KeyError, ValueError, TypeError, ArithmeticError) as error:
                raise PersistenciaInventarioError(
                    f"Registro de movimiento inválido en la línea "
                    f"{numero_linea}: {error}"
                ) from error

        return movimientos

    def _crear_archivo_temporal(
        self,
        ruta_archivo: Path,
        campos: list[str],
        registros: list[Material] | list[MovimientoInventario]
    ) -> Path:
        """Crea un archivo CSV temporal sin modificar el archivo original.

        Args:
            ruta_archivo (Path): Ubicación del archivo definitivo.
            campos (list[str]): Columnas del archivo CSV.
            registros (list[Material] | list[MovimientoInventario]):
                Objetos que se convertirán en registros CSV.

        Returns:
            Path: Ubicación del archivo temporal creado.

        Raises:
            PersistenciaInventarioError: Si no es posible crear o escribir
                el archivo temporal.
        """

        archivo_temporal = None

        try:
            ruta_archivo.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="",
                prefix=f".{ruta_archivo.name}.",
                suffix=".tmp",
                dir=ruta_archivo.parent,
                delete=False
            ) as archivo:

                archivo_temporal = Path(archivo.name)

                escritor = csv.DictWriter(
                    archivo,
                    fieldnames=campos
                )

                escritor.writeheader()

                for registro in registros:
                    escritor.writerow(registro.to_dict())

            return archivo_temporal

        except (OSError, csv.Error, TypeError, ValueError) as error:
            if archivo_temporal is not None:
                archivo_temporal.unlink(missing_ok=True)

            raise PersistenciaInventarioError(
                f"No fue posible preparar {ruta_archivo.name}: {error}"
            ) from error

    def _crear_respaldo(self, ruta_archivo: Path) -> Path | None:
        """Crea una copia de respaldo de un archivo existente.

        Args:
            ruta_archivo (Path): Archivo del que se realizará el respaldo.

        Returns:
            Path | None: Ubicación del respaldo o None si el archivo
                todavía no existe.
        """

        if not ruta_archivo.exists():
            return None

        respaldo = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                prefix=f".{ruta_archivo.name}.",
                suffix=".bak",
                dir=ruta_archivo.parent,
                delete=False
            ) as archivo:

                respaldo = Path(archivo.name)

            shutil.copy2(ruta_archivo, respaldo)
            return respaldo

        except OSError:
            if respaldo is not None:
                respaldo.unlink(missing_ok=True)
            raise

    def guardar_materiales(self, materiales: list[Material]) -> None:
        """Guarda los materiales en su archivo CSV.

        Args:
            materiales (list[Material]): Materiales que se almacenarán.

        Raises:
            PersistenciaInventarioError: Si ocurre un error al guardar
                el archivo.
        """

        temporal = self._crear_archivo_temporal(
            self.ruta_materiales,
            self.CAMPOS_MATERIALES,
            materiales
        )

        try:
            os.replace(temporal, self.ruta_materiales)

        except OSError as error:
            raise PersistenciaInventarioError(
                f"No fue posible guardar los materiales: {error}"
            ) from error

        finally:
            temporal.unlink(missing_ok=True)

    def guardar_movimientos(
        self,
        movimientos: list[MovimientoInventario]
    ) -> None:
        """Guarda el historial de movimientos en su archivo CSV.

        Args:
            movimientos (list[MovimientoInventario]):
                Movimientos que se almacenarán.

        Raises:
            PersistenciaInventarioError: Si ocurre un error al guardar
                el archivo.
        """

        temporal = self._crear_archivo_temporal(
            self.ruta_movimientos,
            self.CAMPOS_MOVIMIENTOS,
            movimientos
        )

        try:
            os.replace(temporal, self.ruta_movimientos)

        except OSError as error:
            raise PersistenciaInventarioError(
                f"No fue posible guardar los movimientos: {error}"
            ) from error

        finally:
            temporal.unlink(missing_ok=True)

    def guardar_inventario(
        self,
        materiales: list[Material],
        movimientos: list[MovimientoInventario]
    ) -> None:
        """Guarda materiales y movimientos de manera coordinada.

        Primero prepara ambos archivos temporales y sus respaldos.
        Después reemplaza los archivos definitivos. Si ocurre un error
        durante el reemplazo, intenta restaurar los archivos anteriores.

        Args:
            materiales (list[Material]): Estado actualizado del inventario.
            movimientos (list[MovimientoInventario]): Historial actualizado.

        Raises:
            PersistenciaInventarioError: Si ocurre un error durante el
                guardado o no es posible restaurar los archivos anteriores.
        """

        identificadores_materiales = {
            material.id_material for material in materiales
        }

        # Comprobar que cada movimiento tenga un material relacionado.
        for movimiento in movimientos:
            if movimiento.id_material not in identificadores_materiales:
                raise PersistenciaInventarioError(
                    f"El movimiento {movimiento.id_movimiento} "
                    f"referencia un material inexistente."
                )

        archivos = [
            (
                self.ruta_materiales,
                self.CAMPOS_MATERIALES,
                materiales
            ),
            (
                self.ruta_movimientos,
                self.CAMPOS_MOVIMIENTOS,
                movimientos
            )
        ]

        temporales: dict[Path, Path] = {}
        respaldos: dict[Path, Path | None] = {}
        reemplazados = []
        respaldo_pendiente = False

        try:
            # Preparar ambos archivos antes de modificar los definitivos.
            for ruta, campos, registros in archivos:
                temporales[ruta] = self._crear_archivo_temporal(
                    ruta,
                    campos,
                    registros
                )

            # Crear respaldos para poder revertir los cambios.
            for ruta, _, _ in archivos:
                respaldos[ruta] = self._crear_respaldo(ruta)

            # Reemplazar los archivos definitivos.
            for ruta, _, _ in archivos:
                os.replace(temporales[ruta], ruta)
                reemplazados.append(ruta)

        except (OSError, PersistenciaInventarioError) as error:

            errores_restauracion = []

            # Intentar regresar los archivos a su estado anterior.
            for ruta in reversed(reemplazados):
                respaldo = respaldos.get(ruta)

                try:
                    if respaldo is not None:
                        os.replace(respaldo, ruta)
                    else:
                        ruta.unlink(missing_ok=True)

                except OSError as error_restauracion:
                    errores_restauracion.append(
                        f"{ruta.name}: {error_restauracion}"
                    )

            if errores_restauracion:
                respaldo_pendiente = True

                raise PersistenciaInventarioError(
                    "Falló el guardado y también la restauración. "
                    "Se conservaron los respaldos disponibles: "
                    f"{errores_restauracion}"
                ) from error

            raise PersistenciaInventarioError(
                f"No fue posible guardar el inventario: {error}"
            ) from error

        finally:
            # Eliminar los archivos temporales que ya no se necesitan.
            for temporal in temporales.values():
                temporal.unlink(missing_ok=True)

            # Conservar los respaldos únicamente si falló la restauración.
            if not respaldo_pendiente:
                for respaldo in respaldos.values():
                    if respaldo is not None:
                        respaldo.unlink(missing_ok=True)
