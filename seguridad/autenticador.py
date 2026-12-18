from datetime import datetime, timedelta

from dominio import (AgenteVentas, Administrador, CredencialesInvalidasError, CuentaBloqueadaError,
                     DatoInvalidoError)
from dominio.validaciones import clave_robusta, nombre_usuario_valido
from seguridad.gestor_claves import GestorClaves
from seguridad.sesion import Sesion


class Autenticador:
    """Registro de agentes y administradores, inicio de sesión y cambio de clave.
    Reglas: clave robusta, hash bcrypt, mensaje genérico ante error y bloqueo tras 3 intentos fallidos."""

    MAX_INTENTOS = 3
    MINUTOS_BLOQUEO = 5
    MENSAJE_GENERICO = "Usuario o clave incorrectos."

    def __init__(self, repo_usuarios, reloj=datetime.now):
        self._repo = repo_usuarios
        self._reloj = reloj

    @staticmethod
    def _validar_clave_nueva(nombre_usuario, clave, confirmacion):
        if clave != confirmacion:
            raise DatoInvalidoError("La clave y su confirmación no coinciden.")
        clave_robusta(clave)
        if nombre_usuario.lower() in clave.lower():
            raise DatoInvalidoError("La clave no puede contener el nombre de usuario.")

    def registrar_agente(self, nombreUsuario, correo, clave, confirmacion):
        nombreUsuario = nombre_usuario_valido(nombreUsuario)
        self._validar_clave_nueva(nombreUsuario, clave, confirmacion)
        agente = AgenteVentas(None, nombreUsuario, correo, GestorClaves.hashear(clave))
        self._repo.guardar_agente(agente)
        return agente

    def crear_administrador(self, nombreUsuario, correo, clave, confirmacion):
        nombreUsuario = nombre_usuario_valido(nombreUsuario)
        self._validar_clave_nueva(nombreUsuario, clave, confirmacion)
        admin = Administrador(None, nombreUsuario, correo, GestorClaves.hashear(clave))
        self._repo.guardar_administrador(admin)
        return admin

    def iniciar_sesion(self, nombreUsuario, clave):
        ahora = self._reloj()
        nombre = (nombreUsuario or "").strip().lower()[:20]
        datos = self._repo.obtener_datos_acceso(nombre)

        if datos is None:
            GestorClaves.verificar_senuelo(clave or "x")
            self._repo.registrar_acceso(nombre, "FALLIDO")
            raise CredencialesInvalidasError(self.MENSAJE_GENERICO)

        id_usuario, clave_hash, activo, intentos, bloqueado_hasta = datos
        if bloqueado_hasta and ahora < bloqueado_hasta:
            self._repo.registrar_acceso(nombre, "BLOQUEADO")
            minutos = int((bloqueado_hasta - ahora).total_seconds() // 60) + 1
            raise CuentaBloqueadaError(f"Cuenta bloqueada por intentos fallidos. Intenta en {minutos} minuto(s).")

        if not activo or not GestorClaves.verificar(clave or "", clave_hash):
            intentos = self._repo.registrar_intento_fallido(id_usuario)
            if intentos >= self.MAX_INTENTOS:
                self._repo.bloquear(id_usuario, ahora + timedelta(minutes=self.MINUTOS_BLOQUEO))
                self._repo.registrar_acceso(nombre, "BLOQUEADO")
                raise CuentaBloqueadaError(f"Se superaron los {self.MAX_INTENTOS} intentos. "
                                           f"Cuenta bloqueada por {self.MINUTOS_BLOQUEO} minutos.")
            self._repo.registrar_acceso(nombre, "FALLIDO")
            raise CredencialesInvalidasError(self.MENSAJE_GENERICO)

        self._repo.reiniciar_intentos(id_usuario)
        if GestorClaves.necesita_rehash(clave_hash):
            self._repo.actualizar_hash(id_usuario, GestorClaves.hashear(clave))
        self._repo.registrar_acceso(nombre, "EXITOSO")
        return Sesion(self._repo.obtener_por_id(id_usuario), ahora)

    def cambiar_clave(self, sesion, actual, nueva, confirmacion):
        usuario = sesion.usuario()
        if not GestorClaves.verificar(actual, usuario.claveHash):
            raise CredencialesInvalidasError("La clave actual no es correcta.")
        if actual == nueva:
            raise DatoInvalidoError("La nueva clave debe ser distinta de la actual.")
        self._validar_clave_nueva(usuario.nombreUsuario, nueva, confirmacion)
        nuevo_hash = GestorClaves.hashear(nueva)
        self._repo.actualizar_hash(usuario.idUsuario, nuevo_hash)
        usuario._reemplazar_hash(nuevo_hash)
