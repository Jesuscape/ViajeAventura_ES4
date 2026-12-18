from datetime import date

from dominio import PaqueteTuristico, RegistroEnUsoError, RegistroNoEncontradoError
from repositorio.base_repo import BaseRepositorio
from repositorio.destino_repo import DestinoRepositorio

_SELECT = ("SELECT id_paquete, nombre, fecha_inicio, fecha_fin, cupos_totales, cupos_disponibles, descuento "
           "FROM paquete ")


class PaqueteRepositorio(BaseRepositorio):
    """CRUD de PaqueteTuristico junto con sus destinos (tabla intermedia paquete_destino)."""

    def _armar(self, fila):
        paquete = PaqueteTuristico(fila[0], fila[1], date.fromisoformat(fila[2]), date.fromisoformat(fila[3]),
                                   fila[4], fila[6], fila[5])
        filas_dest = self._consultar(
            "SELECT d.id_destino, d.nombre, d.pais, d.descripcion, d.costo_base FROM paquete_destino pd "
            "JOIN destino d ON d.id_destino = pd.id_destino WHERE pd.id_paquete = ? ORDER BY pd.orden",
            (paquete.idPaquete,))
        for f in filas_dest:
            paquete.agregarDestino(DestinoRepositorio.fila_a_destino(f))
        return paquete

    @staticmethod
    def _insertar_destinos(conn, paquete):
        conn.executemany("INSERT INTO paquete_destino (id_paquete, id_destino, orden) VALUES (?, ?, ?)",
                         [(paquete.idPaquete, d.idDestino, i) for i, d in enumerate(paquete.destinos, 1)])

    def guardar(self, paquete):
        """Transacción: el paquete y todos sus destinos se guardan juntos o no se guarda nada."""
        def operaciones(conn):
            cursor = conn.execute(
                "INSERT INTO paquete (nombre, fecha_inicio, fecha_fin, cupos_totales, cupos_disponibles, descuento) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (paquete.nombre, paquete.fechaInicio.isoformat(), paquete.fechaFin.isoformat(),
                 paquete.cuposTotales, paquete.cuposDisponibles, paquete.descuento))
            paquete._asignar_id(cursor.lastrowid)
            self._insertar_destinos(conn, paquete)
        self._transaccion(operaciones)
        return paquete

    def obtener_por_id(self, id_paquete):
        filas = self._consultar(_SELECT + "WHERE id_paquete = ?", (id_paquete,))
        if not filas:
            raise RegistroNoEncontradoError(f"No existe un paquete con id {id_paquete}.")
        return self._armar(filas[0])

    def listar(self):
        return [self._armar(f) for f in self._consultar(_SELECT + "ORDER BY fecha_inicio")]

    def listar_disponibles(self, hoy=None):
        hoy = hoy or date.today()
        filas = self._consultar(_SELECT + "WHERE cupos_disponibles > 0 AND fecha_inicio > ? ORDER BY fecha_inicio",
                                (hoy.isoformat(),))
        return [p for p in (self._armar(f) for f in filas) if p.estaDisponible(hoy)]

    def actualizar(self, paquete):
        """Los cupos disponibles se recalculan en la misma sentencia SQL con los valores que hay en la BD
        (nuevo total - ya reservados), así no se pisan reservas hechas mientras se editaba el paquete."""
        def operaciones(conn):
            cursor = conn.execute(
                "UPDATE paquete SET nombre = ?, fecha_inicio = ?, fecha_fin = ?, descuento = ?, "
                "cupos_disponibles = ? - (cupos_totales - cupos_disponibles), cupos_totales = ? "
                "WHERE id_paquete = ?",
                (paquete.nombre, paquete.fechaInicio.isoformat(), paquete.fechaFin.isoformat(), paquete.descuento,
                 paquete.cuposTotales, paquete.cuposTotales, paquete.idPaquete))
            if cursor.rowcount == 0:
                raise RegistroNoEncontradoError(f"No existe un paquete con id {paquete.idPaquete}.")
            conn.execute("DELETE FROM paquete_destino WHERE id_paquete = ?", (paquete.idPaquete,))
            self._insertar_destinos(conn, paquete)
        self._transaccion(operaciones)

    def eliminar(self, id_paquete):
        try:
            cursor = self._ejecutar("DELETE FROM paquete WHERE id_paquete = ?", (id_paquete,))
        except RegistroEnUsoError:
            raise RegistroEnUsoError("No se puede eliminar: el paquete tiene reservas registradas.") from None
        if cursor.rowcount == 0:
            raise RegistroNoEncontradoError(f"No existe un paquete con id {id_paquete}.")
