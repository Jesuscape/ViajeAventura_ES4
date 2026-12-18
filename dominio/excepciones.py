class ViajesError(Exception):
    """Excepción base de todos los errores propios del sistema Viajes Aventura."""


class DatoInvalidoError(ViajesError, ValueError):
    """Un dato no cumple las reglas del negocio (vacío, negativo, formato incorrecto)."""


class RegistroDuplicadoError(ViajesError):
    """Se intentó guardar un registro que ya existe (usuario, correo, RUT o nombre repetido)."""


class RegistroNoEncontradoError(ViajesError):
    """No existe el registro buscado."""


class RegistroEnUsoError(ViajesError):
    """No se puede eliminar un registro porque otro depende de él (ej: destino dentro de un paquete)."""


class ReservaInvalidaError(ViajesError):
    """La reserva no se puede realizar o cancelar (sin cupos, paquete ya iniciado, etc.)."""


class ErrorBaseDatos(ViajesError):
    """Falla de la base de datos que no corresponde a una regla del negocio."""


class ErrorConexionBD(ErrorBaseDatos):
    """No fue posible abrir la conexión con la base de datos."""


class ErrorSeguridad(ViajesError):
    """Base de los errores de seguridad (autenticación, autorización, cifrado)."""


class CredencialesInvalidasError(ErrorSeguridad):
    """Usuario o clave incorrectos. El mensaje nunca dice cuál de los dos falló."""


class CuentaBloqueadaError(ErrorSeguridad):
    """La cuenta quedó bloqueada temporalmente por demasiados intentos fallidos."""


class AccesoDenegadoError(ErrorSeguridad):
    """El usuario de la sesión no tiene el rol necesario para la operación."""


class SesionExpiradaError(ErrorSeguridad):
    """La sesión venció por inactividad o fue cerrada."""


class ErrorCifrado(ErrorSeguridad):
    """No se pudo cifrar/descifrar un dato (clave incorrecta o dato alterado)."""
