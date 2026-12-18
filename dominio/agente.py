from dominio.usuario import Usuario


class AgenteVentas(Usuario):
    """Agente de ventas ES UN Usuario: se autentica, registra clientes, consulta paquetes
    y reserva paquetes para sus clientes. No gestiona el catálogo."""

    @property
    def rol(self):
        return "AGENTE"

    def puedeGestionarCatalogo(self):
        return False

    def puedeReservar(self):
        return self.activo

    def descripcion(self):
        return f"Agente de ventas {self.nombreUsuario}"
