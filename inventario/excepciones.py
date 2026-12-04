
"""Define las excepciones personalizadas del módulo de inventario."""


class MaterialNoEncontradoError(LookupError):
    """Indica que el material solicitado no existe en el inventario."""


class MaterialDuplicadoError(ValueError):
    """Indica que se intenta registrar un identificador de material existente."""


class CantidadInvalidaError(ValueError):
    """Indica que la cantidad de una entrada o salida no es válida."""


class StockInsuficienteError(ValueError):
    """Indica que las existencias disponibles no permiten realizar una salida."""


class MaterialInactivoError(ValueError):
    """Indica que se intenta realizar una operación sobre un material inactivo."""


class PersistenciaInventarioError(OSError):
    """Indica que ocurrió un problema al leer o guardar los archivos CSV."""
