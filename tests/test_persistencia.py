import unittest
from datetime import timedelta

from dominio import (EstadoReserva, RegistroEnUsoError, RegistroNoEncontradoError, Reserva, ReservaInvalidaError)
from tests.base import PruebaConSistema


class PruebasCrudDestinos(PruebaConSistema):

    def test_crear_leer_actualizar_eliminar(self):
        cat = self.app.catalogo
        nuevo = cat.crear_destino(self.admin, "Pucón", "Chile", "Volcán", 150_000)
        self.assertEqual(self.app.destinos.obtener_por_id(nuevo.idDestino).nombre, "Pucón")
        cat.modificar_destino(self.admin, nuevo.idDestino, "Pucón", "Chile", "Termas", 170_000)
        self.assertEqual(self.app.destinos.obtener_por_id(nuevo.idDestino).costoBase, 170_000)
        cat.eliminar_destino(self.admin, nuevo.idDestino)
        with self.assertRaises(RegistroNoEncontradoError):
            self.app.destinos.obtener_por_id(nuevo.idDestino)

    def test_no_elimina_destino_usado_en_paquete(self):
        with self.assertRaises(RegistroEnUsoError):
            self.app.catalogo.eliminar_destino(self.admin, self.d1.idDestino)


class PruebasCrudPaquetes(PruebaConSistema):

    def test_paquete_se_guarda_con_sus_destinos(self):
        leido = self.app.paquetes.obtener_por_id(self.paquete.idPaquete)
        self.assertEqual([d.nombre for d in leido.destinos], ["Valparaíso", "Mendoza"])
        self.assertEqual(leido.calcularCosto(), 270_000)

    def test_modificar_paquete_conserva_cupos_vendidos(self):
        self.app.reservas.reservar(self.agente, self.paquete.idPaquete, self.cliente.idCliente, 2)
        self.app.catalogo.modificar_paquete(self.admin, self.paquete.idPaquete, "Ruta del Vino", self.hoy +
                                            timedelta(days=30), self.hoy + timedelta(days=36), 10, 5,
                                            [self.d2.idDestino])
        leido = self.app.paquetes.obtener_por_id(self.paquete.idPaquete)
        self.assertEqual((leido.cuposTotales, leido.cuposDisponibles), (10, 8))
        self.assertEqual(len(leido.destinos), 1)

    def test_paquete_con_reservas_no_se_elimina(self):
        self.app.reservas.reservar(self.agente, self.paquete.idPaquete, self.cliente.idCliente, 1)
        with self.assertRaises(RegistroEnUsoError):
            self.app.catalogo.eliminar_paquete(self.admin, self.paquete.idPaquete)

    def test_paquete_pasado_no_aparece_disponible(self):
        disponibles = self.app.catalogo.consultar_disponibles(self.agente, self.hoy + timedelta(days=31))
        self.assertEqual(disponibles, [])


class PruebasClientes(PruebaConSistema):

    def test_cliente_queda_registrado_con_su_agente(self):
        leido = self.app.clientes_repo.obtener_por_id(self.cliente.idCliente)
        self.assertEqual(leido.nombreCompleto, "Ana Soto")
        self.assertEqual(leido.idAgente, self.agente.usuario().idUsuario)
        self.assertEqual(len(self.app.clientes.listar(self.agente)), 1)

    def test_rut_repetido_entre_clientes(self):
        from dominio import RegistroDuplicadoError
        with self.assertRaises(RegistroDuplicadoError):
            self.app.clientes.registrar(self.agente, "Otra Persona", "11.111.111-1", "+56922222222")


class PruebasReservas(PruebaConSistema):

    def test_reserva_queda_en_historial_del_cliente(self):
        reserva = self.app.reservas.reservar(self.agente, self.paquete.idPaquete, self.cliente.idCliente, 2)
        historial = self.app.reservas.historial(self.agente, self.cliente.idCliente)
        self.assertEqual(historial[0].idReserva, reserva.idReserva)
        self.assertEqual(historial[0].montoTotal, 540_000)
        self.assertEqual(historial[0].cliente.nombreCompleto, "Ana Soto")
        self.assertEqual(self.app.paquetes.obtener_por_id(self.paquete.idPaquete).cuposDisponibles, 2)

    def test_no_sobrevende_cupos(self):
        self.app.reservas.reservar(self.agente, self.paquete.idPaquete, self.cliente.idCliente, 3)
        with self.assertRaises(ReservaInvalidaError):
            self.app.reservas.reservar(self.agente, self.paquete.idPaquete, self.cliente.idCliente, 2)
        self.assertEqual(len(self.app.reservas.historial(self.agente, self.cliente.idCliente)), 1)

    def test_rollback_si_falla_la_transaccion(self):
        # Se simula que otro proceso vendió los cupos entre la validación y el guardado
        reserva_ok = self.app.reservas.reservar(self.agente, self.paquete.idPaquete, self.cliente.idCliente, 1)
        self.app.bd.conexion.execute("UPDATE paquete SET cupos_disponibles = 0 WHERE id_paquete = ?",
                                     (self.paquete.idPaquete,))
        self.app.bd.conexion.commit()
        paquete = self.app.paquetes.obtener_por_id(self.paquete.idPaquete)
        paquete._cuposDisponibles = 3                    # el objeto en memoria quedó desactualizado
        with self.assertRaises(ReservaInvalidaError):
            self.app.reservas_repo.registrar(Reserva(None, reserva_ok.agente, reserva_ok.cliente, paquete, 1))
        total = self.app.bd.conexion.execute("SELECT COUNT(*) FROM reserva").fetchone()[0]
        self.assertEqual(total, 1)

    def test_cancelar_devuelve_cupos(self):
        reserva = self.app.reservas.reservar(self.agente, self.paquete.idPaquete, self.cliente.idCliente, 2)
        self.app.reservas.cancelar(self.agente, reserva.idReserva)
        self.assertEqual(self.app.paquetes.obtener_por_id(self.paquete.idPaquete).cuposDisponibles, 4)
        self.assertEqual(self.app.reservas.historial(self.agente, self.cliente.idCliente)[0].estado,
                         EstadoReserva.CANCELADA)

    def test_agente_no_cancela_reserva_ajena(self):
        reserva = self.app.reservas.reservar(self.agente, self.paquete.idPaquete, self.cliente.idCliente, 1)
        auth = self.app.autenticador
        auth.registrar_agente("agente.dos", "dos@test.cl", "Agente#2027", "Agente#2027")
        otro = auth.iniciar_sesion("agente.dos", "Agente#2027")
        with self.assertRaises(RegistroNoEncontradoError):
            self.app.reservas.cancelar(otro, reserva.idReserva)


if __name__ == "__main__":
    unittest.main()
