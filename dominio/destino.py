from dominio.formato import pesos
from dominio.validaciones import entero_positivo, texto_no_vacio


class Destino:
    """Destino turístico con su costo base por persona (en pesos chilenos)."""

    def __init__(self, idDestino, nombre, pais, descripcion, costoBase):
        self.__idDestino = idDestino
        self._nombre = texto_no_vacio(nombre, "El nombre del destino", 60)
        self._pais = texto_no_vacio(pais, "El país", 40)
        self._descripcion = (descripcion or "").strip()[:200]
        self._costoBase = entero_positivo(costoBase, "El costo base")

    @property
    def idDestino(self):
        return self.__idDestino

    def _asignar_id(self, nuevo_id):
        if self.__idDestino is None:
            self.__idDestino = nuevo_id

    @property
    def nombre(self):
        return self._nombre

    @property
    def pais(self):
        return self._pais

    @property
    def descripcion(self):
        return self._descripcion

    @property
    def costoBase(self):
        return self._costoBase

    def actualizar(self, nombre, pais, descripcion, costoBase):
        # Se valida todo antes de modificar: si un dato falla, el objeto queda como estaba
        nombre = texto_no_vacio(nombre, "El nombre del destino", 60)
        pais = texto_no_vacio(pais, "El país", 40)
        costoBase = entero_positivo(costoBase, "El costo base")
        self._nombre, self._pais, self._costoBase = nombre, pais, costoBase
        self._descripcion = (descripcion or "").strip()[:200]

    def __eq__(self, otro):
        return isinstance(otro, Destino) and self.idDestino is not None and self.idDestino == otro.idDestino

    def __hash__(self):
        return hash(("Destino", self.idDestino))

    def __str__(self):
        return f"[{self.idDestino}] {self._nombre}, {self._pais} - {pesos(self._costoBase)} por persona"
