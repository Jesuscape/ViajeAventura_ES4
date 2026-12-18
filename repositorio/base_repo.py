import sqlite3

from dominio.excepciones import ErrorBaseDatos, RegistroDuplicadoError, RegistroEnUsoError


class BaseRepositorio:
    """Lógica común a todos los repositorios: ejecutar SQL parametrizado y traducir errores.
    Los repositorios hijos solo escriben su SQL, siempre con marcadores ? (nunca f-strings)."""

    def __init__(self, bd):
        self._bd = bd

    @staticmethod
    def traducir_error(error):
        """Convierte una excepción cruda de sqlite3 en una excepción del negocio."""
        texto = str(error)
        if isinstance(error, sqlite3.IntegrityError):
            if "UNIQUE" in texto or "PRIMARY KEY" in texto:
                return RegistroDuplicadoError("Ya existe un registro con esos datos (nombre, usuario, correo o RUT).")
            if "FOREIGN KEY" in texto:
                return RegistroEnUsoError("El registro está relacionado con otros datos y no se puede modificar o eliminar.")
            return ErrorBaseDatos(f"Se violó una regla de integridad: {texto}")
        return ErrorBaseDatos(f"Error de base de datos: {texto}")

    def _ejecutar(self, sql, parametros=()):
        conn = self._bd.conexion
        try:
            cursor = conn.execute(sql, parametros)
            conn.commit()
            return cursor
        except sqlite3.Error as error:
            conn.rollback()
            raise self.traducir_error(error) from error

    def _consultar(self, sql, parametros=()):
        try:
            return self._bd.conexion.execute(sql, parametros).fetchall()
        except sqlite3.Error as error:
            raise self.traducir_error(error) from error

    def _transaccion(self, operaciones):
        """Ejecuta varias escrituras como una sola unidad: o se guardan todas o ninguna.
        'operaciones' recibe la conexión y hace los execute; aquí se hace commit o rollback."""
        conn = self._bd.conexion
        try:
            resultado = operaciones(conn)
            conn.commit()
            return resultado
        except sqlite3.Error as error:
            conn.rollback()
            raise self.traducir_error(error) from error
        except Exception:
            conn.rollback()
            raise
