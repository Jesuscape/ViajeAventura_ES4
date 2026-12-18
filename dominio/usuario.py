from abc import ABC, abstractmethod
from datetime import date

from dominio.validaciones import correo_valido, nombre_usuario_valido, texto_no_vacio


class Usuario(ABC):
    """«abstract» Usuario: datos de acceso comunes a AgenteVentas y Administrador.
    La clave nunca se guarda en texto plano: el objeto solo conoce su hash bcrypt."""

    def __init__(self, idUsuario, nombreUsuario, correo, claveHash, activo=True, fechaRegistro=None):
        self.__idUsuario = idUsuario                                         # -idUsuario (lo asigna la BD)
        self._nombreUsuario = nombre_usuario_valido(nombreUsuario)           # #nombreUsuario
        self._correo = correo_valido(correo)                                 # #correo
        self.__claveHash = texto_no_vacio(claveHash, "El hash de la clave", 100)  # -claveHash
        self._activo = bool(activo)
        self._fechaRegistro = fechaRegistro or date.today()

    @property
    def idUsuario(self):
        return self.__idUsuario

    def _asignar_id(self, nuevo_id):
        """Solo el repositorio lo usa, una vez que la BD genera el id."""
        if self.__idUsuario is None:
            self.__idUsuario = nuevo_id

    @property
    def nombreUsuario(self):
        return self._nombreUsuario

    @property
    def correo(self):
        return self._correo

    @property
    def claveHash(self):
        """Solo lectura: se expone el hash (para guardarlo), nunca la clave."""
        return self.__claveHash

    def _reemplazar_hash(self, nuevo_hash):
        self.__claveHash = texto_no_vacio(nuevo_hash, "El hash de la clave", 100)

    @property
    def activo(self):
        return self._activo

    @property
    def fechaRegistro(self):
        return self._fechaRegistro

    @property
    @abstractmethod
    def rol(self):
        """'ADMIN' o 'AGENTE'."""

    @abstractmethod
    def puedeGestionarCatalogo(self):
        """True si puede crear, modificar o eliminar destinos y paquetes."""

    @abstractmethod
    def puedeReservar(self):
        """True si puede reservar paquetes para sus clientes."""

    @abstractmethod
    def descripcion(self):
        """Cada subclase define cómo se muestra."""

    def __str__(self):
        return self.descripcion()
