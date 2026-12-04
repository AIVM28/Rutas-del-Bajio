
"""Define la entidad MovimientoInventario y su conversión entre objetos y registros CSV."""

from datetime import datetime
from decimal import Decimal, InvalidOperation


class MovimientoInventario:
    """Representa una entrada o salida registrada en el inventario.

    Attributes:
        id_movimiento (str): Identificador único del movimiento.
        id_material (str): Identificador del material afectado.
        tipo_movimiento (str): Tipo de operación: ENTRADA o SALIDA.
        cantidad (Decimal): Cantidad ingresada o retirada.
        stock_previo (Decimal): Existencia antes del movimiento.
        stock_posterior (Decimal): Existencia después del movimiento.
        fecha_hora (datetime): Fecha y hora en que se registra la operación.
        motivo (str): Causa de la entrada o salida.
        id_orden (str | None): Identificador de la orden de producción,
            cuando corresponda.
    """

    id_movimiento: str
    id_material: str
    tipo_movimiento: str
    cantidad: Decimal
    stock_previo: Decimal
    stock_posterior: Decimal
    fecha_hora: datetime
    motivo: str
    id_orden: str | None

    def __init__(
        self,
        id_movimiento: str,
        id_material: str,
        tipo_movimiento: str,
        cantidad: Decimal,
        stock_previo: Decimal,
        stock_posterior: Decimal,
        fecha_hora: datetime,
        motivo: str,
        id_orden: str | None = None
    ) -> None:
        """Inicializa una nueva instancia de MovimientoInventario.

        Args:
            id_movimiento (str): Identificador único del movimiento.
            id_material (str): Identificador del material afectado.
            tipo_movimiento (str): Tipo de operación: ENTRADA o SALIDA.
            cantidad (Decimal): Cantidad ingresada o retirada.
            stock_previo (Decimal): Existencia anterior al movimiento.
            stock_posterior (Decimal): Existencia posterior al movimiento.
            fecha_hora (datetime): Fecha y hora de la operación.
            motivo (str): Causa de la entrada o salida.
            id_orden (str | None): Orden de producción relacionada, si aplica.

        Raises:
            ValueError: Si los datos obligatorios están vacíos, las cantidades
                son inválidas o el movimiento no cumple las reglas de negocio.
            TypeError: Si la fecha no es datetime o los tipos de datos
                obligatorios no son correctos.
        """

        # Validar los identificadores y el motivo.
        if not all(
            isinstance(valor, str) and valor.strip()
            for valor in (
                id_movimiento,
                id_material,
                tipo_movimiento,
                motivo
            )
        ):
            raise ValueError(
                "El identificador, material, tipo y motivo son obligatorios."
            )

        tipo_movimiento = tipo_movimiento.strip().upper()

        if tipo_movimiento not in {"ENTRADA", "SALIDA"}:
            raise ValueError(
                "El tipo de movimiento debe ser ENTRADA o SALIDA."
            )

        if id_orden is not None:
            if not isinstance(id_orden, str) or not id_orden.strip():
                raise ValueError(
                    "El identificador de la orden debe ser válido."
                )
            id_orden = id_orden.strip()

        if not isinstance(fecha_hora, datetime):
            raise TypeError(
                "La fecha y hora deben ser de tipo datetime."
            )

        try:
            cantidad = Decimal(str(cantidad))
            stock_previo = Decimal(str(stock_previo))
            stock_posterior = Decimal(str(stock_posterior))
        except (InvalidOperation, ValueError):
            raise ValueError(
                "Las cantidades deben tener un formato numérico válido."
            ) from None

        # Validar que las cantidades sean finitas y positivas cuando corresponda.
        if not all(
            valor.is_finite()
            for valor in (cantidad, stock_previo, stock_posterior)
        ):
            raise ValueError(
                "Las cantidades deben ser valores numéricos finitos."
            )

        if cantidad <= 0:
            raise ValueError(
                "La cantidad del movimiento debe ser mayor que cero."
            )

        if stock_previo < 0 or stock_posterior < 0:
            raise ValueError(
                "Las existencias no pueden ser negativas."
            )

        # Comprobar que el movimiento corresponda con las existencias.
        if tipo_movimiento == "ENTRADA":
            stock_esperado = stock_previo + cantidad
        else:
            stock_esperado = stock_previo - cantidad

        if stock_esperado < 0:
            raise ValueError(
                "No se puede registrar una salida superior al stock disponible."
            )

        if stock_posterior != stock_esperado:
            raise ValueError(
                "El stock posterior no coincide con el resultado del movimiento."
            )

        self.id_movimiento = id_movimiento.strip()
        self.id_material = id_material.strip()
        self.tipo_movimiento = tipo_movimiento
        self.cantidad = cantidad
        self.stock_previo = stock_previo
        self.stock_posterior = stock_posterior
        self.fecha_hora = fecha_hora
        self.motivo = motivo.strip()
        self.id_orden = id_orden

    def to_dict(self) -> dict[str, str]:
        """Convierte los atributos del movimiento en un diccionario.

        Returns:
            dict[str, str]: Datos del movimiento preparados para almacenarse
                en un archivo CSV.
        """

        return {
            "id_movimiento": self.id_movimiento,
            "id_material": self.id_material,
            "tipo_movimiento": self.tipo_movimiento,
            "cantidad": str(self.cantidad),
            "stock_previo": str(self.stock_previo),
            "stock_posterior": str(self.stock_posterior),
            "fecha_hora": self.fecha_hora.isoformat(),
            "motivo": self.motivo,
            "id_orden": self.id_orden or ""
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, str]
    ) -> "MovimientoInventario":
        """Construye un movimiento a partir de un registro de diccionario.

        Args:
            data (dict[str, str]): Registro con los campos del movimiento.

        Returns:
            MovimientoInventario: Nueva instancia construida con los datos
                recibidos.

        Raises:
            KeyError: Si falta alguna columna obligatoria.
            ValueError: Si los datos numéricos o la fecha son inválidos.
        """

        return cls(
            id_movimiento=data["id_movimiento"],
            id_material=data["id_material"],
            tipo_movimiento=data["tipo_movimiento"],
            cantidad=Decimal(data["cantidad"]),
            stock_previo=Decimal(data["stock_previo"]),
            stock_posterior=Decimal(data["stock_posterior"]),
            fecha_hora=datetime.fromisoformat(data["fecha_hora"]),
            motivo=data["motivo"],
            id_orden=data.get("id_orden") or None
        )

    def __str__(self) -> str:
        """Devuelve una representación legible del movimiento.

        Returns:
            str: Resumen del tipo de movimiento, material y cantidad.
        """

        return (
            f"{self.tipo_movimiento} - {self.id_material} | "
            f"Cantidad: {self.cantidad} | "
            f"Stock: {self.stock_previo} → {self.stock_posterior}"
        )
