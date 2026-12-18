import secrets
from datetime import datetime, timedelta

from dominio.excepciones import AccesoDenegadoError, SesionExpiradaError


class Sesion:
    """Sesión de un usuario autenticado. Vence tras 15 minutos sin actividad."""

    MINUTOS_INACTIVIDAD = 15

    def __init__(self, usuario, ahora=None):
        self.__usuario = usuario
        self.__token = secrets.token_hex(16)        # identificador aleatorio no predecible
        self.__inicio = ahora or datetime.now()
        self.__ultimaActividad = self.__inicio
        self.__activa = True

    @property
    def token(self):
        return self.__token

    @property
    def inicio(self):
        return self.__inicio

    @property
    def activa(self):
        return self.__activa

    def usuario(self, ahora=None):
        """Devuelve el usuario solo si la sesión sigue vigente (y renueva su actividad)."""
        ahora = ahora or datetime.now()
        if not self.__activa:
            raise SesionExpiradaError("La sesión fue cerrada. Inicia sesión nuevamente.")
        if ahora - self.__ultimaActividad > timedelta(minutes=self.MINUTOS_INACTIVIDAD):
            self.__activa = False
            raise SesionExpiradaError("La sesión expiró por inactividad. Inicia sesión nuevamente.")
        self.__ultimaActividad = ahora
        return self.__usuario

    def cerrar(self):
        self.__activa = False


def exigir_admin(sesion, ahora=None):
    usuario = sesion.usuario(ahora)
    if not usuario.puedeGestionarCatalogo():
        raise AccesoDenegadoError("Acceso denegado: esta operación es solo para administradores.")
    return usuario


def exigir_agente(sesion, ahora=None):
    usuario = sesion.usuario(ahora)
    if not usuario.puedeReservar():
        raise AccesoDenegadoError("Acceso denegado: esta operación es solo para agentes de ventas.")
    return usuario
