from dominio.usuario import Usuario


class Administrador(Usuario):
    """Administrador ES UN Usuario: gestiona el catálogo (destinos y paquetes) y revisa todas las reservas."""

    @property
    def rol(self):
        return "ADMIN"

    def puedeGestionarCatalogo(self):
        return self.activo

    def puedeReservar(self):
        return False

    def descripcion(self):
        return f"Administrador {self.nombreUsuario}"
