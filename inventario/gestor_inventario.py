
"""Administra las operaciones y reglas de negocio del inventario."""

from datetime import datetime
from decimal import Decimal, InvalidOperation

from .material import Material
from .movimiento_inventario import MovimientoInventario
from .persistencia_inventario import PersistenciaInventario
from .excepciones import (
    MaterialNoEncontradoError,
    MaterialDuplicadoError,
    CantidadInvalidaError,
    StockInsuficienteError,
    MaterialInactivoError
)


class GestorInventario:
    """Administra materiales, existencias y movimientos del inventario.

    Attributes:
        persistencia (PersistenciaInventario): Encargado de guardar y
            recuperar los archivos CSV.
        materiales (list[Material]): Materiales registrados en memoria.
        movimientos (list[MovimientoInventario]): Historial de movimientos.
    """

    persistencia: PersistenciaInventario
    materiales: list[Material]
    movimientos: list[MovimientoInventario]

    def __init__(
        self,
        persistencia: PersistenciaInventario | None = None
    ) -> None:
        """Inicializa el gestor y carga la información del inventario.

        Args:
            persistencia (PersistenciaInventario | None): Componente
                encargado de la persistencia. Si es None, utiliza las
                rutas CSV predeterminadas del proyecto.

        Raises:
            PersistenciaInventarioError: Si ocurre un problema al cargar
                la información almacenada.
        """

        self.persistencia = (
            persistencia
            if persistencia is not None
            else PersistenciaInventario()
        )

        self.materiales = self.persistencia.cargar_materiales()
        self.movimientos = self.persistencia.cargar_movimientos(
            self.materiales
        )

    def _guardar_cambios(
        self,
        materiales: list[Material],
        movimientos: list[MovimientoInventario]
    ) -> None:
        """Guarda los cambios antes de actualizar el estado en memoria.

        Args:
            materiales (list[Material]): Nueva lista de materiales.
            movimientos (list[MovimientoInventario]): Nuevo historial.

        Raises:
            PersistenciaInventarioError: Si no es posible guardar ambos CSV.
        """

        # La persistencia se realiza antes de sustituir las listas actuales.
        self.persistencia.guardar_inventario(
            materiales,
            movimientos
        )

        self.materiales = materiales
        self.movimientos = movimientos

    def _buscar_indice(self, id_material: str) -> int:
        """Localiza la posición de un material mediante su identificador.

        Args:
            id_material (str): Identificador del material.

        Returns:
            int: Posición del material dentro de la lista.

        Raises:
            MaterialNoEncontradoError: Si el material no existe.
        """

        for indice, material in enumerate(self.materiales):
            if material.id_material == id_material:
                return indice

        raise MaterialNoEncontradoError(
            f"No existe el material '{id_material}'."
        )

    def _copiar_material(self, material: Material) -> Material:
        """Construye una copia independiente de un material.

        Args:
            material (Material): Material que se desea copiar.

        Returns:
            Material: Nueva instancia con los mismos atributos.
        """

        return Material.from_dict(material.to_dict())

    def _copiar_movimiento(
        self,
        movimiento: MovimientoInventario
    ) -> MovimientoInventario:
        """Construye una copia independiente de un movimiento.

        Args:
            movimiento (MovimientoInventario): Movimiento que se desea copiar.

        Returns:
            MovimientoInventario: Nueva instancia con los mismos atributos.
        """

        return MovimientoInventario.from_dict(
            movimiento.to_dict()
        )
    def _convertir_cantidad(self, cantidad: Decimal) -> Decimal:
        """Convierte y valida una cantidad para operaciones de inventario.

        Args:
            cantidad (Decimal): Cantidad recibida para una operación.

        Returns:
            Decimal: Cantidad validada.

        Raises:
            CantidadInvalidaError: Si la cantidad no es finita o positiva.
        """

        if isinstance(cantidad, bool):
            raise CantidadInvalidaError(
                "La cantidad debe ser un valor numérico positivo."
            )

        try:
            cantidad = Decimal(str(cantidad))
        except (InvalidOperation, TypeError, ValueError):
            raise CantidadInvalidaError(
                "La cantidad debe tener un formato numérico válido."
            ) from None

        if not cantidad.is_finite() or cantidad <= 0:
            raise CantidadInvalidaError(
                "La cantidad debe ser mayor que cero."
            )

        return cantidad

    def _generar_id_movimiento(
        self,
        movimientos: list[MovimientoInventario]
    ) -> str:
        """Genera un identificador consecutivo para un nuevo movimiento.

        Args:
            movimientos (list[MovimientoInventario]): Historial existente.

        Returns:
            str: Identificador único con el formato MOV-0001.
        """

        identificadores = {
            movimiento.id_movimiento
            for movimiento in movimientos
        }

        consecutivo = 1

        while f"MOV-{consecutivo:04d}" in identificadores:
            consecutivo += 1

        return f"MOV-{consecutivo:04d}"

    def _crear_movimiento(
        self,
        movimientos: list[MovimientoInventario],
        material: Material,
        tipo_movimiento: str,
        cantidad: Decimal,
        stock_previo: Decimal,
        stock_posterior: Decimal,
        motivo: str,
        id_orden: str | None = None
    ) -> MovimientoInventario:
        """Construye y registra un movimiento en una lista de trabajo.

        Args:
            movimientos (list[MovimientoInventario]): Historial de trabajo.
            material (Material): Material afectado.
            tipo_movimiento (str): ENTRADA o SALIDA.
            cantidad (Decimal): Cantidad modificada.
            stock_previo (Decimal): Existencia anterior.
            stock_posterior (Decimal): Existencia resultante.
            motivo (str): Causa del movimiento.
            id_orden (str | None): Orden relacionada, si corresponde.

        Returns:
            MovimientoInventario: Movimiento creado.
        """

        movimiento = MovimientoInventario(
            id_movimiento=self._generar_id_movimiento(movimientos),
            id_material=material.id_material,
            tipo_movimiento=tipo_movimiento,
            cantidad=cantidad,
            stock_previo=stock_previo,
            stock_posterior=stock_posterior,
            fecha_hora=datetime.now(),
            motivo=motivo,
            id_orden=id_orden
        )

        movimientos.append(movimiento)

        return movimiento

    def registrar_material(self, material: Material) -> Material:
        """Registra un material nuevo en el inventario.

        Si el material tiene existencias iniciales mayores que cero,
        se genera un movimiento de entrada para conservar la trazabilidad.

        Args:
            material (Material): Material que se desea registrar.

        Returns:
            Material: Material registrado.

        Raises:
            TypeError: Si el objeto recibido no es un Material.
            MaterialDuplicadoError: Si el identificador ya existe.
            PersistenciaInventarioError: Si falla el almacenamiento.
        """

        if not isinstance(material, Material):
            raise TypeError(
                "El elemento que se registrará debe ser un Material."
            )

        if any(
            existente.id_material == material.id_material
            for existente in self.materiales
        ):
            raise MaterialDuplicadoError(
                f"Ya existe el material '{material.id_material}'."
            )

        nuevo_material = self._copiar_material(material)

        nuevos_materiales = self.materiales.copy()
        nuevos_materiales.append(nuevo_material)

        nuevos_movimientos = self.movimientos.copy()

        if nuevo_material.stock_actual > 0:
            self._crear_movimiento(
                movimientos=nuevos_movimientos,
                material=nuevo_material,
                tipo_movimiento="ENTRADA",
                cantidad=nuevo_material.stock_actual,
                stock_previo=Decimal("0"),
                stock_posterior=nuevo_material.stock_actual,
                motivo="Registro de existencias iniciales"
            )

        self._guardar_cambios(
            nuevos_materiales,
            nuevos_movimientos
        )

        return self._copiar_material(nuevo_material)

    def listar_materiales(self) -> list[Material]:
        """Devuelve una copia independiente de los materiales registrados.

        Returns:
            list[Material]: Materiales existentes en el inventario.
        """

        return [
            self._copiar_material(material)
            for material in self.materiales
        ]

    def buscar_material(self, id_material: str) -> Material:
        """Busca un material mediante su identificador.

        Args:
            id_material (str): Identificador del material.

        Returns:
            Material: Copia del material encontrado.

        Raises:
            MaterialNoEncontradoError: Si el material no existe.
        """

        indice = self._buscar_indice(id_material)

        return self._copiar_material(self.materiales[indice])

    def actualizar_material(
        self,
        id_material: str,
        nombre: str | None = None,
        unidad_medida: str | None = None,
        stock_minimo: Decimal | None = None
    ) -> Material:
        """Actualiza los datos descriptivos de un material.

        Las existencias actuales no se modifican directamente.
        Para cambiarlas deben utilizarse las operaciones de entrada o salida.

        Args:
            id_material (str): Identificador del material.
            nombre (str | None): Nuevo nombre, si se desea modificar.
            unidad_medida (str | None): Nueva unidad de medida.
            stock_minimo (Decimal | None): Nuevo nivel de stock mínimo.

        Returns:
            Material: Material actualizado.

        Raises:
            MaterialNoEncontradoError: Si el material no existe.
            ValueError: Si los nuevos datos no son válidos.
            PersistenciaInventarioError: Si falla el almacenamiento.
        """

        if all(
            valor is None
            for valor in (nombre, unidad_medida, stock_minimo)
        ):
            raise ValueError(
                "Debe proporcionarse al menos un atributo para actualizar."
            )

        indice = self._buscar_indice(id_material)
        anterior = self.materiales[indice]

        if not anterior.activo:
            raise MaterialInactivoError(
                f"El material '{id_material}' se encuentra inactivo."
            )

        material_actualizado = Material(
            id_material=anterior.id_material,
            nombre=nombre if nombre is not None else anterior.nombre,
            unidad_medida=(
                unidad_medida
                if unidad_medida is not None
                else anterior.unidad_medida
            ),
            stock_actual=anterior.stock_actual,
            stock_minimo=(
                stock_minimo
                if stock_minimo is not None
                else anterior.stock_minimo
            ),
            activo=anterior.activo
        )

        nuevos_materiales = self.materiales.copy()
        nuevos_materiales[indice] = material_actualizado

        self._guardar_cambios(
            nuevos_materiales,
            self.movimientos.copy()
        )

        return self._copiar_material(material_actualizado)

    def dar_baja_material(self, id_material: str) -> None:
        """Desactiva un material sin eliminar su historial.

        Args:
            id_material (str): Identificador del material.

        Raises:
            MaterialNoEncontradoError: Si el material no existe.
            MaterialInactivoError: Si el material ya está inactivo.
            PersistenciaInventarioError: Si falla el almacenamiento.
        """

        indice = self._buscar_indice(id_material)
        anterior = self.materiales[indice]

        if not anterior.activo:
            raise MaterialInactivoError(
                f"El material '{id_material}' ya está inactivo."
            )

        material_inactivo = Material(
            id_material=anterior.id_material,
            nombre=anterior.nombre,
            unidad_medida=anterior.unidad_medida,
            stock_actual=anterior.stock_actual,
            stock_minimo=anterior.stock_minimo,
            activo=False
        )

        nuevos_materiales = self.materiales.copy()
        nuevos_materiales[indice] = material_inactivo

        self._guardar_cambios(
            nuevos_materiales,
            self.movimientos.copy()
        )

    def registrar_entrada(
        self,
        id_material: str,
        cantidad: Decimal,
        motivo: str
    ) -> MovimientoInventario:
        """Registra una entrada e incrementa las existencias.

        Args:
            id_material (str): Identificador del material.
            cantidad (Decimal): Cantidad que se recibirá.
            motivo (str): Causa de la entrada.

        Returns:
            MovimientoInventario: Movimiento de entrada registrado.

        Raises:
            MaterialNoEncontradoError: Si el material no existe.
            MaterialInactivoError: Si el material está inactivo.
            CantidadInvalidaError: Si la cantidad no es positiva.
            ValueError: Si el motivo no es válido.
            PersistenciaInventarioError: Si falla el almacenamiento.
        """

        indice = self._buscar_indice(id_material)
        anterior = self.materiales[indice]

        if not anterior.activo:
            raise MaterialInactivoError(
                f"El material '{id_material}' está inactivo."
            )

        cantidad = self._convertir_cantidad(cantidad)
        stock_nuevo = anterior.stock_actual + cantidad

        actualizado = Material(
            id_material=anterior.id_material,
            nombre=anterior.nombre,
            unidad_medida=anterior.unidad_medida,
            stock_actual=stock_nuevo,
            stock_minimo=anterior.stock_minimo,
            activo=anterior.activo
        )

        nuevos_materiales = self.materiales.copy()
        nuevos_materiales[indice] = actualizado

        nuevos_movimientos = self.movimientos.copy()

        movimiento = self._crear_movimiento(
            movimientos=nuevos_movimientos,
            material=actualizado,
            tipo_movimiento="ENTRADA",
            cantidad=cantidad,
            stock_previo=anterior.stock_actual,
            stock_posterior=stock_nuevo,
            motivo=motivo
        )

        self._guardar_cambios(
            nuevos_materiales,
            nuevos_movimientos
        )

        return self._copiar_movimiento(movimiento)

    def registrar_salida(
        self,
        id_material: str,
        cantidad: Decimal,
        motivo: str,
        id_orden: str | None = None
    ) -> MovimientoInventario:
        """Registra una salida y disminuye las existencias disponibles.

        Args:
            id_material (str): Identificador del material.
            cantidad (Decimal): Cantidad que se retirará.
            motivo (str): Causa de la salida.
            id_orden (str | None): Orden de producción relacionada.

        Returns:
            MovimientoInventario: Movimiento de salida registrado.

        Raises:
            MaterialNoEncontradoError: Si el material no existe.
            MaterialInactivoError: Si el material está inactivo.
            CantidadInvalidaError: Si la cantidad no es positiva.
            StockInsuficienteError: Si no existe suficiente material.
            PersistenciaInventarioError: Si falla el almacenamiento.
        """

        indice = self._buscar_indice(id_material)
        anterior = self.materiales[indice]

        if not anterior.activo:
            raise MaterialInactivoError(
                f"El material '{id_material}' está inactivo."
            )

        cantidad = self._convertir_cantidad(cantidad)

        if cantidad > anterior.stock_actual:
            raise StockInsuficienteError(
                f"Stock insuficiente de '{id_material}'. "
                f"Disponible: {anterior.stock_actual}. "
                f"Solicitado: {cantidad}."
            )

        stock_nuevo = anterior.stock_actual - cantidad

        actualizado = Material(
            id_material=anterior.id_material,
            nombre=anterior.nombre,
            unidad_medida=anterior.unidad_medida,
            stock_actual=stock_nuevo,
            stock_minimo=anterior.stock_minimo,
            activo=anterior.activo
        )

        nuevos_materiales = self.materiales.copy()
        nuevos_materiales[indice] = actualizado

        nuevos_movimientos = self.movimientos.copy()

        movimiento = self._crear_movimiento(
            movimientos=nuevos_movimientos,
            material=actualizado,
            tipo_movimiento="SALIDA",
            cantidad=cantidad,
            stock_previo=anterior.stock_actual,
            stock_posterior=stock_nuevo,
            motivo=motivo,
            id_orden=id_orden
        )

        self._guardar_cambios(
            nuevos_materiales,
            nuevos_movimientos
        )

        return self._copiar_movimiento(movimiento)

    def registrar_consumo_orden(
        self,
        id_orden: str,
        requerimientos: dict[str, Decimal]
    ) -> list[MovimientoInventario]:
        """Descuenta todos los materiales requeridos por una orden.

        Primero valida todos los materiales y cantidades. Si alguno no
        está disponible, no modifica ninguna existencia.

        Args:
            id_orden (str): Identificador de la orden de producción.
            requerimientos (dict[str, Decimal]): Materiales y cantidades
                necesarias, indexados por identificador.

        Returns:
            list[MovimientoInventario]: Movimientos de salida generados.

        Raises:
            MaterialNoEncontradoError: Si algún material no existe.
            MaterialInactivoError: Si algún material está inactivo.
            CantidadInvalidaError: Si una cantidad no es positiva.
            StockInsuficienteError: Si falta algún material.
            PersistenciaInventarioError: Si falla el almacenamiento.
        """

        if not isinstance(id_orden, str) or not id_orden.strip():
            raise ValueError(
                "El identificador de la orden es obligatorio."
            )

        if not isinstance(requerimientos, dict) or not requerimientos:
            raise ValueError(
                "La orden debe contener al menos un requerimiento."
            )

        # Primera etapa: validar todos los requerimientos sin modificar datos.
        materiales_solicitados = []

        for id_material, cantidad in requerimientos.items():
            indice = self._buscar_indice(id_material)
            anterior = self.materiales[indice]

            if not anterior.activo:
                raise MaterialInactivoError(
                    f"El material '{id_material}' está inactivo."
                )

            cantidad = self._convertir_cantidad(cantidad)

            if cantidad > anterior.stock_actual:
                raise StockInsuficienteError(
                    f"Stock insuficiente de '{id_material}'. "
                    f"Disponible: {anterior.stock_actual}. "
                    f"Solicitado: {cantidad}."
                )

            materiales_solicitados.append(
                (indice, anterior, cantidad)
            )

        # Segunda etapa: preparar todos los cambios y movimientos.
        nuevos_materiales = self.materiales.copy()
        nuevos_movimientos = self.movimientos.copy()
        movimientos_generados = []

        for indice, anterior, cantidad in materiales_solicitados:
            stock_nuevo = anterior.stock_actual - cantidad

            actualizado = Material(
                id_material=anterior.id_material,
                nombre=anterior.nombre,
                unidad_medida=anterior.unidad_medida,
                stock_actual=stock_nuevo,
                stock_minimo=anterior.stock_minimo,
                activo=anterior.activo
            )

            nuevos_materiales[indice] = actualizado

            movimiento = self._crear_movimiento(
                movimientos=nuevos_movimientos,
                material=actualizado,
                tipo_movimiento="SALIDA",
                cantidad=cantidad,
                stock_previo=anterior.stock_actual,
                stock_posterior=stock_nuevo,
                motivo=f"Consumo de la orden {id_orden}",
                id_orden=id_orden.strip()
            )

            movimientos_generados.append(movimiento)

        # Tercera etapa: guardar todo antes de actualizar el estado interno.
        self._guardar_cambios(
            nuevos_materiales,
            nuevos_movimientos
        )

        return [
            self._copiar_movimiento(movimiento)
            for movimiento in movimientos_generados
        ]

    def consultar_stock_critico(self) -> list[Material]:
        """Consulta los materiales cuyo stock alcanza el nivel mínimo.

        Returns:
            list[Material]: Materiales cuyo stock actual es menor o igual
                al stock mínimo.
        """

        return [
            self._copiar_material(material)
            for material in self.materiales
            if material.stock_actual <= material.stock_minimo
        ]

    def consultar_movimientos(
        self,
        id_material: str | None = None
    ) -> list[MovimientoInventario]:
        """Consulta el historial completo o el de un material específico.

        Args:
            id_material (str | None): Identificador del material. Si es None,
                devuelve todos los movimientos.

        Returns:
            list[MovimientoInventario]: Copias independientes de los movimientos.

        Raises:
            MaterialNoEncontradoError: Si se consulta un material inexistente.
        """

        if id_material is not None:
            self._buscar_indice(id_material)

        return [
            self._copiar_movimiento(movimiento)
            for movimiento in self.movimientos
            if (
                id_material is None
                or movimiento.id_material == id_material
            )
        ]