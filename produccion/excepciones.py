
"""
Excepciones personalizadas del módulo de producción.
"""


class PersistenciaProduccionError(OSError):
    """
    Se produce cuando ocurre un error al guardar o cargar
    información del módulo de producción.
    """


class DatosProduccionInvalidosError(ValueError):
    """
    Se produce cuando los datos almacenados no cumplen
    con la estructura esperada del módulo de producción.
    """
