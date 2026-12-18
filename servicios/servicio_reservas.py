from dominio import RegistroNoEncontradoError, Reserva
from seguridad.sesion import exigir_admin, exigir_agente


class ServicioReservas:
    """Casos de uso de reservas. El agente de ventas reserva y consulta para sus clientes,
    y cancela las reservas que él mismo hizo. El administrador ve todas las reservas."""

    def __init__(self, repo_reservas, repo_paquetes, repo_clientes):
        self._reservas = repo_reservas
        self._paquetes = repo_paquetes
        self._clientes = repo_clientes

    def reservar(self, sesion, id_paquete, id_cliente, cantidadPersonas, hoy=None):
        agente = exigir_agente(sesion)
        cliente = self._clientes.obtener_por_id(id_cliente)
        paquete = self._paquetes.obtener_por_id(id_paquete)
        reserva = Reserva.crear(agente, cliente, paquete, cantidadPersonas, hoy)   # reglas del negocio
        return self._reservas.registrar(reserva, hoy)                               # transacción en la BD

    def historial(self, sesion, id_cliente):
        exigir_agente(sesion)
        cliente = self._clientes.obtener_por_id(id_cliente)
        return self._reservas.historial_cliente(cliente.idCliente)

    def cancelar(self, sesion, id_reserva, hoy=None):
        agente = exigir_agente(sesion)
        reserva = self._reservas.obtener_por_id(id_reserva)
        if reserva.agente.idUsuario != agente.idUsuario:
            # Se responde igual que si no existiera: no se confirma que la reserva es de otro agente
            raise RegistroNoEncontradoError(f"No existe la reserva #{id_reserva}.")
        reserva.cancelar(hoy)
        self._reservas.cancelar(reserva)
        return reserva

    def listar_todas(self, sesion):
        exigir_admin(sesion)
        return self._reservas.listar_todas()
