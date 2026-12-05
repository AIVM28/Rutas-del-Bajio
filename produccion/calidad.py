
"""
Entidad que representa una inspección de calidad.

Registra los resultados de las inspecciones realizadas durante
la fabricación de los gabinetes eléctricos.
"""

from datetime import datetime


class InspeccionCalidad:
    """
    Representa una inspección de calidad de una unidad fabricada.

    Attributes:
        id_inspeccion (str): Identificador único de la inspección.
        id_orden (str): Orden de producción relacionada.
        numero_unidad (int): Número de unidad inspeccionada.
        id_estacion (str): Estación donde se realiza la inspección.
        resultado (str): Resultado de la inspección.
        observaciones (str): Descripción de anomalías.
        fecha_inspeccion (datetime): Fecha de la inspección.
    """

    ESTACIONES_CONTROL = {
        "EST-03",
        "EST-04",
        "EST-06"
    }

    RESULTADOS_VALIDOS = {
        "APROBADO",
        "REQUIERE_RETRABAJO",
        "RECHAZADO"
    }

    def __init__(
        self,
        id_inspeccion: str,
        id_orden: str,
        numero_unidad: int,
        id_estacion: str,
        resultado: str,
        observaciones: str = "",
        fecha_inspeccion: datetime | None = None
    ) -> None:
        """
        Inicializa una inspección de calidad.

        Args:
            id_inspeccion: Identificador de la inspección.
            id_orden: Identificador de la orden relacionada.
            numero_unidad: Número de gabinete inspeccionado.
            id_estacion: Estación donde se realiza la inspección.
            resultado: Resultado obtenido.
            observaciones: Descripción de anomalías.
            fecha_inspeccion: Fecha de la inspección.

        Raises:
            ValueError: Si los datos no cumplen las reglas.
            TypeError: Si algún dato tiene un tipo incorrecto.
        """

        identificadores = {
            "id_inspeccion": id_inspeccion,
            "id_orden": id_orden,
            "id_estacion": id_estacion
        }

        for campo, valor in identificadores.items():
            if not isinstance(valor, str) or not valor.strip():
                raise ValueError(
                    f"El campo {campo} es obligatorio."
                )

        if (
            isinstance(numero_unidad, bool)
            or not isinstance(numero_unidad, int)
        ):
            raise TypeError(
                "El número de unidad debe ser un entero."
            )

        if numero_unidad <= 0:
            raise ValueError(
                "El número de unidad debe ser mayor que cero."
            )

        if not isinstance(resultado, str):
            raise TypeError("El resultado debe ser texto.")

        resultado = resultado.strip().upper()
        id_estacion = id_estacion.strip().upper()

        if id_estacion not in self.ESTACIONES_CONTROL:
            raise ValueError(
                f"La estación {id_estacion} no tiene inspección definida."
            )

        if resultado not in self.RESULTADOS_VALIDOS:
            raise ValueError(
                f"Resultado de inspección no válido: {resultado}."
            )

        if id_estacion == "EST-06" and resultado == "REQUIERE_RETRABAJO":
            raise ValueError(
                "La inspección final solamente permite "
                "APROBADO o RECHAZADO."
            )

        if not isinstance(observaciones, str):
            raise TypeError(
                "Las observaciones deben ser texto."
            )

        if resultado != "APROBADO" and not observaciones.strip():
            raise ValueError(
                "Debe registrar observaciones cuando la unidad "
                "requiere retrabajo o es rechazada."
            )

        if (
            fecha_inspeccion is not None
            and not isinstance(fecha_inspeccion, datetime)
        ):
            raise TypeError(
                "La fecha de inspección debe ser un objeto datetime."
            )

        self.id_inspeccion = id_inspeccion.strip().upper()
        self.id_orden = id_orden.strip().upper()
        self.numero_unidad = numero_unidad
        self.id_estacion = id_estacion
        self.resultado = resultado
        self.observaciones = observaciones.strip()
        self.fecha_inspeccion = (
            fecha_inspeccion or datetime.now()
        )

    def to_dict(self) -> dict[str, str]:
        """
        Convierte la inspección en un diccionario para CSV.

        Returns:
            dict[str, str]: Datos de la inspección en formato texto.
        """

        return {
            "id_inspeccion": self.id_inspeccion,
            "id_orden": self.id_orden,
            "numero_unidad": str(self.numero_unidad),
            "id_estacion": self.id_estacion,
            "resultado": self.resultado,
            "observaciones": self.observaciones,
            "fecha_inspeccion": self.fecha_inspeccion.isoformat()
        }

    @classmethod
    def from_dict(
        cls,
        datos: dict[str, str]
    ) -> "InspeccionCalidad":
        """
        Reconstruye una inspección desde un diccionario.

        Args:
            datos: Diccionario con los datos de la inspección.

        Returns:
            InspeccionCalidad: Objeto reconstruido.
        """

        return cls(
            id_inspeccion=datos["id_inspeccion"],
            id_orden=datos["id_orden"],
            numero_unidad=int(datos["numero_unidad"]),
            id_estacion=datos["id_estacion"],
            resultado=datos["resultado"],
            observaciones=datos["observaciones"],
            fecha_inspeccion=datetime.fromisoformat(
                datos["fecha_inspeccion"]
            )
        )

    def __str__(self) -> str:
        """
        Devuelve una representación legible de la inspección.

        Returns:
            str: Información principal de la inspección.
        """

        return (
            f"Inspección {self.id_inspeccion} | "
            f"Orden: {self.id_orden} | "
            f"Unidad: {self.numero_unidad} | "
            f"Estación: {self.id_estacion} | "
            f"Resultado: {self.resultado}"
        )
