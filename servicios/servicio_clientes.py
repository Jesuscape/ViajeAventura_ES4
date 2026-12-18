from dominio import Cliente
from seguridad.sesion import exigir_agente


class ServicioClientes:
    """Casos de uso de clientes: el agente de ventas registra a sus clientes y consulta la lista."""

    def __init__(self, repo_clientes):
        self._clientes = repo_clientes

    def registrar(self, sesion, nombreCompleto, rut, telefono):
        agente = exigir_agente(sesion)
        cliente = Cliente(None, nombreCompleto, rut, telefono, agente.idUsuario)   # valida RUT, teléfono y nombre
        return self._clientes.guardar(cliente, agente.idUsuario)                 # RUT repetido -> RegistroDuplicadoError

    def listar(self, sesion):
        exigir_agente(sesion)
        return self._clientes.listar()

    def obtener(self, sesion, id_cliente):
        exigir_agente(sesion)
        return self._clientes.obtener_por_id(id_cliente)
