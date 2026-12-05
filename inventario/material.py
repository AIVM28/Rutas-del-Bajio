
"""Define la entidad Material y su conversión entre objetos y registros CSV."""

from decimal import Decimal, InvalidOperation


class Material:
    """Representa una materia prima registrada en el inventario.

    Attributes:
        id_material (str): Identificador único del material.
        nombre (str): Nombre de la materia prima.
        unidad_medida (str): Unidad utilizada para expresar las existencias.
        stock_actual (Decimal): Cantidad disponible actualmente.
        stock_minimo (Decimal): Nivel mínimo establecido para el material.
        activo (bool): Indica si el material puede utilizarse en operaciones.
    """

    id_material: str
    nombre: str
    unidad_medida: str
    stock_actual: Decimal
    stock_minimo: Decimal
    activo: bool

    def __init__(
        self,
        id_material: str,
        nombre: str,
        unidad_medida: str,
        stock_actual: Decimal,
        stock_minimo: Decimal,
        activo: bool = True
    ) -> None:
        """Inicializa una nueva instancia de Material.

        Args:
            id_material (str): Identificador único del material.
            nombre (str): Nombre de la materia prima.
            unidad_medida (str): Unidad de medida del material.
            stock_actual (Decimal): Existencia inicial disponible.
            stock_minimo (Decimal): Nivel mínimo de existencias.
            activo (bool): Estado del material. Por defecto es True.

        Raises:
            ValueError: Si los datos obligatorios están vacíos o las
                cantidades son negativas o no tienen formato válido.
            TypeError: Si el estado activo no es booleano.
        """

        # Validar los atributos de texto.
        if not all(
            isinstance(valor, str) and valor.strip()
            for valor in (id_material, nombre, unidad_medida)
        ):
            raise ValueError(
                "El identificador, nombre y unidad de medida "
                "son obligatorios."
            )

        if not isinstance(activo, bool):
            raise TypeError(
                "El atributo activo debe ser de tipo booleano."
            )

        try:
            stock_actual = Decimal(str(stock_actual))
            stock_minimo = Decimal(str(stock_minimo))
        except (InvalidOperation, ValueError):
            raise ValueError(
                "Las existencias deben tener un formato numérico válido."
            ) from None

        if not stock_actual.is_finite() or not stock_minimo.is_finite():
            raise ValueError(
                "Las existencias deben ser cantidades numéricas finitas."
            )

        if stock_actual < 0 or stock_minimo < 0:
            raise ValueError(
                "Las existencias y el stock mínimo no pueden ser negativos."
            )

        self.id_material = id_material.strip()
        self.nombre = nombre.strip()
        self.unidad_medida = unidad_medida.strip()
        self.stock_actual = stock_actual
        self.stock_minimo = stock_minimo
        self.activo = activo

    def to_dict(self) -> dict[str, str]:
        """Convierte los atributos del material en un diccionario.

        Returns:
            dict[str, str]: Datos del material preparados para almacenarse
                en un archivo CSV.
        """

        return {
            "id_material": self.id_material,
            "nombre": self.nombre,
            "unidad_medida": self.unidad_medida,
            "stock_actual": str(self.stock_actual),
            "stock_minimo": str(self.stock_minimo),
            "activo": str(self.activo)
        }

    @classmethod
    def from_dict(cls, data: dict[str, str]) -> "Material":
        """Construye un material a partir de un registro de diccionario.

        Args:
            data (dict[str, str]): Registro con los campos del material.

        Returns:
            Material: Nueva instancia construida con los datos recibidos.

        Raises:
            KeyError: Si falta alguna columna obligatoria.
            ValueError: Si algún dato no cumple las validaciones.
        """

        activo = data["activo"].strip().lower()

        if activo not in {"true", "false"}:
            raise ValueError(
                "El campo activo debe contener 'True' o 'False'."
            )

        return cls(
            id_material=data["id_material"],
            nombre=data["nombre"],
            unidad_medida=data["unidad_medida"],
            stock_actual=Decimal(data["stock_actual"]),
            stock_minimo=Decimal(data["stock_minimo"]),
            activo=activo == "true"
        )

    def __str__(self) -> str:
        """Devuelve una representación legible del material.

        Returns:
            str: Identificador, nombre y existencias del material.
        """

        return (
            f"{self.id_material} - {self.nombre} "
            f"({self.stock_actual} {self.unidad_medida})"
        )
