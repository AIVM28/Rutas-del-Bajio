
"""
Entidad que representa una estación de trabajo de producción.

Almacena la identificación, actividad, tiempo estándar
y secuencia de cada estación de la línea de fabricación.
"""


class Estacion:
    """
    Representa una estación dentro de la línea de producción.

    Attributes:
        id_estacion (str): Identificador único de la estación.
        nombre (str): Nombre de la actividad realizada.
        tiempo_estandar_minutos (int): Tiempo estándar por unidad.
        secuencia (int): Posición de la estación en la línea.
    """

    def __init__(
        self,
        id_estacion: str,
        nombre: str,
        tiempo_estandar_minutos: int,
        secuencia: int
    ) -> None:
        """
        Inicializa una estación de producción.

        Args:
            id_estacion: Identificador de la estación.
            nombre: Nombre de la actividad.
            tiempo_estandar_minutos: Tiempo por unidad en minutos.
            secuencia: Orden de la estación en la línea.

        Raises:
            ValueError: Si un dato obligatorio está vacío
                o si un valor numérico no es positivo.
            TypeError: Si un dato tiene un tipo incorrecto.
        """

        if not isinstance(id_estacion, str) or not id_estacion.strip():
            raise ValueError(
                "El identificador de la estación es obligatorio."
            )

        if not isinstance(nombre, str) or not nombre.strip():
            raise ValueError(
                "El nombre de la estación es obligatorio."
            )

        if (
            isinstance(tiempo_estandar_minutos, bool)
            or not isinstance(tiempo_estandar_minutos, int)
        ):
            raise TypeError(
                "El tiempo estándar debe ser un número entero."
            )

        if tiempo_estandar_minutos <= 0:
            raise ValueError(
                "El tiempo estándar debe ser mayor que cero."
            )

        if isinstance(secuencia, bool) or not isinstance(secuencia, int):
            raise TypeError(
                "La secuencia debe ser un número entero."
            )

        if secuencia <= 0:
            raise ValueError(
                "La secuencia debe ser mayor que cero."
            )

        self.id_estacion = id_estacion.strip().upper()
        self.nombre = nombre.strip()
        self.tiempo_estandar_minutos = tiempo_estandar_minutos
        self.secuencia = secuencia

    def to_dict(self) -> dict[str, str]:
        """
        Convierte la estación en un diccionario para persistencia CSV.

        Returns:
            dict[str, str]: Datos de la estación en formato texto.
        """

        return {
            "id_estacion": self.id_estacion,
            "nombre": self.nombre,
            "tiempo_estandar_minutos": str(
                self.tiempo_estandar_minutos
            ),
            "secuencia": str(self.secuencia)
        }

    @classmethod
    def from_dict(cls, datos: dict[str, str]) -> "Estacion":
        """
        Reconstruye una estación desde un diccionario.

        Args:
            datos: Diccionario con los datos de la estación.

        Returns:
            Estacion: Objeto reconstruido.
        """

        return cls(
            id_estacion=datos["id_estacion"],
            nombre=datos["nombre"],
            tiempo_estandar_minutos=int(
                datos["tiempo_estandar_minutos"]
            ),
            secuencia=int(datos["secuencia"])
        )

    def __str__(self) -> str:
        """
        Devuelve una representación legible de la estación.

        Returns:
            str: Información principal de la estación.
        """

        return (
            f"{self.id_estacion} | "
            f"{self.nombre} | "
            f"{self.tiempo_estandar_minutos} min | "
            f"Secuencia: {self.secuencia}"
        )
