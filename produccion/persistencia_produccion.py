
"""
Módulo encargado de la persistencia de producción.

Permite guardar y recuperar órdenes, estaciones, listas de
materiales e inspecciones mediante archivos CSV.
"""

import csv
import os

from pathlib import Path
from tempfile import NamedTemporaryFile

from produccion.orden_produccion import OrdenProduccion
from produccion.estacion import Estacion
from produccion.bom import BOM
from produccion.calidad import InspeccionCalidad

from produccion.excepciones import (
    PersistenciaProduccionError,
    DatosProduccionInvalidosError
)


class PersistenciaProduccion:
    """
    Gestiona los archivos CSV del módulo de producción.

    Attributes:
        directorio (Path): Carpeta donde se almacenan los CSV.
    """

    COLUMNAS_ORDENES = [
        "id_orden",
        "id_pedido",
        "producto",
        "cantidad",
        "estado",
        "fecha_creacion",
        "fecha_liberacion",
        "fecha_inicio",
        "fecha_finalizacion",
        "fecha_cancelacion"
    ]

    COLUMNAS_ESTACIONES = [
        "id_estacion",
        "nombre",
        "tiempo_estandar_minutos",
        "secuencia"
    ]

    COLUMNAS_BOM = [
        "id_bom",
        "producto",
        "materiales"
    ]

    COLUMNAS_INSPECCIONES = [
        "id_inspeccion",
        "id_orden",
        "numero_unidad",
        "id_estacion",
        "resultado",
        "observaciones",
        "fecha_inspeccion"
    ]

    def __init__(
        self,
        directorio: str | Path = "datos"
    ) -> None:
        """
        Inicializa las rutas de persistencia.

        Args:
            directorio: Carpeta donde se guardarán los archivos CSV.

        Raises:
            PersistenciaProduccionError: Si no es posible crear
                la carpeta de persistencia.
        """

        self.directorio = Path(directorio)

        try:
            self.directorio.mkdir(
                parents=True,
                exist_ok=True
            )
        except OSError as error:
            raise PersistenciaProduccionError(
                "No fue posible crear la carpeta de producción."
            ) from error

        self.archivo_ordenes = (
            self.directorio / "ordenes_produccion.csv"
        )

        self.archivo_estaciones = (
            self.directorio / "estaciones.csv"
        )

        self.archivo_bom = (
            self.directorio / "bom.csv"
        )

        self.archivo_inspecciones = (
            self.directorio / "inspecciones_calidad.csv"
        )

    def _leer_registros(
        self,
        archivo: Path,
        columnas: list[str]
    ) -> list[dict[str, str]]:
        """
        Lee los registros de un archivo CSV.

        Args:
            archivo: Ruta del archivo CSV.
            columnas: Encabezados esperados.

        Returns:
            list[dict[str, str]]: Registros encontrados.

        Raises:
            PersistenciaProduccionError: Si ocurre un error
                de lectura.
            DatosProduccionInvalidosError: Si la estructura
                del archivo no es válida.
        """

        if not archivo.exists():
            return []

        try:
            with archivo.open(
                "r",
                encoding="utf-8",
                newline=""
            ) as archivo_csv:

                lector = csv.DictReader(archivo_csv)

                if lector.fieldnames != columnas:
                    raise DatosProduccionInvalidosError(
                        f"Encabezados incorrectos en {archivo.name}."
                    )

                registros = []

                for numero, fila in enumerate(lector, start=2):

                    if None in fila or any(
                        valor is None for valor in fila.values()
                    ):
                        raise DatosProduccionInvalidosError(
                            f"Registro incompleto en "
                            f"{archivo.name}, línea {numero}."
                        )

                    registros.append(fila)

                return registros

        except (OSError, csv.Error) as error:
            raise PersistenciaProduccionError(
                f"No fue posible leer {archivo.name}."
            ) from error

    def _guardar_registros(
        self,
        archivo: Path,
        columnas: list[str],
        registros: list[dict[str, str]]
    ) -> None:
        """
        Guarda registros mediante un archivo temporal.

        La sustitución se realiza cuando el temporal está completo,
        para evitar dejar un CSV principal escrito parcialmente.

        Args:
            archivo: Archivo CSV de destino.
            columnas: Encabezados del archivo.
            registros: Filas que se guardarán.

        Raises:
            PersistenciaProduccionError: Si ocurre un error
                durante la escritura.
        """

        temporal = None

        try:
            with NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="",
                suffix=".tmp",
                dir=self.directorio,
                delete=False
            ) as archivo_temporal:

                temporal = Path(archivo_temporal.name)

                escritor = csv.DictWriter(
                    archivo_temporal,
                    fieldnames=columnas,
                    extrasaction="raise"
                )

                escritor.writeheader()
                escritor.writerows(registros)

            os.replace(temporal, archivo)

        except (OSError, csv.Error, ValueError) as error:

            if temporal is not None:
                temporal.unlink(missing_ok=True)

            raise PersistenciaProduccionError(
                f"No fue posible guardar {archivo.name}."
            ) from error

    @staticmethod
    def _validar_identificadores(
        objetos: list,
        atributo: str,
        descripcion: str
    ) -> None:
        """
        Comprueba que los identificadores sean únicos.

        Args:
            objetos: Lista de objetos.
            atributo: Nombre del atributo identificador.
            descripcion: Descripción del tipo de registro.

        Raises:
            DatosProduccionInvalidosError: Si hay identificadores
                duplicados.
        """

        identificadores = [
            getattr(objeto, atributo) for objeto in objetos
        ]

        if len(identificadores) != len(set(identificadores)):
            raise DatosProduccionInvalidosError(
                f"Existen identificadores duplicados en {descripcion}."
            )

    # ---------------------------------------------------------
    # ÓRDENES DE PRODUCCIÓN
    # ---------------------------------------------------------

    def cargar_ordenes(self) -> list[OrdenProduccion]:
        """
        Carga las órdenes desde el archivo CSV.

        Returns:
            list[OrdenProduccion]: Órdenes recuperadas.
        """

        try:
            registros = self._leer_registros(
                self.archivo_ordenes,
                self.COLUMNAS_ORDENES
            )

            ordenes = [
                OrdenProduccion.from_dict(registro)
                for registro in registros
            ]

            self._validar_identificadores(
                ordenes,
                "id_orden",
                "órdenes"
            )

            return ordenes

        except (ValueError, KeyError, TypeError) as error:
            raise DatosProduccionInvalidosError(
                "Los datos de las órdenes no son válidos."
            ) from error

    def guardar_ordenes(
        self,
        ordenes: list[OrdenProduccion]
    ) -> None:
        """
        Guarda las órdenes de producción.

        Args:
            ordenes: Lista de órdenes que se almacenarán.
        """

        self._validar_identificadores(
            ordenes,
            "id_orden",
            "órdenes"
        )

        registros = [
            orden.to_dict() for orden in ordenes
        ]

        self._guardar_registros(
            self.archivo_ordenes,
            self.COLUMNAS_ORDENES,
            registros
        )

    # ---------------------------------------------------------
    # ESTACIONES
    # ---------------------------------------------------------

    def cargar_estaciones(self) -> list[Estacion]:
        """
        Carga las estaciones desde el archivo CSV.

        Returns:
            list[Estacion]: Estaciones recuperadas.
        """

        try:
            registros = self._leer_registros(
                self.archivo_estaciones,
                self.COLUMNAS_ESTACIONES
            )

            estaciones = [
                Estacion.from_dict(registro)
                for registro in registros
            ]

            self._validar_identificadores(
                estaciones,
                "id_estacion",
                "estaciones"
            )

            secuencias = [
                estacion.secuencia for estacion in estaciones
            ]

            if len(secuencias) != len(set(secuencias)):
                raise DatosProduccionInvalidosError(
                    "Existen secuencias duplicadas en las estaciones."
                )

            return sorted(
                estaciones,
                key=lambda estacion: estacion.secuencia
            )

        except (ValueError, KeyError, TypeError) as error:
            raise DatosProduccionInvalidosError(
                "Los datos de las estaciones no son válidos."
            ) from error

    def guardar_estaciones(
        self,
        estaciones: list[Estacion]
    ) -> None:
        """
        Guarda las estaciones de trabajo.

        Args:
            estaciones: Lista de estaciones que se almacenarán.
        """

        self._validar_identificadores(
            estaciones,
            "id_estacion",
            "estaciones"
        )

        secuencias = [
            estacion.secuencia for estacion in estaciones
        ]

        if len(secuencias) != len(set(secuencias)):
            raise DatosProduccionInvalidosError(
                "Existen secuencias duplicadas en las estaciones."
            )

        registros = [
            estacion.to_dict() for estacion in estaciones
        ]

        self._guardar_registros(
            self.archivo_estaciones,
            self.COLUMNAS_ESTACIONES,
            registros
        )

    # ---------------------------------------------------------
    # LISTAS DE MATERIALES
    # ---------------------------------------------------------

    def cargar_boms(self) -> list[BOM]:
        """
        Carga las listas de materiales.

        Returns:
            list[BOM]: Listas de materiales recuperadas.
        """

        try:
            registros = self._leer_registros(
                self.archivo_bom,
                self.COLUMNAS_BOM
            )

            boms = [
                BOM.from_dict(registro)
                for registro in registros
            ]

            self._validar_identificadores(
                boms,
                "id_bom",
                "listas de materiales"
            )

            return boms

        except (ValueError, KeyError, TypeError) as error:
            raise DatosProduccionInvalidosError(
                "Los datos de las BOM no son válidos."
            ) from error

    def guardar_boms(self, boms: list[BOM]) -> None:
        """
        Guarda las listas de materiales.

        Args:
            boms: Listas de materiales que se almacenarán.
        """

        self._validar_identificadores(
            boms,
            "id_bom",
            "listas de materiales"
        )

        registros = [
            bom.to_dict() for bom in boms
        ]

        self._guardar_registros(
            self.archivo_bom,
            self.COLUMNAS_BOM,
            registros
        )

    # ---------------------------------------------------------
    # INSPECCIONES DE CALIDAD
    # ---------------------------------------------------------

    def cargar_inspecciones(
        self
    ) -> list[InspeccionCalidad]:
        """
        Carga el historial de inspecciones de calidad.

        Returns:
            list[InspeccionCalidad]: Inspecciones recuperadas.
        """

        try:
            registros = self._leer_registros(
                self.archivo_inspecciones,
                self.COLUMNAS_INSPECCIONES
            )

            inspecciones = [
                InspeccionCalidad.from_dict(registro)
                for registro in registros
            ]

            self._validar_identificadores(
                inspecciones,
                "id_inspeccion",
                "inspecciones"
            )

            return inspecciones

        except (ValueError, KeyError, TypeError) as error:
            raise DatosProduccionInvalidosError(
                "Los datos de las inspecciones no son válidos."
            ) from error

    def guardar_inspecciones(
        self,
        inspecciones: list[InspeccionCalidad]
    ) -> None:
        """
        Guarda el historial de inspecciones.

        Args:
            inspecciones: Inspecciones que se almacenarán.
        """

        self._validar_identificadores(
            inspecciones,
            "id_inspeccion",
            "inspecciones"
        )

        registros = [
            inspeccion.to_dict()
            for inspeccion in inspecciones
        ]

        self._guardar_registros(
            self.archivo_inspecciones,
            self.COLUMNAS_INSPECCIONES,
            registros
        )
