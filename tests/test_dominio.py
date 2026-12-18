import unittest
from datetime import date, timedelta

from dominio import (AgenteVentas, Cliente, DatoInvalidoError, Destino, PaqueteTuristico, Reserva,
                     ReservaInvalidaError)
from dominio.validaciones import clave_robusta, rut_valido


class PruebasValidaciones(unittest.TestCase):

    def test_rut_valido_y_normalizado(self):
        self.assertEqual(rut_valido("12.345.678-5"), "12345678-5")
        self.assertEqual(rut_valido("10000013-k"), "10000013-K")

    def test_rut_con_digito_incorrecto(self):
        with self.assertRaises(DatoInvalidoError):
            rut_valido("12345678-9")

    def test_clave_debil_rechazada(self):
        for clave in ("corta1!", "sinmayuscula1!", "SINMINUSCULA1!", "SinNumero!!", "SinSimbolo12"):
            with self.subTest(clave=clave), self.assertRaises(DatoInvalidoError):
                clave_robusta(clave)

    def test_clave_robusta_aceptada(self):
        self.assertEqual(clave_robusta("Viaje#2026"), "Viaje#2026")


class PruebasPaquete(unittest.TestCase):

    def setUp(self):
        self.hoy = date(2026, 10, 22)
        self.paquete = PaqueteTuristico(1, "Norte", date(2026, 12, 1), date(2026, 12, 6), 5, 10)
        self.paquete.agregarDestino(Destino(1, "Atacama", "Chile", "", 300_000))
        self.paquete.agregarDestino(Destino(2, "Uyuni", "Bolivia", "", 200_000))

    def test_calculo_de_costo_con_descuento(self):
        self.assertEqual(self.paquete.costoSinDescuento(), 500_000)
        self.assertEqual(self.paquete.calcularCosto(), 450_000)

    def test_fechas_invertidas(self):
        with self.assertRaises(DatoInvalidoError):
            PaqueteTuristico(None, "Malo", date(2026, 12, 6), date(2026, 12, 1), 5)

    def test_descuento_fuera_de_rango(self):
        with self.assertRaises(DatoInvalidoError):
            PaqueteTuristico(None, "Malo", date(2026, 12, 1), date(2026, 12, 6), 5, 50)

    def test_destino_repetido(self):
        with self.assertRaises(DatoInvalidoError):
            self.paquete.agregarDestino(Destino(1, "Atacama", "Chile", "", 300_000))

    def test_no_se_pueden_bajar_cupos_bajo_lo_reservado(self):
        self.paquete.descontarCupos(4)
        with self.assertRaises(DatoInvalidoError):
            self.paquete.actualizarDatos("Norte", date(2026, 12, 1), date(2026, 12, 6), 3, 10)

    def test_disponibilidad(self):
        self.assertTrue(self.paquete.estaDisponible(self.hoy))
        self.assertFalse(self.paquete.estaDisponible(date(2026, 12, 1)))   # el día que parte ya no se vende


class PruebasReserva(unittest.TestCase):

    def setUp(self):
        self.hoy = date(2026, 10, 22)
        self.agente = AgenteVentas(1, "agente.test", "agente@test.cl", "$2b$04$hash")
        self.cliente = Cliente(1, "Ana Soto", "11111111-1", "+56911111111", 1)
        self.paquete = PaqueteTuristico(1, "Sur", self.hoy + timedelta(days=10), self.hoy + timedelta(days=15), 3)
        self.paquete.agregarDestino(Destino(1, "Chiloé", "Chile", "", 150_000))

    def test_monto_y_cupos(self):
        reserva = Reserva.crear(self.agente, self.cliente, self.paquete, 2, self.hoy)
        self.assertEqual(reserva.montoTotal, 300_000)
        self.assertEqual(self.paquete.cuposDisponibles, 1)

    def test_sin_cupos(self):
        with self.assertRaises(ReservaInvalidaError):
            Reserva.crear(self.agente, self.cliente, self.paquete, 4, self.hoy)

    def test_cancelar_libera_cupos_y_no_se_cancela_dos_veces(self):
        reserva = Reserva.crear(self.agente, self.cliente, self.paquete, 2, self.hoy)
        reserva.cancelar(self.hoy)
        self.assertEqual(self.paquete.cuposDisponibles, 3)
        with self.assertRaises(ReservaInvalidaError):
            reserva.cancelar(self.hoy)


if __name__ == "__main__":
    unittest.main()
