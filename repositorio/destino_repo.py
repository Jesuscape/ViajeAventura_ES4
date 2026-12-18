from dominio import Destino, RegistroEnUsoError, RegistroNoEncontradoError
from repositorio.base_repo import BaseRepositorio

_SELECT = "SELECT id_destino, nombre, pais, descripcion, costo_base FROM destino "


class DestinoRepositorio(BaseRepositorio):
    """CRUD de Destino."""

    @staticmethod
    def fila_a_destino(fila):
        return Destino(fila[0], fila[1], fila[2], fila[3], fila[4])

    def guardar(self, destino):
        cursor = self._ejecutar("INSERT INTO destino (nombre, pais, descripcion, costo_base) VALUES (?, ?, ?, ?)",
                                (destino.nombre, destino.pais, destino.descripcion, destino.costoBase))
        destino._asignar_id(cursor.lastrowid)
        return destino

    def obtener_por_id(self, id_destino):
        filas = self._consultar(_SELECT + "WHERE id_destino = ?", (id_destino,))
        if not filas:
            raise RegistroNoEncontradoError(f"No existe un destino con id {id_destino}.")
        return self.fila_a_destino(filas[0])

    def listar(self):
        return [self.fila_a_destino(f) for f in self._consultar(_SELECT + "ORDER BY pais, nombre")]

    def actualizar(self, destino):
        cursor = self._ejecutar("UPDATE destino SET nombre = ?, pais = ?, descripcion = ?, costo_base = ? "
                                "WHERE id_destino = ?",
                                (destino.nombre, destino.pais, destino.descripcion, destino.costoBase,
                                 destino.idDestino))
        if cursor.rowcount == 0:
            raise RegistroNoEncontradoError(f"No existe un destino con id {destino.idDestino}.")

    def eliminar(self, id_destino):
        try:
            cursor = self._ejecutar("DELETE FROM destino WHERE id_destino = ?", (id_destino,))
        except RegistroEnUsoError:
            raise RegistroEnUsoError("No se puede eliminar: el destino forma parte de uno o más paquetes. "
                                     "Quítalo primero de esos paquetes.") from None
        if cursor.rowcount == 0:
            raise RegistroNoEncontradoError(f"No existe un destino con id {id_destino}.")
