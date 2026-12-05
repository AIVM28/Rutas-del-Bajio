
"""
Entidad que representa una lista de materiales (BOM).

Define los materiales y las cantidades necesarias para fabricar
una unidad de un producto.
"""

import json

from decimal import Decimal, InvalidOperation


class BOM:
    """
    Representa la lista de materiales de un producto.

    Attributes:
        id_bom (str): Identificador único de la lista.
        producto (str): Producto que se desea fabricar.
        materiales (dict[str, Decimal]): Cantidad de cada material
            necesaria para fabricar una unidad.
    """

    def __init__(
        self,
        id_bom: str,
        producto: str,
        materiales: dict[str, Decimal]
    ) -> None:
        """
        Inicializa una lista de materiales.

        Args:
            id_bom: Identificador de la BOM.
            producto: Nombre del producto.
            materiales: Diccionario con los identificadores de
                materiales y sus cantidades por unidad.

        Raises:
            ValueError: Si los datos están vacíos o las cantidades
                no son positivas.
            TypeError: Si los datos tienen tipos incorrectos.
        """

        if not isinstance(id_bom, str) or not id_bom.strip():
            raise ValueError(
                "El identificador de la BOM es obligatorio."
            )

        if not isinstance(producto, str) or not producto.strip():
            raise ValueError(
                "El nombre del producto es obligatorio."
            )

        if not isinstance(materiales, dict):
            raise TypeError(
                "Los materiales deben proporcionarse mediante un diccionario."
            )

        if not materiales:
            raise ValueError(
                "La BOM debe contener al menos un material."
            )

        materiales_validos: dict[str, Decimal] = {}

        for id_material, cantidad in materiales.items():

            if not isinstance(id_material, str) or not id_material.strip():
                raise ValueError(
                    "El identificador del material es obligatorio."
                )

            if isinstance(cantidad, bool):
                raise TypeError(
                    "La cantidad del material debe ser numérica."
                )

            try:
                cantidad_decimal = Decimal(str(cantidad))

            except (InvalidOperation, ValueError, TypeError) as error:
                raise ValueError(
                    f"Cantidad inválida para el material {id_material}."
                ) from error

            if not cantidad_decimal.is_finite():
                raise ValueError(
                    "Las cantidades deben ser números finitos."
                )

            if cantidad_decimal <= Decimal("0"):
                raise ValueError(
                    f"La cantidad de {id_material} debe ser mayor que cero."
                )

            materiales_validos[id_material.strip().upper()] = (
                cantidad_decimal
            )

        self.id_bom = id_bom.strip().upper()
        self.producto = producto.strip()
        self.materiales = materiales_validos

    def calcular_requerimientos(
        self,
        cantidad_productos: int
    ) -> dict[str, Decimal]:
        """
        Calcula los materiales necesarios para una producción.

        Args:
            cantidad_productos: Número de unidades que se fabricarán.

        Returns:
            dict[str, Decimal]: Cantidad total requerida por material.

        Raises:
            ValueError: Si la cantidad no es positiva.
            TypeError: Si no es un número entero.
        """

        if (
            isinstance(cantidad_productos, bool)
            or not isinstance(cantidad_productos, int)
        ):
            raise TypeError(
                "La cantidad de productos debe ser un número entero."
            )

        if cantidad_productos <= 0:
            raise ValueError(
                "La cantidad de productos debe ser mayor que cero."
            )

        return {
            id_material: cantidad * Decimal(cantidad_productos)
            for id_material, cantidad in self.materiales.items()
        }

    def to_dict(self) -> dict[str, str]:
        """
        Convierte la BOM en un diccionario para persistencia CSV.

        Returns:
            dict[str, str]: Datos de la BOM en formato texto.
        """

        materiales_json = json.dumps(
            {
                id_material: str(cantidad)
                for id_material, cantidad in self.materiales.items()
            },
            ensure_ascii=False,
            sort_keys=True
        )

        return {
            "id_bom": self.id_bom,
            "producto": self.producto,
            "materiales": materiales_json
        }

    @classmethod
    def from_dict(cls, datos: dict[str, str]) -> "BOM":
        """
        Reconstruye una BOM desde un diccionario.

        Args:
            datos: Diccionario con los datos de la BOM.

        Returns:
            BOM: Objeto reconstruido.

        Raises:
            ValueError: Si los datos no permiten reconstruir la BOM.
        """

        try:
            materiales_json = json.loads(datos["materiales"])

            if not isinstance(materiales_json, dict):
                raise ValueError(
                    "El campo materiales debe contener un objeto JSON."
                )

            materiales = {
                id_material: Decimal(str(cantidad))
                for id_material, cantidad in materiales_json.items()
            }

            return cls(
                id_bom=datos["id_bom"],
                producto=datos["producto"],
                materiales=materiales
            )

        except (KeyError, TypeError, InvalidOperation, json.JSONDecodeError) as error:
            raise ValueError(
                "No fue posible reconstruir la lista de materiales."
            ) from error

    def __str__(self) -> str:
        """
        Devuelve una representación legible de la BOM.

        Returns:
            str: Identificador y producto asociado.
        """

        return (
            f"BOM {self.id_bom} | "
            f"Producto: {self.producto} | "
            f"Materiales: {len(self.materiales)}"
        )
