from datetime import date, datetime

from dominio import EstadoReserva, RegistroNoEncontradoError, Reserva, ReservaInvalidaError
from repositorio.base_repo import BaseRepositorio

_SELECT = ("SELECT id_reserva, id_agente, id_cliente, id_paquete, cantidad_personas, monto_total, fecha_reserva, "
           "estado FROM reserva ")


class ReservaRepositorio(BaseRepositorio):
    """Registro, consulta y cancelación de reservas. Usa los otros repositorios para armar los objetos."""

    def __init__(self, bd, repo_usuarios, repo_clientes, repo_paquetes):
        super().__init__(bd)
        self._usuarios = repo_usuarios
        self._clientes = repo_clientes
        self._paquetes = repo_paquetes

    def registrar(self, reserva, hoy=None):
        """Transacción atómica: descuenta cupos y guarda la reserva.
        El UPDATE solo descuenta si quedan cupos suficientes y el viaje no ha comenzado;
        si no afecta ninguna fila se hace rollback. Así dos reservas simultáneas
        nunca dejan cupos negativos."""
        hoy = hoy or date.today()
        personas, id_paquete = reserva.cantidadPersonas, reserva.paquete.idPaquete

        def operaciones(conn):
            cursor = conn.execute(
                "UPDATE paquete SET cupos_disponibles = cupos_disponibles - ? "
                "WHERE id_paquete = ? AND cupos_disponibles >= ? AND fecha_inicio > ?",
                (personas, id_paquete, personas, hoy.isoformat()))
            if cursor.rowcount == 0:
                raise ReservaInvalidaError("No quedan cupos suficientes o el paquete ya no está disponible.")
            cursor = conn.execute(
                "INSERT INTO reserva (id_agente, id_cliente, id_paquete, cantidad_personas, monto_total, "
                "fecha_reserva, estado) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (reserva.agente.idUsuario, reserva.cliente.idCliente, id_paquete, personas, reserva.montoTotal,
                 reserva.fechaReserva.isoformat(), reserva.estado.value))
            reserva._asignar_id(cursor.lastrowid)

        self._transaccion(operaciones)
        return reserva

    def _armar(self, fila, cache):
        """cache guarda agentes, clientes y paquetes ya leídos para no repetir consultas."""
        for clave, repo, id_ in (("a", self._usuarios, fila[1]), ("c", self._clientes, fila[2]),
                                 ("p", self._paquetes, fila[3])):
            if (clave, id_) not in cache:
                cache[(clave, id_)] = repo.obtener_por_id(id_)
        return Reserva(fila[0], cache[("a", fila[1])], cache[("c", fila[2])], cache[("p", fila[3])], fila[4],
                       fila[5], datetime.fromisoformat(fila[6]), EstadoReserva(fila[7]))

    def obtener_por_id(self, id_reserva):
        filas = self._consultar(_SELECT + "WHERE id_reserva = ?", (id_reserva,))
        if not filas:
            raise RegistroNoEncontradoError(f"No existe la reserva #{id_reserva}.")
        return self._armar(filas[0], {})

    def historial_cliente(self, id_cliente):
        filas = self._consultar(_SELECT + "WHERE id_cliente = ? ORDER BY fecha_reserva DESC, id_reserva DESC",
                                (id_cliente,))
        cache = {}
        return [self._armar(f, cache) for f in filas]

    def listar_todas(self):
        cache = {}
        return [self._armar(f, cache) for f in self._consultar(_SELECT + "ORDER BY id_reserva DESC")]

    def cancelar(self, reserva):
        """Transacción: cambia el estado y devuelve los cupos al paquete."""
        def operaciones(conn):
            cursor = conn.execute("UPDATE reserva SET estado = 'CANCELADA' WHERE id_reserva = ? AND estado = 'CONFIRMADA'",
                                  (reserva.idReserva,))
            if cursor.rowcount == 0:
                raise ReservaInvalidaError("La reserva no existe o ya estaba cancelada.")
            conn.execute("UPDATE paquete SET cupos_disponibles = MIN(cupos_totales, cupos_disponibles + ?) "
                         "WHERE id_paquete = ?", (reserva.cantidadPersonas, reserva.paquete.idPaquete))
        self._transaccion(operaciones)
