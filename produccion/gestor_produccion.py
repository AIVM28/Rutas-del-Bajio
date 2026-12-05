"""Coordina las operaciones del módulo de producción."""

from decimal import Decimal

from inventario.gestor_inventario import GestorInventario
from rutas_app.gestor_pedidos import GestorPedidos

from produccion.bom import BOM
from produccion.calidad import InspeccionCalidad
from produccion.estacion import Estacion
from produccion.excepciones import DatosProduccionInvalidosError
from produccion.orden_produccion import OrdenProduccion
from produccion.persistencia_produccion import PersistenciaProduccion


class GestorProduccion:
    """Administra las órdenes, BOM, estaciones y controles de calidad.

    Coordina la producción con los módulos de inventario y logística.
    """

    ESTACIONES_CONTROL = {"EST-03", "EST-04", "EST-06"}

    def __init__(
        self,
        gestor_inventario: GestorInventario,
        gestor_pedidos: GestorPedidos,
        persistencia: PersistenciaProduccion | None = None
    ) -> None:
        """Inicializa el gestor y recupera los datos almacenados.

        Args:
            gestor_inventario: Gestor del módulo P1.
            gestor_pedidos: Gestor del módulo P2.
            persistencia: Servicio de almacenamiento de P3.

        """
        self.gestor_inventario = gestor_inventario
        self.gestor_pedidos = gestor_pedidos
        self.persistencia = (
            persistencia
            if persistencia is not None
            else PersistenciaProduccion()
        )

        self.ordenes = self.persistencia.cargar_ordenes()
        self.boms = self.persistencia.cargar_boms()
        self.estaciones = self.persistencia.cargar_estaciones()
        self.inspecciones = self.persistencia.cargar_inspecciones()

        # Si todavía no existe el catálogo de estaciones, se inicializa.
        if not self.estaciones:
            self.estaciones = self._crear_estaciones_estandar()
            self.persistencia.guardar_estaciones(self.estaciones)

    # ---------------------------------------------------------
    # MÉTODOS AUXILIARES
    # ---------------------------------------------------------

    @staticmethod
    def _normalizar_texto(valor: str) -> str:
        """Normaliza texto para realizar comparaciones."""
        return valor.strip().casefold()

    def _buscar_indice_orden(self, id_orden: str) -> int:
        """Localiza una orden mediante su identificador.

        Raises:
            KeyError: Si la orden no existe.
        """
        for indice, orden in enumerate(self.ordenes):
            if orden.id_orden == id_orden:
                return indice

        raise KeyError(
            f"No existe la orden de producción '{id_orden}'."
        )

    def _validar_pedido(self, orden: OrdenProduccion):
        """Comprueba que el pedido relacionado coincida con la orden.

        Returns:
            Pedido asociado, o None si es una orden de reposición.

        Raises:
            DatosProduccionInvalidosError: Si existe alguna inconsistencia.
        """
        if orden.id_pedido is None:
            return None

        pedido = self.gestor_pedidos.buscar_pedido(orden.id_pedido)

        if pedido is None:
            raise DatosProduccionInvalidosError(
                f"No existe el pedido '{orden.id_pedido}'."
            )

        if (
            self._normalizar_texto(pedido.producto)
            != self._normalizar_texto(orden.producto)
        ):
            raise DatosProduccionInvalidosError(
                "El producto de la orden no coincide con el pedido."
            )

        if pedido.cantidad != orden.cantidad:
            raise DatosProduccionInvalidosError(
                "La cantidad de la orden no coincide con el pedido."
            )

        return pedido

    def _guardar_ordenes(self) -> None:
        """Guarda las órdenes de producción."""
        self.persistencia.guardar_ordenes(self.ordenes)

    def _restaurar_orden(
        self,
        indice: int,
        datos_originales: dict[str, str]
    ) -> None:
        """Restaura una orden a partir de su información original."""
        self.ordenes[indice] = OrdenProduccion.from_dict(
            datos_originales
        )

    def _crear_estaciones_estandar(self) -> list[Estacion]:
        """Crea las seis estaciones definidas para el proceso."""
        return [
            Estacion(
                "EST-01",
                "Corte de lámina",
                6,
                1
            ),
            Estacion(
                "EST-02",
                "Doblez",
                8,
                2
            ),
            Estacion(
                "EST-03",
                "Soldadura y armado",
                12,
                3
            ),
            Estacion(
                "EST-04",
                "Pintura electrostática",
                10,
                4
            ),
            Estacion(
                "EST-05",
                "Ensamble eléctrico",
                9,
                5
            ),
            Estacion(
                "EST-06",
                "Inspección final y empaque",
                5,
                6
            )
        ]

    # ---------------------------------------------------------
    # ÓRDENES DE PRODUCCIÓN
    # ---------------------------------------------------------

    def registrar_orden(
        self,
        orden: OrdenProduccion
    ) -> OrdenProduccion:
        """Registra una nueva orden de producción.

        Raises:
            ValueError: Si la orden ya existe.
            DatosProduccionInvalidosError: Si el pedido relacionado
                no coincide con la orden.
        """
        if not isinstance(orden, OrdenProduccion):
            raise TypeError(
                "Se debe proporcionar una OrdenProduccion."
            )
        if orden.estado != "pendiente":
            raise DatosProduccionInvalidosError(
                "Toda nueva orden debe registrarse en estado pendiente."
            )

        if any(
            existente.id_orden == orden.id_orden
            for existente in self.ordenes
        ):
            raise ValueError(
                f"La orden '{orden.id_orden}' ya existe."
            )

        if orden.id_pedido is not None:
            if any(
                existente.id_pedido == orden.id_pedido
                for existente in self.ordenes
            ):
                raise DatosProduccionInvalidosError(
                    f"Ya existe una orden para el pedido '{orden.id_pedido}'."
                )
            pedido = self._validar_pedido(orden)

            if pedido is None:
                raise DatosProduccionInvalidosError(
                    "No fue posible recuperar el pedido relacionado."
                )

            if pedido.situacion != "pendiente":
                raise DatosProduccionInvalidosError(
                    "Solo se pueden generar órdenes para pedidos pendientes."
                )

        self.ordenes.append(orden)

        try:
            self._guardar_ordenes()
        except Exception:
            self.ordenes.remove(orden)
            raise

        return orden

    def buscar_orden(self, id_orden: str) -> OrdenProduccion:
        """Busca una orden de producción."""
        indice = self._buscar_indice_orden(id_orden)
        return self.ordenes[indice]

    def listar_ordenes(self) -> list[OrdenProduccion]:
        """Devuelve las órdenes registradas."""
        return self.ordenes.copy()

    def buscar_orden_por_pedido(
        self,
        id_pedido: str
    ) -> OrdenProduccion:
        """Busca la orden relacionada con un pedido.

        Raises:
            KeyError: Si no se encuentra una orden para el pedido.
            DatosProduccionInvalidosError: Si existen varias órdenes.
        """
        encontradas = [
            orden
            for orden in self.ordenes
            if orden.id_pedido == id_pedido
        ]

        if not encontradas:
            raise KeyError(
                f"No existe una orden para el pedido '{id_pedido}'."
            )

        if len(encontradas) > 1:
            raise DatosProduccionInvalidosError(
                f"Hay varias órdenes relacionadas con '{id_pedido}'."
            )

        return encontradas[0]

    def liberar_orden(self, id_orden: str) -> list:
        """Libera una orden y descuenta los materiales necesarios de P1.

        Primero valida el pedido y la BOM. Después solicita a P1 el
        consumo completo de materiales. Finalmente cambia el estado
        de la orden a liberada.

        Si falla el almacenamiento de P3 después del consumo de P1,
        intenta compensar los movimientos mediante entradas.

        Returns:
            list: Movimientos de inventario generados.

        Raises:
            KeyError: Si no existe la orden.
            ValueError: Si la orden no puede liberarse.
            DatosProduccionInvalidosError: Si faltan datos de producción.
        """
        indice = self._buscar_indice_orden(id_orden)
        orden = self.ordenes[indice]

        if orden.estado != "pendiente":
            raise ValueError(
                "Solo se pueden liberar órdenes pendientes."
            )

        pedido = self._validar_pedido(orden)

        if pedido is not None and pedido.situacion != "pendiente":
            raise DatosProduccionInvalidosError(
                "El pedido relacionado ya no está pendiente."
            )

        bom = self.buscar_bom(orden.producto)

        if bom is None:
            raise DatosProduccionInvalidosError(
                f"No existe una BOM para el producto '{orden.producto}'."
            )

        requerimientos = bom.calcular_requerimientos(
            orden.cantidad
        )

        datos_originales = orden.to_dict()

        # P1 valida todos los materiales antes de descontar existencias.
        movimientos = self.gestor_inventario.registrar_consumo_orden(
            id_orden,
            requerimientos
        )

        try:
            orden.cambiar_estado("liberada")
            self._guardar_ordenes()

        except Exception:
            # Se recupera el estado original de la orden.
            self._restaurar_orden(indice, datos_originales)

            # Se intenta devolver el inventario consumido.
            errores_compensacion = []

            for movimiento in movimientos:
                try:
                    self.gestor_inventario.registrar_entrada(
                        movimiento.id_material,
                        movimiento.cantidad,
                        (
                            "Reversión del consumo por fallo al guardar "
                            f"la liberación de {id_orden}"
                        )
                    )
                except Exception as error:
                    errores_compensacion.append(error)

            if errores_compensacion:
                raise RuntimeError(
                    "Falló el guardado de la orden y también una "
                    "o más compensaciones de inventario. "
                    "Se requiere conciliación manual."
                ) from errores_compensacion[0]

            raise

        return movimientos

    def iniciar_orden(self, id_orden: str) -> None:
        """Cambia una orden liberada al estado en proceso."""
        indice = self._buscar_indice_orden(id_orden)
        orden = self.ordenes[indice]

        datos_originales = orden.to_dict()

        try:
            orden.cambiar_estado("en_proceso")
            self._guardar_ordenes()
        except Exception:
            self._restaurar_orden(indice, datos_originales)
            raise

    def cancelar_orden(self, id_orden: str) -> None:
        """Cancela una orden pendiente.

        Si está vinculada a un pedido, también intenta cancelar el
        pedido correspondiente en P2.

        La orden se guarda primero en P3. Si P2 rechaza la cancelación,
        se intenta restaurar la orden.
        """
        indice = self._buscar_indice_orden(id_orden)
        orden = self.ordenes[indice]

        if orden.estado != "pendiente":
            raise ValueError(
                "Solo se pueden cancelar órdenes pendientes."
            )

        pedido = self._validar_pedido(orden)
        datos_originales = orden.to_dict()

        orden.cambiar_estado("cancelada")

        try:
            self._guardar_ordenes()
        except Exception:
            self._restaurar_orden(indice, datos_originales)
            raise

        if pedido is not None:
            try:
                self.gestor_pedidos.cambiar_estado(
                    pedido.folio,
                    "cancelado"
                )
            except Exception:
                self._restaurar_orden(indice, datos_originales)

                try:
                    self._guardar_ordenes()
                except Exception as error:
                    raise RuntimeError(
                        "Falló la cancelación del pedido y también "
                        "la restauración de la orden."
                    ) from error

                raise

    def finalizar_orden(self, id_orden: str) -> None:
        """Finaliza una orden cuando todas sus unidades tienen
        un resultado definitivo de calidad.

        Una unidad puede considerarse resuelta si fue rechazada
        durante un control o si recibió un resultado en EST-06.
        """
        indice = self._buscar_indice_orden(id_orden)
        orden = self.ordenes[indice]

        if orden.estado != "en_proceso":
            raise ValueError(
                "Solo se pueden finalizar órdenes en proceso."
            )

        for numero_unidad in range(1, orden.cantidad + 1):
            if not self._unidad_resuelta(
                id_orden,
                numero_unidad
            ):
                raise DatosProduccionInvalidosError(
                    f"La unidad {numero_unidad} todavía no tiene "
                    "un resultado definitivo de calidad."
                )

        datos_originales = orden.to_dict()

        try:
            orden.cambiar_estado("terminada")
            self._guardar_ordenes()
        except Exception:
            self._restaurar_orden(indice, datos_originales)
            raise

    # ---------------------------------------------------------
    # LISTAS DE MATERIALES (BOM)
    # ---------------------------------------------------------

    def registrar_bom(self, bom: BOM) -> BOM:
        """Registra una lista de materiales para un producto.

        No permite dos BOM para el mismo producto.
        """
        if not isinstance(bom, BOM):
            raise TypeError("Se debe proporcionar una BOM.")

        if any(
            existente.id_bom == bom.id_bom
            for existente in self.boms
        ):
            raise ValueError(
                f"La BOM '{bom.id_bom}' ya existe."
            )

        if self.buscar_bom(bom.producto) is not None:
            raise ValueError(
                f"Ya existe una BOM para '{bom.producto}'."
            )

        self.boms.append(bom)

        try:
            self.persistencia.guardar_boms(self.boms)
        except Exception:
            self.boms.remove(bom)
            raise

        return bom

    def buscar_bom(self, producto: str) -> BOM | None:
        """Busca una BOM por nombre de producto."""
        for bom in self.boms:
            if (
                self._normalizar_texto(bom.producto)
                == self._normalizar_texto(producto)
            ):
                return bom

        return None

    def listar_boms(self) -> list[BOM]:
        """Devuelve las listas de materiales registradas."""
        return self.boms.copy()

    # ---------------------------------------------------------
    # ESTACIONES
    # ---------------------------------------------------------

    def registrar_estacion(
        self,
        estacion: Estacion
    ) -> Estacion:
        """Registra una estación nueva."""
        if not isinstance(estacion, Estacion):
            raise TypeError(
                "Se debe proporcionar una Estacion."
            )

        if any(
            existente.id_estacion == estacion.id_estacion
            for existente in self.estaciones
        ):
            raise ValueError(
                f"La estación '{estacion.id_estacion}' ya existe."
            )

        if any(
            existente.secuencia == estacion.secuencia
            for existente in self.estaciones
        ):
            raise ValueError(
                f"La secuencia {estacion.secuencia} ya está ocupada."
            )

        self.estaciones.append(estacion)
        self.estaciones.sort(key=lambda elemento: elemento.secuencia)

        try:
            self.persistencia.guardar_estaciones(self.estaciones)
        except Exception:
            self.estaciones.remove(estacion)
            self.estaciones.sort(
                key=lambda elemento: elemento.secuencia
            )
            raise

        return estacion

    def buscar_estacion(
        self,
        id_estacion: str
    ) -> Estacion | None:
        """Busca una estación por identificador."""
        for estacion in self.estaciones:
            if estacion.id_estacion == id_estacion:
                return estacion

        return None

    def listar_estaciones(self) -> list[Estacion]:
        """Devuelve las estaciones ordenadas por secuencia."""
        return sorted(
            self.estaciones,
            key=lambda elemento: elemento.secuencia
        )

    # ---------------------------------------------------------
    # INSPECCIONES DE CALIDAD
    # ---------------------------------------------------------

    def _ultima_inspeccion(
        self,
        id_orden: str,
        numero_unidad: int,
        id_estacion: str
    ) -> InspeccionCalidad | None:
        """Obtiene la última inspección de una unidad en una estación."""
        encontradas = [
            inspeccion
            for inspeccion in self.inspecciones
            if (
                inspeccion.id_orden == id_orden
                and inspeccion.numero_unidad == numero_unidad
                and inspeccion.id_estacion == id_estacion
            )
        ]

        if not encontradas:
            return None

        # Las inspecciones se conservan en el orden de registro.
        return encontradas[-1]

    def _unidad_rechazada(
        self,
        id_orden: str,
        numero_unidad: int
    ) -> bool:
        """Comprueba si una unidad ya fue rechazada."""
        for estacion in ("EST-03", "EST-04", "EST-06"):
            inspeccion = self._ultima_inspeccion(
                id_orden,
                numero_unidad,
                estacion
            )

            if (
                inspeccion is not None
                and inspeccion.resultado == "RECHAZADO"
            ):
                return True

        return False

    def _validar_secuencia_inspeccion(
        self,
        inspeccion: InspeccionCalidad
    ) -> None:
        """Valida que las inspecciones respeten la secuencia del proceso."""
        id_orden = inspeccion.id_orden
        numero_unidad = inspeccion.numero_unidad
        id_estacion = inspeccion.id_estacion

        if id_estacion not in self.ESTACIONES_CONTROL:
            raise DatosProduccionInvalidosError(
                "La estación indicada no es un punto de control de calidad."
            )

        if self._unidad_rechazada(id_orden, numero_unidad):
            raise DatosProduccionInvalidosError(
                "La unidad ya fue rechazada y no puede continuar."
            )

        inspeccion_actual = self._ultima_inspeccion(
            id_orden,
            numero_unidad,
            id_estacion
        )

        # Una nueva inspección en la misma estación solo se permite
        # cuando la anterior solicitó retrabajo.
        if inspeccion_actual is not None:
            if inspeccion_actual.resultado != "REQUIERE_RETRABAJO":
                raise DatosProduccionInvalidosError(
                    "La unidad ya cuenta con un resultado definitivo "
                    "en esta estación."
                )

        if id_estacion == "EST-03":
            if (
                self._ultima_inspeccion(
                    id_orden,
                    numero_unidad,
                    "EST-04"
                ) is not None
                or self._ultima_inspeccion(
                    id_orden,
                    numero_unidad,
                    "EST-06"
                ) is not None
            ):
                raise DatosProduccionInvalidosError(
                    "La unidad ya avanzó a una estación posterior."
                )

        elif id_estacion == "EST-04":
            anterior = self._ultima_inspeccion(
                id_orden,
                numero_unidad,
                "EST-03"
            )

            if (
                anterior is None
                or anterior.resultado != "APROBADO"
            ):
                raise DatosProduccionInvalidosError(
                    "La unidad debe aprobar EST-03 antes de pasar a EST-04."
                )

            if self._ultima_inspeccion(
                id_orden,
                numero_unidad,
                "EST-06"
            ) is not None:
                raise DatosProduccionInvalidosError(
                    "La unidad ya cuenta con una inspección final."
                )

        elif id_estacion == "EST-06":
            anterior = self._ultima_inspeccion(
                id_orden,
                numero_unidad,
                "EST-04"
            )

            if (
                anterior is None
                or anterior.resultado != "APROBADO"
            ):
                raise DatosProduccionInvalidosError(
                    "La unidad debe aprobar EST-04 antes de la "
                    "inspección final."
                )

    def registrar_inspeccion(
        self,
        inspeccion: InspeccionCalidad
    ) -> InspeccionCalidad:
        """Registra una inspección de calidad para una unidad.

        La orden debe estar en proceso y la unidad debe encontrarse
        dentro de la cantidad solicitada.
        """
        if not isinstance(inspeccion, InspeccionCalidad):
            raise TypeError(
                "Se debe proporcionar una InspeccionCalidad."
            )

        if any(
            existente.id_inspeccion == inspeccion.id_inspeccion
            for existente in self.inspecciones
        ):
            raise ValueError(
                f"La inspección '{inspeccion.id_inspeccion}' ya existe."
            )

        orden = self.buscar_orden(inspeccion.id_orden)

        if orden.estado != "en_proceso":
            raise DatosProduccionInvalidosError(
                "Solo se pueden inspeccionar órdenes en proceso."
            )

        if not 1 <= inspeccion.numero_unidad <= orden.cantidad:
            raise DatosProduccionInvalidosError(
                "El número de unidad está fuera del rango de la orden."
            )

        if self.buscar_estacion(inspeccion.id_estacion) is None:
            raise DatosProduccionInvalidosError(
                "La estación de la inspección no existe."
            )

        self._validar_secuencia_inspeccion(inspeccion)

        self.inspecciones.append(inspeccion)

        try:
            self.persistencia.guardar_inspecciones(
                self.inspecciones
            )
        except Exception:
            self.inspecciones.remove(inspeccion)
            raise

        return inspeccion

    def _unidad_resuelta(
        self,
        id_orden: str,
        numero_unidad: int
    ) -> bool:
        """Determina si una unidad ya tiene un resultado definitivo."""
        if self._unidad_rechazada(id_orden, numero_unidad):
            return True

        inspeccion_final = self._ultima_inspeccion(
            id_orden,
            numero_unidad,
            "EST-06"
        )

        return (
            inspeccion_final is not None
            and inspeccion_final.resultado in {
                "APROBADO",
                "RECHAZADO"
            }
        )

    def puede_entregarse(self, id_orden: str) -> bool:
        """Indica si todas las unidades aprobaron la inspección final.

        Una orden terminada no necesariamente está autorizada para
        entregarse: alguna de sus unidades pudo haber sido rechazada.
        """
        orden = self.buscar_orden(id_orden)

        if orden.estado != "terminada":
            return False

        for numero_unidad in range(1, orden.cantidad + 1):
            inspeccion_final = self._ultima_inspeccion(
                id_orden,
                numero_unidad,
                "EST-06"
            )

            if (
                inspeccion_final is None
                or inspeccion_final.resultado != "APROBADO"
            ):
                return False

        return True

    def listar_inspecciones(
        self,
        id_orden: str | None = None
    ) -> list[InspeccionCalidad]:
        """Lista las inspecciones, opcionalmente filtradas por orden."""
        if id_orden is None:
            return self.inspecciones.copy()

        return [
            inspeccion
            for inspeccion in self.inspecciones
            if inspeccion.id_orden == id_orden
        ]

    # ---------------------------------------------------------
    # INTEGRACIÓN CON LOGÍSTICA (P2)
    # ---------------------------------------------------------

    def asignar_ruta_pedido(
        self,
        id_pedido: str,
        clave_ruta: str
    ) -> None:
        """Asigna una ruta solo cuando toda la producción fue aprobada."""
        orden = self.buscar_orden_por_pedido(id_pedido)

        if not self.puede_entregarse(orden.id_orden):
            raise DatosProduccionInvalidosError(
                "No se puede asignar una ruta: la producción no está "
                "terminada y aprobada en su totalidad."
            )

        self.gestor_pedidos.asignar_ruta(
            id_pedido,
            clave_ruta
        )

    def iniciar_transito_pedido(self, id_pedido: str) -> None:
        """Permite iniciar el tránsito únicamente con producción aprobada."""
        orden = self.buscar_orden_por_pedido(id_pedido)

        if not self.puede_entregarse(orden.id_orden):
            raise DatosProduccionInvalidosError(
                "No se puede iniciar el tránsito: la producción no "
                "está aprobada en su totalidad."
            )

        self.gestor_pedidos.cambiar_estado(
            id_pedido,
            "en_transito"
        )

    # ---------------------------------------------------------
    # ANÁLISIS DE CAPACIDAD PRODUCTIVA
    # ---------------------------------------------------------

    def calcular_tiempo_flujo(self) -> int:
        """Calcula el tiempo total de procesamiento de una unidad."""
        if not self.estaciones:
            raise DatosProduccionInvalidosError(
                "No hay estaciones registradas."
            )

        return sum(
            estacion.tiempo_estandar_minutos
            for estacion in self.estaciones
        )

    def obtener_cuello_botella(self) -> Estacion:
        """Devuelve la estación con mayor tiempo estándar."""
        if not self.estaciones:
            raise DatosProduccionInvalidosError(
                "No hay estaciones registradas."
            )

        return max(
            self.estaciones,
            key=lambda estacion: estacion.tiempo_estandar_minutos
        )

    def calcular_capacidad_hora(self) -> Decimal:
        """Calcula la capacidad teórica de producción por hora."""
        cuello_botella = self.obtener_cuello_botella()

        return (
            Decimal("60")
            / Decimal(cuello_botella.tiempo_estandar_minutos)
        )

    def calcular_tiempo_estimado_lote(
        self,
        cantidad: int
    ) -> int:
        """Estima el tiempo de flujo para un lote de producción.

        Considera el tiempo total de procesamiento de la primera unidad
        y el ciclo del cuello de botella para las unidades posteriores.
        """
        if (
            isinstance(cantidad, bool)
            or not isinstance(cantidad, int)
            or cantidad <= 0
        ):
            raise ValueError(
                "La cantidad debe ser un entero positivo."
            )

        tiempo_flujo = self.calcular_tiempo_flujo()

        cuello_botella = self.obtener_cuello_botella()

        return (
            tiempo_flujo
            + (cantidad - 1)
            * cuello_botella.tiempo_estandar_minutos
        )

    def calcular_utilizacion_estaciones(
        self
    ) -> dict[str, Decimal]:
        """Calcula la utilización teórica de cada estación.

        La utilización se calcula con respecto al ciclo del cuello
        de botella.
        """
        cuello_botella = self.obtener_cuello_botella()

        ciclo = Decimal(
            cuello_botella.tiempo_estandar_minutos
        )

        return {
            estacion.id_estacion: (
                Decimal(estacion.tiempo_estandar_minutos)
                / ciclo
                * Decimal("100")
            )
            for estacion in self.estaciones
        }

    @staticmethod
    def calcular_takt_time(
        minutos_disponibles: Decimal,
        demanda: int
    ) -> Decimal:
        """Calcula el takt time con el tiempo disponible y la demanda.

        Args:
            minutos_disponibles: Tiempo disponible del periodo.
            demanda: Unidades requeridas durante ese periodo.

        Returns:
            Decimal: Tiempo disponible por unidad.

        Raises:
            ValueError: Si los valores proporcionados no son válidos.
        """
        if (
            not isinstance(minutos_disponibles, Decimal)
            or not minutos_disponibles.is_finite()
            or minutos_disponibles <= 0
        ):
            raise ValueError(
                "Los minutos disponibles deben ser un Decimal positivo."
            )

        if (
            isinstance(demanda, bool)
            or not isinstance(demanda, int)
            or demanda <= 0
        ):
            raise ValueError(
                "La demanda debe ser un entero positivo."
            )

        return minutos_disponibles / Decimal(demanda)