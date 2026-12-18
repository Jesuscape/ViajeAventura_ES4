"""Hash de claves con bcrypt (librería oficial publicada en PyPI: https://pypi.org/project/bcrypt/).
bcrypt agrega una sal aleatoria a cada hash y es lento a propósito (factor de costo),
lo que hace muy caro un ataque de fuerza bruta si alguien llega a robar la base de datos."""
import bcrypt

from dominio.excepciones import DatoInvalidoError


class GestorClaves:
    COSTO = 12                  # 2^12 rondas: ~0,25 s por verificación en un notebook común
    _hash_senuelo = None

    @classmethod
    def hashear(cls, clave):
        datos = cls._a_bytes(clave)
        return bcrypt.hashpw(datos, bcrypt.gensalt(rounds=cls.COSTO)).decode("utf-8")

    @classmethod
    def verificar(cls, clave, hash_guardado):
        try:
            return bcrypt.checkpw(cls._a_bytes(clave), hash_guardado.encode("utf-8"))
        except (ValueError, DatoInvalidoError, AttributeError):
            return False        # hash con formato inválido o clave fuera de rango: nunca da acceso

    @classmethod
    def verificar_senuelo(cls, clave):
        """Se usa cuando el usuario NO existe: gasta el mismo tiempo que una verificación real,
        así un atacante no puede saber por el tiempo de respuesta qué usuarios existen."""
        if cls._hash_senuelo is None:
            cls._hash_senuelo = bcrypt.hashpw(b"senuelo", bcrypt.gensalt(rounds=cls.COSTO))
        try:
            bcrypt.checkpw(cls._a_bytes(clave), cls._hash_senuelo)
        except (ValueError, DatoInvalidoError):
            pass
        return False

    @classmethod
    def necesita_rehash(cls, hash_guardado):
        """True si el hash se creó con un costo menor al actual (se actualiza en el próximo login)."""
        try:
            return int(hash_guardado.split("$")[2]) < cls.COSTO
        except (IndexError, ValueError, AttributeError):
            return True

    @staticmethod
    def _a_bytes(clave):
        if not isinstance(clave, str) or not clave:
            raise DatoInvalidoError("La clave no puede estar vacía.")
        datos = clave.encode("utf-8")
        if len(datos) > 72:     # bcrypt ignora lo que pasa de 72 bytes: se rechaza en vez de truncar
            raise DatoInvalidoError("La clave es demasiado larga.")
        return datos
