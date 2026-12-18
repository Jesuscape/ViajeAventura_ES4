from repositorio import (ClienteRepositorio, ConexionBD, DestinoRepositorio, PaqueteRepositorio,
                         ReservaRepositorio, UsuarioRepositorio)
from seguridad.autenticador import Autenticador
from servicios.servicio_catalogo import ServicioCatalogo
from servicios.servicio_clientes import ServicioClientes
from servicios.servicio_reservas import ServicioReservas


class SistemaViajes:
    """Arma todas las piezas (conexión, repositorios y servicios) en un solo lugar."""

    def __init__(self, cifrador, ruta_bd=None, reloj=None):
        self.bd = ConexionBD(ruta_bd)
        self.bd.inicializar_bd()
        self.usuarios = UsuarioRepositorio(self.bd)
        self.clientes_repo = ClienteRepositorio(self.bd, cifrador)
        self.destinos = DestinoRepositorio(self.bd)
        self.paquetes = PaqueteRepositorio(self.bd)
        self.reservas_repo = ReservaRepositorio(self.bd, self.usuarios, self.clientes_repo, self.paquetes)
        self.autenticador = Autenticador(self.usuarios, reloj) if reloj else Autenticador(self.usuarios)
        self.catalogo = ServicioCatalogo(self.destinos, self.paquetes)
        self.clientes = ServicioClientes(self.clientes_repo)
        self.reservas = ServicioReservas(self.reservas_repo, self.paquetes, self.clientes_repo)

    def cerrar(self):
        self.bd.cerrar()
