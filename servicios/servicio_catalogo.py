from dominio import DatoInvalidoError, Destino, PaqueteTuristico
from seguridad.sesion import exigir_admin


class ServicioCatalogo:
    """Casos de uso de destinos y paquetes. Cada método revisa primero la sesión y el rol:
    aunque la interfaz esconda una opción, la regla de acceso se vuelve a validar aquí."""

    def __init__(self, repo_destinos, repo_paquetes):
        self._destinos = repo_destinos
        self._paquetes = repo_paquetes

    # Destinos

    def listar_destinos(self, sesion):
        sesion.usuario()
        return self._destinos.listar()

    def crear_destino(self, sesion, nombre, pais, descripcion, costoBase):
        exigir_admin(sesion)
        return self._destinos.guardar(Destino(None, nombre, pais, descripcion, costoBase))

    def modificar_destino(self, sesion, id_destino, nombre, pais, descripcion, costoBase):
        exigir_admin(sesion)
        destino = self._destinos.obtener_por_id(id_destino)
        destino.actualizar(nombre, pais, descripcion, costoBase)
        self._destinos.actualizar(destino)
        return destino

    def eliminar_destino(self, sesion, id_destino):
        exigir_admin(sesion)
        self._destinos.eliminar(id_destino)

    # Paquetes

    def _obtener_destinos(self, ids_destinos):
        if not ids_destinos:
            raise DatoInvalidoError("Debes seleccionar al menos un destino.")
        return [self._destinos.obtener_por_id(i) for i in ids_destinos]

    def crear_paquete(self, sesion, nombre, fechaInicio, fechaFin, cuposTotales, descuento, ids_destinos):
        exigir_admin(sesion)
        paquete = PaqueteTuristico(None, nombre, fechaInicio, fechaFin, cuposTotales, descuento)
        paquete.reemplazarDestinos(self._obtener_destinos(ids_destinos))
        return self._paquetes.guardar(paquete)

    def modificar_paquete(self, sesion, id_paquete, nombre, fechaInicio, fechaFin, cuposTotales, descuento,
                          ids_destinos):
        exigir_admin(sesion)
        paquete = self._paquetes.obtener_por_id(id_paquete)
        paquete.actualizarDatos(nombre, fechaInicio, fechaFin, cuposTotales, descuento)
        paquete.reemplazarDestinos(self._obtener_destinos(ids_destinos))
        self._paquetes.actualizar(paquete)
        return paquete

    def eliminar_paquete(self, sesion, id_paquete):
        exigir_admin(sesion)
        self._paquetes.eliminar(id_paquete)

    def listar_paquetes(self, sesion):
        exigir_admin(sesion)
        return self._paquetes.listar()

    def consultar_disponibles(self, sesion, hoy=None):
        sesion.usuario()
        return self._paquetes.listar_disponibles(hoy)

    def cotizar(self, sesion, ids_destinos, cantidadPersonas=1):
        """Calcula el costo de un viaje combinando los destinos elegidos (sin guardar nada)."""
        sesion.usuario()
        if isinstance(cantidadPersonas, bool) or not isinstance(cantidadPersonas, int) or cantidadPersonas < 1:
            raise DatoInvalidoError("La cantidad de personas debe ser un entero mayor a 0.")
        destinos = self._obtener_destinos(ids_destinos)
        if len(set(d.idDestino for d in destinos)) != len(destinos):
            raise DatoInvalidoError("Hay destinos repetidos en la cotización.")
        por_persona = sum(d.costoBase for d in destinos)
        return destinos, por_persona, por_persona * cantidadPersonas
