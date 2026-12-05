
"""
Entidad que representa una orden de producción.

Gestiona los datos principales de una orden, sus validaciones
y las transiciones permitidas entre sus estados.
"""

from datetime import datetime


class OrdenProduccion:
    """
    Representa una orden de fabricación de productos.

    Attributes:
        id_orden (str): Identificador único de la orden.
        id_pedido (str | None): Identificador del pedido relacionado.
        producto (str): Producto que se desea fabricar.
        cantidad (int): Cantidad de unidades solicitadas.
        estado (str): Estado actual de la orden.
        fecha_creacion (datetime): Fecha de creación.
        fecha_liberacion (datetime | None): Fecha de liberación.
        fecha_inicio (datetime | None): Fecha de inicio.
        fecha_finalizacion (datetime | None): Fecha de finalización.
        fecha_cancelacion (datetime | None): Fecha de cancelación.
    """

    ESTADOS_VALIDOS = {
        "pendiente",
        "liberada",
        "en_proceso",
        "terminada",
        "cancelada"
    }

    TRANSICIONES_PERMITIDAS = {
        "pendiente": {"liberada", "cancelada"},
        "liberada": {"en_proceso"},
        "en_proceso": {"terminada"},
        "terminada": set(),
        "cancelada": set()
    }

    def __init__(
        self,
        id_orden: str,
        id_pedido: str | None,
        producto: str,
        cantidad: int,
        estado: str = "pendiente",
        fecha_creacion: datetime | None = None,
        fecha_liberacion: datetime | None = None,
        fecha_inicio: datetime | None = None,
        fecha_finalizacion: datetime | None = None,
        fecha_cancelacion: datetime | None = None
    ) -> None:
        """
        Inicializa una orden de producción.

        Args:
            id_orden: Identificador único de la orden.
            id_pedido: Identificador del pedido relacionado.
            producto: Nombre del producto.
            cantidad: Unidades que se fabricarán.
            estado: Estado inicial de la orden.
            fecha_creacion: Fecha de creación.
            fecha_liberacion: Fecha de liberación.
            fecha_inicio: Fecha de inicio.
            fecha_finalizacion: Fecha de finalización.
            fecha_cancelacion: Fecha de cancelación.

        Raises:
            ValueError: Si alguno de los datos no es válido.
            TypeError: Si un dato tiene un tipo incorrecto.
        """

        if not isinstance(id_orden, str) or not id_orden.strip():
            raise ValueError(
                "El identificador de la orden es obligatorio."
            )

        if id_pedido is not None and not isinstance(id_pedido, str):
            raise TypeError(
                "El identificador del pedido debe ser texto o None."
            )

        if isinstance(id_pedido, str):
            id_pedido = id_pedido.strip() or None

        if not isinstance(producto, str) or not producto.strip():
            raise ValueError(
                "El nombre del producto es obligatorio."
            )

        if isinstance(cantidad, bool) or not isinstance(cantidad, int):
            raise TypeError(
                "La cantidad debe ser un número entero."
            )

        if cantidad <= 0:
            raise ValueError(
                "La cantidad debe ser mayor que cero."
            )

        if not isinstance(estado, str):
            raise TypeError("El estado debe ser texto.")

        estado = estado.strip().lower()

        if estado not in self.ESTADOS_VALIDOS:
            raise ValueError(f"Estado no válido: {estado}.")

        fechas = {
            "fecha_creacion": fecha_creacion,
            "fecha_liberacion": fecha_liberacion,
            "fecha_inicio": fecha_inicio,
            "fecha_finalizacion": fecha_finalizacion,
            "fecha_cancelacion": fecha_cancelacion
        }

        for nombre, fecha in fechas.items():
            if fecha is not None and not isinstance(fecha, datetime):
                raise TypeError(
                    f"{nombre} debe ser un objeto datetime o None."
                )

        self.id_orden = id_orden.strip().upper()
        self.id_pedido = id_pedido
        self.producto = producto.strip()
        self.cantidad = cantidad
        self.estado = estado

        self.fecha_creacion = fecha_creacion or datetime.now()
        self.fecha_liberacion = fecha_liberacion
        self.fecha_inicio = fecha_inicio
        self.fecha_finalizacion = fecha_finalizacion
        self.fecha_cancelacion = fecha_cancelacion

    def cambiar_estado(
        self,
        nuevo_estado: str,
        fecha: datetime | None = None
    ) -> None:
        """
        Cambia el estado de la orden si la transición está permitida.

        Args:
            nuevo_estado: Estado al que se desea cambiar.
            fecha: Fecha del cambio. Si no se proporciona,
                se utiliza la fecha y hora actuales.

        Raises:
            ValueError: Si la transición no está permitida.
            TypeError: Si la fecha tiene un tipo incorrecto.
        """

        if not isinstance(nuevo_estado, str):
            raise TypeError("El nuevo estado debe ser texto.")

        nuevo_estado = nuevo_estado.strip().lower()

        if nuevo_estado not in self.ESTADOS_VALIDOS:
            raise ValueError(
                f"Estado no válido: {nuevo_estado}."
            )

        estados_permitidos = self.TRANSICIONES_PERMITIDAS[
            self.estado
        ]

        if nuevo_estado not in estados_permitidos:
            raise ValueError(
                f"No se permite cambiar de {self.estado} "
                f"a {nuevo_estado}."
            )

        fecha_cambio = fecha or datetime.now()

        if not isinstance(fecha_cambio, datetime):
            raise TypeError(
                "La fecha del cambio debe ser un objeto datetime."
            )

        self.estado = nuevo_estado

        if nuevo_estado == "liberada":
            self.fecha_liberacion = fecha_cambio

        elif nuevo_estado == "en_proceso":
            self.fecha_inicio = fecha_cambio

        elif nuevo_estado == "terminada":
            self.fecha_finalizacion = fecha_cambio

        elif nuevo_estado == "cancelada":
            self.fecha_cancelacion = fecha_cambio

    def to_dict(self) -> dict[str, str]:
        """
        Convierte la orden en un diccionario para persistencia CSV.

        Returns:
            dict[str, str]: Datos de la orden en formato texto.
        """

        return {
            "id_orden": self.id_orden,
            "id_pedido": self.id_pedido or "",
            "producto": self.producto,
            "cantidad": str(self.cantidad),
            "estado": self.estado,
            "fecha_creacion": self.fecha_creacion.isoformat(),
            "fecha_liberacion": (
                self.fecha_liberacion.isoformat()
                if self.fecha_liberacion else ""
            ),
            "fecha_inicio": (
                self.fecha_inicio.isoformat()
                if self.fecha_inicio else ""
            ),
            "fecha_finalizacion": (
                self.fecha_finalizacion.isoformat()
                if self.fecha_finalizacion else ""
            ),
            "fecha_cancelacion": (
                self.fecha_cancelacion.isoformat()
                if self.fecha_cancelacion else ""
            )
        }

    @classmethod
    def from_dict(cls, datos: dict[str, str]) -> "OrdenProduccion":
        """
        Reconstruye una orden a partir de un diccionario.

        Args:
            datos: Diccionario con los datos de la orden.

        Returns:
            OrdenProduccion: Objeto reconstruido.

        Raises:
            ValueError: Si los datos no permiten reconstruir la orden.
        """

        def convertir_fecha(campo: str) -> datetime | None:
            valor = datos.get(campo, "").strip()
            return datetime.fromisoformat(valor) if valor else None

        return cls(
            id_orden=datos["id_orden"],
            id_pedido=datos.get("id_pedido") or None,
            producto=datos["producto"],
            cantidad=int(datos["cantidad"]),
            estado=datos["estado"],
            fecha_creacion=convertir_fecha("fecha_creacion"),
            fecha_liberacion=convertir_fecha("fecha_liberacion"),
            fecha_inicio=convertir_fecha("fecha_inicio"),
            fecha_finalizacion=convertir_fecha("fecha_finalizacion"),
            fecha_cancelacion=convertir_fecha("fecha_cancelacion")
        )

    def __str__(self) -> str:
        """
        Devuelve una representación legible de la orden.

        Returns:
            str: Información principal de la orden.
        """

        pedido = self.id_pedido or "Sin pedido asociado"

        return (
            f"Orden {self.id_orden} | "
            f"Pedido: {pedido} | "
            f"Producto: {self.producto} | "
            f"Cantidad: {self.cantidad} | "
            f"Estado: {self.estado}"
        )
