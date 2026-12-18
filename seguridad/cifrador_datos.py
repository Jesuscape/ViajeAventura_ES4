"""Cifrado de datos sensibles de clientes (RUT y teléfono) con Fernet, de la librería oficial
cryptography (https://pypi.org/project/cryptography/). Fernet usa AES-128 en modo CBC + HMAC-SHA256,
por lo que además de ocultar el dato detecta si alguien lo modificó en la base de datos."""
import hashlib
import hmac
import secrets

from cryptography.fernet import Fernet, InvalidToken

from dominio.excepciones import ErrorCifrado


class CifradorDatos:

    def __init__(self, clave_cifrado, clave_indice):
        try:
            self.__fernet = Fernet(clave_cifrado)
        except (ValueError, TypeError) as error:
            raise ErrorCifrado("La clave de cifrado (VIAJES_CLAVE_CIFRADO) no es válida.") from error
        if not clave_indice or len(clave_indice) < 32:
            raise ErrorCifrado("La clave de índice (VIAJES_CLAVE_INDICE) no es válida.")
        self.__clave_indice = clave_indice.encode("utf-8")

    def cifrar(self, texto):
        return self.__fernet.encrypt(texto.encode("utf-8")).decode("ascii")

    def descifrar(self, token):
        try:
            return self.__fernet.decrypt(token.encode("ascii")).decode("utf-8")
        except (InvalidToken, AttributeError, ValueError) as error:
            raise ErrorCifrado("No se pudo descifrar un dato: la clave no corresponde o el dato fue alterado.") from error

    def indice(self, texto):
        """Huella HMAC-SHA256 del dato. Fernet da un resultado distinto cada vez que cifra,
        así que para verificar que un RUT no se repita se compara esta huella (no el RUT)."""
        return hmac.new(self.__clave_indice, texto.encode("utf-8"), hashlib.sha256).hexdigest()

    @staticmethod
    def generar_claves():
        return Fernet.generate_key().decode("ascii"), secrets.token_hex(32)
