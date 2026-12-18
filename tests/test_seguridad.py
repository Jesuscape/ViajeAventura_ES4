import unittest
from datetime import datetime, timedelta

from dominio import (AccesoDenegadoError, CredencialesInvalidasError, CuentaBloqueadaError, DatoInvalidoError,
                     ErrorCifrado, RegistroDuplicadoError, SesionExpiradaError)
from seguridad import CifradorDatos, GestorClaves
from tests.base import PruebaConSistema


class PruebasGestorClaves(unittest.TestCase):

    def test_hash_distinto_cada_vez_y_verificable(self):
        h1, h2 = GestorClaves.hashear("Viaje#2026"), GestorClaves.hashear("Viaje#2026")
        self.assertNotEqual(h1, h2)                       # sal aleatoria
        self.assertTrue(GestorClaves.verificar("Viaje#2026", h1))
        self.assertFalse(GestorClaves.verificar("viaje#2026", h1))

    def test_hash_corrupto_nunca_da_acceso(self):
        self.assertFalse(GestorClaves.verificar("Viaje#2026", "no-es-un-hash"))

    def test_clave_mayor_a_72_bytes(self):
        with self.assertRaises(DatoInvalidoError):
            GestorClaves.hashear("Á" * 40)               # 80 bytes en UTF-8


class PruebasCifrador(unittest.TestCase):

    def test_cifrar_y_descifrar(self):
        cifrador = CifradorDatos(*CifradorDatos.generar_claves())
        token = cifrador.cifrar("11111111-1")
        self.assertNotIn("11111111", token)
        self.assertEqual(cifrador.descifrar(token), "11111111-1")

    def test_otra_clave_no_puede_descifrar(self):
        token = CifradorDatos(*CifradorDatos.generar_claves()).cifrar("dato")
        with self.assertRaises(ErrorCifrado):
            CifradorDatos(*CifradorDatos.generar_claves()).descifrar(token)


class PruebasAutenticacion(PruebaConSistema):

    def test_login_correcto_devuelve_agente(self):
        sesion = self.app.autenticador.iniciar_sesion("AGENTE.UNO ", "Agente#2026")
        self.assertEqual(sesion.usuario().rol, "AGENTE")

    def test_inyeccion_sql_no_entra(self):
        for usuario, clave in (("agente.uno", "' OR '1'='1"), ("' OR '1'='1' --", "x"), ("admin.test'--", "x")):
            with self.subTest(usuario=usuario), self.assertRaises(CredencialesInvalidasError):
                self.app.autenticador.iniciar_sesion(usuario, clave)

    def test_mismo_mensaje_para_usuario_inexistente_y_clave_mala(self):
        with self.assertRaises(CredencialesInvalidasError) as e1:
            self.app.autenticador.iniciar_sesion("no.existe", "Agente#2026")
        with self.assertRaises(CredencialesInvalidasError) as e2:
            self.app.autenticador.iniciar_sesion("agente.uno", "Otra#1234")
        self.assertEqual(str(e1.exception), str(e2.exception))

    def test_bloqueo_tras_tres_intentos(self):
        auth = self.app.autenticador
        for _ in range(2):
            with self.assertRaises(CredencialesInvalidasError):
                auth.iniciar_sesion("agente.uno", "Mala#1234")
        with self.assertRaises(CuentaBloqueadaError):
            auth.iniciar_sesion("agente.uno", "Mala#1234")
        with self.assertRaises(CuentaBloqueadaError):
            auth.iniciar_sesion("agente.uno", "Agente#2026")          # ni con la clave correcta

    def test_desbloqueo_despues_del_tiempo(self):
        auth = self.app.autenticador
        for _ in range(3):
            with self.assertRaises((CredencialesInvalidasError, CuentaBloqueadaError)):
                auth.iniciar_sesion("agente.uno", "Mala#1234")
        auth._reloj = lambda: datetime.now() + timedelta(minutes=6)
        self.assertTrue(auth.iniciar_sesion("agente.uno", "Agente#2026").activa)

    def test_usuario_duplicado(self):
        with self.assertRaises(RegistroDuplicadoError):
            self.app.autenticador.registrar_agente("agente.uno", "nuevo@test.cl", "Agente#2026", "Agente#2026")

    def test_datos_sensibles_no_quedan_en_texto_plano(self):
        hash_, = self.app.bd.conexion.execute("SELECT clave_hash FROM usuario WHERE nombre_usuario = 'agente.uno'"
                                              ).fetchone()
        rut, telefono = self.app.bd.conexion.execute("SELECT rut_cifrado, telefono_cifrado FROM cliente "
                                                     "WHERE id_cliente = ?", (self.cliente.idCliente,)).fetchone()
        self.assertTrue(hash_.startswith("$2b$"))
        self.assertNotIn("11111111", rut)
        self.assertNotIn("911111111", telefono)

    def test_cambio_de_clave(self):
        self.app.autenticador.cambiar_clave(self.agente, "Agente#2026", "Nueva#2026", "Nueva#2026")
        self.assertTrue(self.app.autenticador.iniciar_sesion("agente.uno", "Nueva#2026").activa)
        with self.assertRaises(CredencialesInvalidasError):
            self.app.autenticador.iniciar_sesion("agente.uno", "Agente#2026")

    def test_clave_no_puede_contener_usuario(self):
        with self.assertRaises(DatoInvalidoError):
            self.app.autenticador.registrar_agente("pedro.p", "p@test.cl", "Pedro.p#2026", "Pedro.p#2026")


class PruebasAutorizacion(PruebaConSistema):

    def test_agente_no_gestiona_catalogo(self):
        with self.assertRaises(AccesoDenegadoError):
            self.app.catalogo.crear_destino(self.agente, "Arica", "Chile", "", 1000)
        with self.assertRaises(AccesoDenegadoError):
            self.app.catalogo.eliminar_paquete(self.agente, self.paquete.idPaquete)

    def test_admin_no_reserva(self):
        with self.assertRaises(AccesoDenegadoError):
            self.app.reservas.reservar(self.admin, self.paquete.idPaquete, self.cliente.idCliente, 1)

    def test_admin_no_registra_clientes(self):
        with self.assertRaises(AccesoDenegadoError):
            self.app.clientes.registrar(self.admin, "Otro", "12345678-5", "+56933333333")

    def test_sesion_cerrada_o_expirada(self):
        self.admin.cerrar()
        with self.assertRaises(SesionExpiradaError):
            self.app.catalogo.listar_paquetes(self.admin)
        with self.assertRaises(SesionExpiradaError):
            self.agente.usuario(datetime.now() + timedelta(minutes=16))


if __name__ == "__main__":
    unittest.main()
