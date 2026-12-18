from datetime import date, datetime
from enum import Enum

from dominio.formato import pesos
from dominio.excepciones import ReservaInvalidaError
from dominio.validaciones import entero_en_rango


class EstadoReserva(Enum):
    CONFIRMADA = "CONFIRMADA"
    CANCELADA = "CANCELADA"


class Reserva:
    """Reserva que un AgenteVentas hace para un Cliente sobre un PaqueteTuristico.
    El monto se congela al reservar: si después cambia el precio del paquete,
    la reserva mantiene lo que el cliente pagó."""

    MAX_PERSONAS = 10

    def __init__(self, idReserva, agente, cliente, paquete, cantidadPersonas, montoTotal=None,
                 fechaReserva=None, estado=EstadoReserva.CONFIRMADA):
        self.__idReserva = idReserva
        self._agente = agente
        self._cliente = cliente
        self._paquete = paquete
        self._cantidadPersonas = entero_en_rango(cantidadPersonas, "La cantidad de personas", 1, self.MAX_PERSONAS)
        self._montoTotal = montoTotal if montoTotal is not None else paquete.calcularCosto() * cantidadPersonas
        self._fechaReserva = fechaReserva or datetime.now().replace(microsecond=0)
        self._estado = estado

    @classmethod
    def crear(cls, agente, cliente, paquete, cantidadPersonas, hoy=None):
        """Crea una reserva nueva validando las reglas del negocio y descontando cupos."""
        if not agente.puedeReservar():
            raise ReservaInvalidaError("Este usuario no puede realizar reservas.")
        if not paquete.estaDisponible(hoy):
            raise ReservaInvalidaError(f"El paquete '{paquete.nombre}' no está disponible para reservar.")
        reserva = cls(None, agente, cliente, paquete, cantidadPersonas)
        paquete.descontarCupos(cantidadPersonas)
        return reserva

    @property
    def idReserva(self):
        return self.__idReserva

    def _asignar_id(self, nuevo_id):
        if self.__idReserva is None:
            self.__idReserva = nuevo_id

    @property
    def agente(self):
        return self._agente

    @property
    def cliente(self):
        return self._cliente

    @property
    def paquete(self):
        return self._paquete

    @property
    def cantidadPersonas(self):
        return self._cantidadPersonas

    @property
    def montoTotal(self):
        return self._montoTotal

    @property
    def fechaReserva(self):
        return self._fechaReserva

    @property
    def estado(self):
        return self._estado

    def puedeCancelarse(self, hoy=None):
        hoy = hoy or date.today()
        return self._estado == EstadoReserva.CONFIRMADA and self._paquete.fechaInicio > hoy

    def cancelar(self, hoy=None):
        if self._estado == EstadoReserva.CANCELADA:
            raise ReservaInvalidaError("La reserva ya estaba cancelada.")
        if not self.puedeCancelarse(hoy):
            raise ReservaInvalidaError("No se puede cancelar: el viaje ya comenzó o terminó.")
        self._estado = EstadoReserva.CANCELADA
        self._paquete.liberarCupos(self._cantidadPersonas)

    def __str__(self):
        monto = pesos(self._montoTotal)
        return (f"Reserva #{self.idReserva} | {self._paquete.nombre} | {self._cliente.nombreCompleto} | "
                f"{self._cantidadPersonas} persona(s) | {monto} | "
                f"{self._fechaReserva:%d-%m-%Y %H:%M} | {self._estado.value}")
