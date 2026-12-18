from dominio.validaciones import rut_valido, telefono_valido, texto_no_vacio


class Cliente:
    """Cliente de la agencia (pasajero). NO es un usuario del sistema: no inicia sesión.
    Lo registra un agente de ventas y el agente reserva paquetes para él.
    Su RUT y su teléfono son datos sensibles: en memoria van en claro, pero el repositorio los guarda cifrados."""

    def __init__(self, idCliente, nombreCompleto, rut, telefono, idAgente=None):
        self.__idCliente = idCliente                       # -idCliente (lo asigna la BD)
        self._nombreCompleto = texto_no_vacio(nombreCompleto, "El nombre completo", 80)
        self.__rut = rut_valido(rut)                       # -rut (sensible)
        self.__telefono = telefono_valido(telefono)        # -telefono (sensible)
        self._idAgente = idAgente                          # agente que registró al cliente

    @property
    def idCliente(self):
        return self.__idCliente

    def _asignar_id(self, nuevo_id):
        if self.__idCliente is None:
            self.__idCliente = nuevo_id

    @property
    def nombreCompleto(self):
        return self._nombreCompleto

    @property
    def rut(self):
        return self.__rut

    @property
    def telefono(self):
        return self.__telefono

    @property
    def idAgente(self):
        return self._idAgente

    def rutEnmascarado(self):
        """Para mostrar en pantalla sin exponer el RUT completo: ****5678-5."""
        return "****" + self.__rut[-6:]

    def actualizarTelefono(self, telefono):
        self.__telefono = telefono_valido(telefono)

    def __str__(self):
        return f"Cliente #{self.__idCliente} {self._nombreCompleto} RUT {self.rutEnmascarado()}"
