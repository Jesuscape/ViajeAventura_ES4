from datetime import date, datetime

from dominio import AgenteVentas, Administrador, RegistroNoEncontradoError
from repositorio.base_repo import BaseRepositorio


class UsuarioRepositorio(BaseRepositorio):
    """Persistencia de usuarios del sistema (administradores y agentes de ventas)."""

    def _insertar_usuario(self, conn, usuario):
        cursor = conn.execute(
            "INSERT INTO usuario (nombre_usuario, correo, clave_hash, rol, activo, fecha_registro) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (usuario.nombreUsuario, usuario.correo, usuario.claveHash, usuario.rol, int(usuario.activo),
             usuario.fechaRegistro.isoformat()))
        usuario._asignar_id(cursor.lastrowid)

    def guardar_agente(self, agente):
        self._transaccion(lambda conn: self._insertar_usuario(conn, agente))
        return agente

    def guardar_administrador(self, admin):
        self._transaccion(lambda conn: self._insertar_usuario(conn, admin))
        return admin

    def existe_administrador(self):
        return bool(self._consultar("SELECT 1 FROM usuario WHERE rol = 'ADMIN' AND activo = 1 LIMIT 1"))

    def obtener_por_id(self, id_usuario):
        """Fábrica polimórfica: según el rol devuelve un Administrador o un AgenteVentas."""
        filas = self._consultar(
            "SELECT id_usuario, nombre_usuario, correo, clave_hash, rol, activo, fecha_registro "
            "FROM usuario WHERE id_usuario = ?", (id_usuario,))
        if not filas:
            raise RegistroNoEncontradoError(f"No existe el usuario con id {id_usuario}.")
        f = filas[0]
        registro = date.fromisoformat(f[6])
        if f[4] == "ADMIN":
            return Administrador(f[0], f[1], f[2], f[3], bool(f[5]), registro)
        return AgenteVentas(f[0], f[1], f[2], f[3], bool(f[5]), registro)

    def obtener_datos_acceso(self, nombre_usuario):
        """Solo lo necesario para autenticar: (id, hash, activo, intentos, bloqueado_hasta) o None."""
        filas = self._consultar("SELECT id_usuario, clave_hash, activo, intentos_fallidos, bloqueado_hasta "
                                "FROM usuario WHERE nombre_usuario = ?", (nombre_usuario,))
        if not filas:
            return None
        id_u, clave_hash, activo, intentos, bloqueo = filas[0]
        return id_u, clave_hash, bool(activo), intentos, datetime.fromisoformat(bloqueo) if bloqueo else None

    def registrar_intento_fallido(self, id_usuario):
        self._ejecutar("UPDATE usuario SET intentos_fallidos = intentos_fallidos + 1 WHERE id_usuario = ?",
                       (id_usuario,))
        return self._consultar("SELECT intentos_fallidos FROM usuario WHERE id_usuario = ?", (id_usuario,))[0][0]

    def bloquear(self, id_usuario, hasta):
        self._ejecutar("UPDATE usuario SET bloqueado_hasta = ?, intentos_fallidos = 0 WHERE id_usuario = ?",
                       (hasta.isoformat(timespec="seconds"), id_usuario))

    def reiniciar_intentos(self, id_usuario):
        self._ejecutar("UPDATE usuario SET intentos_fallidos = 0, bloqueado_hasta = NULL WHERE id_usuario = ?",
                       (id_usuario,))

    def actualizar_hash(self, id_usuario, nuevo_hash):
        self._ejecutar("UPDATE usuario SET clave_hash = ? WHERE id_usuario = ?", (nuevo_hash, id_usuario))

    def registrar_acceso(self, nombre_usuario, resultado):
        self._ejecutar("INSERT INTO registro_acceso (nombre_usuario, fecha_hora, resultado) VALUES (?, ?, ?)",
                       (nombre_usuario or "(vacío)", datetime.now().isoformat(timespec="seconds"), resultado))

    def listar_accesos(self, limite=20):
        return self._consultar("SELECT fecha_hora, nombre_usuario, resultado FROM registro_acceso "
                               "ORDER BY id_registro DESC LIMIT ?", (limite,))
