from datetime import date

from dominio.formato import pesos
from dominio.excepciones import DatoInvalidoError, ReservaInvalidaError
from dominio.validaciones import entero_en_rango, entero_positivo, fecha_valida, texto_no_vacio


class PaqueteTuristico:
    """Paquete que combina uno o más Destinos (agregación) con fechas, cupos y descuento.
    El precio no se guarda: se calcula siempre a partir de los destinos seleccionados."""

    DESCUENTO_MAXIMO = 30

    def __init__(self, idPaquete, nombre, fechaInicio, fechaFin, cuposTotales, descuento=0,
                 cuposDisponibles=None):
        self.__idPaquete = idPaquete
        self._nombre = texto_no_vacio(nombre, "El nombre del paquete", 60)
        self._fechaInicio, self._fechaFin = self._validar_fechas(fechaInicio, fechaFin)
        self._cuposTotales = entero_positivo(cuposTotales, "Los cupos totales")
        if cuposDisponibles is None:
            cuposDisponibles = cuposTotales
        self._cuposDisponibles = entero_en_rango(cuposDisponibles, "Los cupos disponibles", 0, cuposTotales)
        self._descuento = entero_en_rango(descuento, "El descuento (%)", 0, self.DESCUENTO_MAXIMO)
        self._destinos = []

    @staticmethod
    def _validar_fechas(inicio, fin):
        inicio = fecha_valida(inicio, "La fecha de inicio")
        fin = fecha_valida(fin, "La fecha de término")
        if fin <= inicio:
            raise DatoInvalidoError("La fecha de término debe ser posterior a la fecha de inicio.")
        return inicio, fin

    @property
    def idPaquete(self):
        return self.__idPaquete

    def _asignar_id(self, nuevo_id):
        if self.__idPaquete is None:
            self.__idPaquete = nuevo_id

    @property
    def nombre(self):
        return self._nombre

    @property
    def fechaInicio(self):
        return self._fechaInicio

    @property
    def fechaFin(self):
        return self._fechaFin

    @property
    def cuposTotales(self):
        return self._cuposTotales

    @property
    def cuposDisponibles(self):
        return self._cuposDisponibles

    @property
    def descuento(self):
        return self._descuento

    @property
    def destinos(self):
        return list(self._destinos)          # copia: desde afuera no se puede alterar la lista interna

    def agregarDestino(self, destino):
        if destino in self._destinos:
            raise DatoInvalidoError(f"El destino '{destino.nombre}' ya está en el paquete.")
        self._destinos.append(destino)

    def quitarDestino(self, destino):
        if destino not in self._destinos:
            raise DatoInvalidoError(f"El destino '{destino.nombre}' no está en el paquete.")
        self._destinos.remove(destino)

    def reemplazarDestinos(self, destinos):
        nuevos = []
        for d in destinos:
            if d in nuevos:
                raise DatoInvalidoError(f"El destino '{d.nombre}' está repetido.")
            nuevos.append(d)
        if not nuevos:
            raise DatoInvalidoError("El paquete debe tener al menos un destino.")
        self._destinos = nuevos

    def noches(self):
        return (self._fechaFin - self._fechaInicio).days

    def costoSinDescuento(self):
        return sum(d.costoBase for d in self._destinos)

    def calcularCosto(self):
        """Precio final por persona = suma de los costos base de los destinos - descuento (%)."""
        return round(self.costoSinDescuento() * (100 - self._descuento) / 100)

    def estaDisponible(self, hoy=None):
        hoy = hoy or date.today()
        return bool(self._destinos) and self._cuposDisponibles > 0 and self._fechaInicio > hoy

    def actualizarDatos(self, nombre, fechaInicio, fechaFin, cuposTotales, descuento):
        nombre = texto_no_vacio(nombre, "El nombre del paquete", 60)
        inicio, fin = self._validar_fechas(fechaInicio, fechaFin)
        cuposTotales = entero_positivo(cuposTotales, "Los cupos totales")
        descuento = entero_en_rango(descuento, "El descuento (%)", 0, self.DESCUENTO_MAXIMO)
        vendidos = self._cuposTotales - self._cuposDisponibles
        if cuposTotales < vendidos:
            raise DatoInvalidoError(f"No se pueden dejar {cuposTotales} cupos: ya hay {vendidos} reservados.")
        self._nombre, self._fechaInicio, self._fechaFin = nombre, inicio, fin
        self._cuposTotales, self._descuento = cuposTotales, descuento
        self._cuposDisponibles = cuposTotales - vendidos

    def descontarCupos(self, cantidad):
        if cantidad > self._cuposDisponibles:
            raise ReservaInvalidaError(f"Cupos insuficientes en '{self._nombre}': quedan {self._cuposDisponibles}.")
        self._cuposDisponibles -= cantidad

    def liberarCupos(self, cantidad):
        self._cuposDisponibles = min(self._cuposTotales, self._cuposDisponibles + cantidad)

    def __str__(self):
        ruta = " -> ".join(d.nombre for d in self._destinos) or "sin destinos"
        precio = pesos(self.calcularCosto())
        return (f"[{self.idPaquete}] {self._nombre} ({self._fechaInicio:%d-%m-%Y} al {self._fechaFin:%d-%m-%Y}, "
                f"{self.noches()} noches) | {ruta} | {precio} p/p"
                f"{f' (-{self._descuento}%)' if self._descuento else ''} | cupos {self._cuposDisponibles}/{self._cuposTotales}")
