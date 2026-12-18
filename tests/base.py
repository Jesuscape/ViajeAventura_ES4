import unittest
from datetime import date, timedelta

from seguridad import CifradorDatos, GestorClaves
from servicios import SistemaViajes

GestorClaves.COSTO = 4      # en las pruebas se baja el costo de bcrypt para que corran rápido


class PruebaConSistema(unittest.TestCase):
    """Cada prueba parte con una base nueva en memoria, un administrador, un agente de ventas
    y un cliente registrado por ese agente."""

    def setUp(self):
        self.app = SistemaViajes(CifradorDatos(*CifradorDatos.generar_claves()), ":memory:")
        self.hoy = date.today()
        auth = self.app.autenticador
        auth.crear_administrador("admin.test", "admin@test.cl", "Admin#2026", "Admin#2026")
        auth.registrar_agente("agente.uno", "uno@test.cl", "Agente#2026", "Agente#2026")
        self.admin = auth.iniciar_sesion("admin.test", "Admin#2026")
        self.agente = auth.iniciar_sesion("agente.uno", "Agente#2026")
        self.cliente = self.app.clientes.registrar(self.agente, "Ana Soto", "11111111-1", "+56911111111")
        cat = self.app.catalogo
        self.d1 = cat.crear_destino(self.admin, "Valparaíso", "Chile", "", 100_000)
        self.d2 = cat.crear_destino(self.admin, "Mendoza", "Argentina", "", 200_000)
        self.paquete = cat.crear_paquete(self.admin, "Ruta del Vino", self.hoy + timedelta(days=30),
                                         self.hoy + timedelta(days=35), 4, 10, [self.d1.idDestino, self.d2.idDestino])

    def tearDown(self):
        self.app.cerrar()
