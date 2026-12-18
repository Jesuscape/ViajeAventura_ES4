from datetime import date

from dominio import Cliente, RegistroNoEncontradoError
from repositorio.base_repo import BaseRepositorio


class ClienteRepositorio(BaseRepositorio):
    """Persistencia de los clientes de la agencia. El RUT y el teléfono se guardan cifrados."""

    def __init__(self, bd, cifrador):
        super().__init__(bd)
        self._cifrador = cifrador

    def guardar(self, cliente, id_agente):
        """Guarda el cliente con su RUT cifrado y la huella HMAC que impide RUT repetidos."""
        def operaciones(conn):
            cursor = conn.execute(
                "INSERT INTO cliente (nombre_completo, rut_cifrado, rut_indice, telefono_cifrado, id_agente, "
                "fecha_registro) VALUES (?, ?, ?, ?, ?, ?)",
                (cliente.nombreCompleto, self._cifrador.cifrar(cliente.rut), self._cifrador.indice(cliente.rut),
                 self._cifrador.cifrar(cliente.telefono), id_agente, date.today().isoformat()))
            cliente._asignar_id(cursor.lastrowid)
        self._transaccion(operaciones)
        return cliente

    def _armar(self, f):
        return Cliente(f[0], f[1], self._cifrador.descifrar(f[2]), self._cifrador.descifrar(f[3]), f[4])

    def obtener_por_id(self, id_cliente):
        filas = self._consultar("SELECT id_cliente, nombre_completo, rut_cifrado, telefono_cifrado, id_agente "
                                "FROM cliente WHERE id_cliente = ?", (id_cliente,))
        if not filas:
            raise RegistroNoEncontradoError(f"No existe el cliente con id {id_cliente}.")
        return self._armar(filas[0])

    def listar(self):
        filas = self._consultar("SELECT id_cliente, nombre_completo, rut_cifrado, telefono_cifrado, id_agente "
                                "FROM cliente ORDER BY nombre_completo")
        return [self._armar(f) for f in filas]
