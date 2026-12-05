
"""Administra clientes y conserva sus datos en un archivo CSV."""

import csv
from collections.abc import Callable
from pathlib import Path

from .cliente import Cliente
from .excepciones import ReferenciaInvalidaError


class GestorClientes:
    """Administra los clientes registrados y su archivo CSV.

    Attributes:
        CAMPOS_CSV (list[str]): Columnas requeridas en el archivo de clientes.
        ruta_archivo (Path): Ubicación del archivo CSV.
        clientes (list[Cliente]): Clientes cargados en memoria.
        _comprobador_referencias: Función para comprobar pedidos asociados.
    """

    CAMPOS_CSV: list[str] = ["clave", "nombre", "ciudad", "telefono"]
    ruta_archivo: Path
    clientes: list[Cliente]
    _comprobador_referencias: Callable[[str], bool] | None

    def __init__(
        self,
        ruta_archivo: str | Path | None = None
    ) -> None:
        """Inicializa el gestor y carga los clientes existentes.

        Args:
            ruta_archivo: Ubicación del CSV. Si es None, se utiliza
                datos/clientes.csv del proyecto.

        Raises:
            ValueError: Si el encabezado, las filas o las claves no son válidos.
            OSError: Si ocurre un error al acceder al archivo.
        """

        if ruta_archivo is None:
            ruta_archivo = (
                Path(__file__).resolve().parent.parent
                / "datos"
                / "clientes.csv"
            )

        self.ruta_archivo = Path(ruta_archivo)
        self.clientes: list[Cliente] = []
        self._comprobador_referencias = None

        self.cargar()

    def configurar_comprobador_referencias(
        self,
        comprobador: Callable[[str], bool]
    ) -> None:
        """Configura la función que comprueba referencias de pedidos.

        Args:
            comprobador: Función que recibe una clave de cliente y devuelve
                True si existen pedidos asociados.

        Raises:
            TypeError: Si el comprobador no es una función válida.
        """
        if not callable(comprobador):
            raise TypeError(
                "El comprobador de referencias debe ser una función."
            )

        self._comprobador_referencias = comprobador

    def cargar(self) -> None:
        """Carga los clientes desde el archivo CSV.

        El contenido se valida antes de reemplazar la lista en memoria.
        Si el archivo no existe, el gestor inicia con una lista vacía.

        Raises:
            ValueError: Si el encabezado es incorrecto, hay filas incompletas
                o existen claves duplicadas.
            OSError: Si ocurre un error de lectura.
        """

        if not self.ruta_archivo.exists():
            self.clientes = []
            return

        with self.ruta_archivo.open(
            "r", encoding="utf-8", newline=""
        ) as archivo:
            lector = csv.DictReader(archivo)

            if lector.fieldnames != self.CAMPOS_CSV:
                raise ValueError(
                    "El encabezado del CSV de clientes no es válido."
                )

            clientes_cargados = []
            claves = set()

            for numero_linea, fila in enumerate(lector, start=2):
                if None in fila or any(
                    valor is None for valor in fila.values()
                ):
                    raise ValueError(
                        f"Fila incompleta o incorrecta: {numero_linea}."
                    )

                cliente = Cliente.from_dict(fila)

                if cliente.clave in claves:
                    raise ValueError(
                        f"Clave de cliente duplicada: {cliente.clave}."
                    )

                claves.add(cliente.clave)
                clientes_cargados.append(cliente)

        self.clientes = clientes_cargados

    def guardar(self) -> None:
        """Guarda todos los clientes actuales en el archivo CSV.

        Crea la carpeta contenedora cuando todavía no existe y escribe
        el encabezado junto con los registros actuales.

        Raises:
            OSError: Si no es posible crear la carpeta o escribir el archivo.
        """

        self.ruta_archivo.parent.mkdir(
            parents=True, exist_ok=True
        )

        with self.ruta_archivo.open(
            "w", encoding="utf-8", newline=""
        ) as archivo:
            escritor = csv.DictWriter(
                archivo,
                fieldnames=self.CAMPOS_CSV
            )

            escritor.writeheader()

            for cliente in self.clientes:
                escritor.writerow(cliente.to_dict())

    def listar_clientes(self) -> list[Cliente]:
        """Devuelve una copia de la lista de clientes.

        Returns:
            list[Cliente]: Clientes registrados en el gestor.
        """
        return self.clientes.copy()

    def buscar_cliente(self, clave: str) -> Cliente | None:
        """Busca un cliente mediante su clave.

        Args:
            clave: Identificador del cliente que se desea localizar.

        Returns:
            Cliente | None: Cliente encontrado o None si no existe.
        """

        for cliente in self.clientes:
            if cliente.clave == clave:
                return cliente

        return None

    def agregar_cliente(self, cliente: Cliente) -> None:
        """Registra un cliente nuevo y guarda los cambios.

        Args:
            cliente: Cliente que se desea incorporar.

        Raises:
            TypeError: Si el objeto recibido no es una instancia de Cliente.
            ValueError: Si ya existe un cliente con la misma clave.
            OSError: Si falla la escritura del CSV. La lista se revierte.
        """

        if not isinstance(cliente, Cliente):
            raise TypeError(
                "El elemento que se agregará debe ser un Cliente."
            )

        if self.buscar_cliente(cliente.clave) is not None:
            raise ValueError(
                f"Ya existe el cliente con clave '{cliente.clave}'."
            )

        self.clientes.append(cliente)

        try:
            self.guardar()
        except Exception:
            self.clientes.pop()
            raise

    def actualizar_cliente(
        self,
        clave: str,
        cliente_actualizado: Cliente
    ) -> None:
        """Actualiza los datos de un cliente sin modificar su clave.

        Args:
            clave: Clave del cliente que se actualizará.
            cliente_actualizado: Nueva información del cliente.

        Raises:
            ValueError: Si la clave del objeto actualizado no coincide.
            KeyError: Si no existe el cliente solicitado.
            OSError: Si falla el guardado. Se restaura el objeto anterior.
        """

        if cliente_actualizado.clave != clave:
            raise ValueError(
                "La clave del cliente debe mantenerse al actualizarlo."
            )

        for indice, cliente in enumerate(self.clientes):
            if cliente.clave == clave:
                self.clientes[indice] = cliente_actualizado

                try:
                    self.guardar()
                except Exception:
                    self.clientes[indice] = cliente
                    raise

                return

        raise KeyError(f"No existe el cliente '{clave}'.")

    def eliminar_cliente(self, clave: str) -> None:
        """Elimina un cliente si no tiene pedidos asociados.

        Args:
            clave: Clave del cliente que se desea eliminar.

        Raises:
            KeyError: Si no existe el cliente solicitado.
            ReferenciaInvalidaError: Si existen pedidos asociados al cliente.
            OSError: Si falla el guardado. Se reinserta el cliente
                en su posición original.
        """

        for indice, cliente in enumerate(self.clientes):
            if cliente.clave == clave:

                if (
                    self._comprobador_referencias is not None
                    and self._comprobador_referencias(clave)
                ):
                    raise ReferenciaInvalidaError(
                        "No se puede eliminar el cliente "
                        f"'{clave}' porque tiene pedidos asociados."
                    )

                eliminado = self.clientes.pop(indice)

                try:
                    self.guardar()
                except Exception:
                    self.clientes.insert(indice, eliminado)
                    raise

                return

        raise KeyError(f"No existe el cliente '{clave}'.")
