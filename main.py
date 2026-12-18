"""Viajes Aventura - Sistema de gestión de destinos, paquetes turísticos y reservas (consola).
Uso:  python main.py          menú interactivo (base de datos en archivo)
      python main.py --demo   demostración automática (base temporal en memoria)"""
import sys
from pathlib import Path
from datetime import date, datetime, timedelta
from getpass import getpass

from dominio import (AccesoDenegadoError, CredencialesInvalidasError, CuentaBloqueadaError, DatoInvalidoError,
                     RegistroEnUsoError, ReservaInvalidaError, SesionExpiradaError, ViajesError)
from dominio.formato import pesos
from dominio.validaciones import (clave_robusta, correo_valido, nombre_usuario_valido, rut_valido,
                                  telefono_valido)
from seguridad import CifradorDatos, GestorClaves, crear_cifrador
from servicios import SistemaViajes


# Entradas de usuario con validación

def pedir_texto(mensaje, obligatorio=True):
    while True:
        valor = input(mensaje).strip()
        if valor or not obligatorio:
            return valor
        print("  Este dato es obligatorio.")


def pedir_entero(mensaje, minimo=None, maximo=None):
    while True:
        try:
            valor = int(input(mensaje).strip())
        except ValueError:
            print("  Ingresa un número entero válido.")
            continue
        if (minimo is not None and valor < minimo) or (maximo is not None and valor > maximo):
            print(f"  El valor debe estar entre {minimo} y {maximo}.")
            continue
        return valor


def pedir_monto(mensaje):
    while True:
        texto = input(mensaje).strip().replace("$", "").replace(".", "")
        if texto.isdigit() and int(texto) > 0:
            return int(texto)
        print("  Ingresa un monto en pesos, sin decimales (ej: 350000).")


def pedir_fecha(mensaje):
    while True:
        try:
            return datetime.strptime(input(mensaje).strip(), "%d-%m-%Y").date()
        except ValueError:
            print("  Fecha inválida. Usa el formato DD-MM-AAAA (ej: 15-01-2027).")


def pedir_ids(mensaje):
    while True:
        partes = [p.strip() for p in input(mensaje).split(",") if p.strip()]
        if partes and all(p.isdigit() for p in partes):
            return [int(p) for p in partes]
        print("  Ingresa los ids separados por coma (ej: 1,3,4).")


def pedir_validado(mensaje, validador):
    """Pide un dato hasta que la función de validación del dominio lo acepte."""
    while True:
        try:
            return validador(input(mensaje))
        except DatoInvalidoError as error:
            print(f"  {error}")


def pedir_clave_nueva(usuario):
    while True:
        clave = pedir_clave()
        try:
            clave_robusta(clave)
            if usuario in clave.lower():
                raise DatoInvalidoError("La clave no puede contener el nombre de usuario.")
        except DatoInvalidoError as error:
            print(f"  {error}")
            continue
        if pedir_clave("Repite la clave: ") == clave:
            return clave
        print("  Las claves no coinciden. Inténtalo de nuevo.")


def pedir_clave(mensaje="Clave: "):
    # getpass no muestra la clave en pantalla mientras se escribe
    return getpass(mensaje)


def mostrar(lista, vacio):
    if not lista:
        print(vacio)
    for elemento in lista:
        print(" ", elemento)


# Acciones de administrador

def registrar_destino(app, sesion):
    destino = app.catalogo.crear_destino(sesion, pedir_texto("Nombre: "), pedir_texto("País: "),
                                         pedir_texto("Descripción (opcional): ", False),
                                         pedir_monto("Costo base por persona: $"))
    print("Destino registrado:", destino)


def modificar_destino(app, sesion):
    mostrar(app.catalogo.listar_destinos(sesion), "No hay destinos.")
    id_destino = pedir_entero("Id del destino a modificar: ")
    destino = app.catalogo.modificar_destino(sesion, id_destino, pedir_texto("Nuevo nombre: "),
                                             pedir_texto("Nuevo país: "),
                                             pedir_texto("Nueva descripción (opcional): ", False),
                                             pedir_monto("Nuevo costo base: $"))
    print("Destino actualizado:", destino)


def eliminar_destino(app, sesion):
    mostrar(app.catalogo.listar_destinos(sesion), "No hay destinos.")
    id_destino = pedir_entero("Id del destino a eliminar: ")
    if pedir_texto(f"¿Confirmas eliminar el destino {id_destino}? (s/n): ").lower() == "s":
        app.catalogo.eliminar_destino(sesion, id_destino)
        print("Destino eliminado.")
    else:
        print("Operación cancelada.")


def datos_paquete():
    nombre = pedir_texto("Nombre del paquete: ")
    inicio = pedir_fecha("Fecha de inicio (DD-MM-AAAA): ")
    while True:
        # Se revisa altiro para no obligar a escribir todo de nuevo (la clase igual lo vuelve a validar)
        fin = pedir_fecha("Fecha de término (DD-MM-AAAA): ")
        if fin > inicio:
            break
        print("  La fecha de término debe ser posterior a la de inicio.")
    return (nombre, inicio, fin, pedir_entero("Cupos totales: ", 1, 500),
            pedir_entero("Descuento % (0 a 30): ", 0, 30), pedir_ids("Ids de destinos separados por coma: "))


def crear_paquete(app, sesion):
    mostrar(app.catalogo.listar_destinos(sesion), "Primero registra destinos.")
    paquete = app.catalogo.crear_paquete(sesion, *datos_paquete())
    print("Paquete creado:", paquete)


def modificar_paquete(app, sesion):
    mostrar(app.catalogo.listar_paquetes(sesion), "No hay paquetes.")
    id_paquete = pedir_entero("Id del paquete a modificar: ")
    mostrar(app.catalogo.listar_destinos(sesion), "")
    paquete = app.catalogo.modificar_paquete(sesion, id_paquete, *datos_paquete())
    print("Paquete actualizado:", paquete)


def eliminar_paquete(app, sesion):
    mostrar(app.catalogo.listar_paquetes(sesion), "No hay paquetes.")
    id_paquete = pedir_entero("Id del paquete a eliminar: ")
    if pedir_texto(f"¿Confirmas eliminar el paquete {id_paquete}? (s/n): ").lower() == "s":
        app.catalogo.eliminar_paquete(sesion, id_paquete)
        print("Paquete eliminado.")
    else:
        print("Operación cancelada.")


def ver_todas_reservas(app, sesion):
    reservas = app.reservas.listar_todas(sesion)
    if not reservas:
        print("No hay reservas registradas.")
    for r in reservas:
        print(f"  {r} | RUT {r.cliente.rutEnmascarado()}")


def ver_accesos(app, sesion):
    app.catalogo.listar_paquetes(sesion)          # solo para exigir rol de administrador
    for fecha, usuario, resultado in app.usuarios.listar_accesos():
        print(f"  {fecha}  {usuario:<20} {resultado}")


# Acciones de agente de ventas

def ver_disponibles(app, sesion):
    mostrar(app.catalogo.consultar_disponibles(sesion), "No hay paquetes disponibles por ahora.")


def cotizar(app, sesion):
    mostrar(app.catalogo.listar_destinos(sesion), "No hay destinos.")
    destinos, por_persona, total = app.catalogo.cotizar(sesion, pedir_ids("Ids de destinos a combinar: "),
                                                       pedir_entero("Cantidad de personas: ", 1, 10))
    for d in destinos:
        print(f"  {d.nombre:<25} {pesos(d.costoBase):>12}")
    print(f"  {'Por persona':<25} {pesos(por_persona):>12}\n  {'Total':<25} {pesos(total):>12}")


def registrar_cliente_agencia(app, sesion):
    print("\n--- Registro de cliente de la agencia ---")
    nombre = pedir_texto("Nombre completo: ")
    rut = pedir_validado("RUT (ej: 12345678-5): ", rut_valido)
    telefono = pedir_validado("Teléfono (+569XXXXXXXX): ", telefono_valido)
    cliente = app.clientes.registrar(sesion, nombre, rut, telefono)
    print("Cliente registrado:", cliente)


def listar_clientes(app, sesion):
    mostrar(app.clientes.listar(sesion), "Aún no tienes clientes registrados.")


def reservar(app, sesion):
    listar_clientes(app, sesion)
    id_cliente = pedir_entero("Id del cliente: ")
    ver_disponibles(app, sesion)
    reserva = app.reservas.reservar(sesion, pedir_entero("Id del paquete a reservar: "), id_cliente,
                                    pedir_entero("Cantidad de personas (1 a 10): ", 1, 10))
    print("Reserva confirmada:", reserva)


def historial_cliente(app, sesion):
    listar_clientes(app, sesion)
    mostrar(app.reservas.historial(sesion, pedir_entero("Id del cliente: ")), "Este cliente no tiene reservas.")


def cancelar_reserva(app, sesion):
    listar_clientes(app, sesion)
    id_cliente = pedir_entero("Id del cliente: ")
    mostrar(app.reservas.historial(sesion, id_cliente), "Este cliente no tiene reservas.")
    reserva = app.reservas.cancelar(sesion, pedir_entero("Número de reserva a cancelar: "))
    print("Reserva cancelada:", reserva)


def cambiar_clave(app, sesion):
    app.autenticador.cambiar_clave(sesion, pedir_clave("Clave actual: "), pedir_clave("Nueva clave: "),
                                   pedir_clave("Repite la nueva clave: "))
    print("Clave actualizada.")


# Menús

def ejecutar_menu(titulo, opciones, app, sesion):
    while True:
        print(f"\n=== {titulo} ===")
        for clave, (texto, _) in opciones.items():
            print(f"{clave:>2}. {texto}")
        print(" 0. Cerrar sesión")
        eleccion = input("Opción: ").strip()
        if eleccion == "0":
            sesion.cerrar()
            print("Sesión cerrada.")
            return
        if eleccion not in opciones:
            print("Opción no válida.")
            continue
        try:
            opciones[eleccion][1](app, sesion)
        except SesionExpiradaError as error:
            print(error)
            return
        except AccesoDenegadoError as error:
            print(error)
        except ViajesError as error:
            print(f"No se pudo completar la operación: {error}")


MENU_ADMIN = {
    "1": ("Listar destinos", lambda app, s: mostrar(app.catalogo.listar_destinos(s), "No hay destinos.")),
    "2": ("Registrar destino", registrar_destino),
    "3": ("Modificar destino", modificar_destino),
    "4": ("Eliminar destino", eliminar_destino),
    "5": ("Listar paquetes", lambda app, s: mostrar(app.catalogo.listar_paquetes(s), "No hay paquetes.")),
    "6": ("Crear paquete", crear_paquete),
    "7": ("Modificar paquete", modificar_paquete),
    "8": ("Eliminar paquete", eliminar_paquete),
    "9": ("Ver todas las reservas", ver_todas_reservas),
    "10": ("Ver registro de accesos", ver_accesos),
    "11": ("Cambiar mi clave", cambiar_clave),
}

MENU_AGENTE = {
    "1": ("Ver paquetes disponibles", ver_disponibles),
    "2": ("Cotizar viaje combinando destinos", cotizar),
    "3": ("Registrar cliente de la agencia", registrar_cliente_agencia),
    "4": ("Listar mis clientes", listar_clientes),
    "5": ("Reservar paquete para un cliente", reservar),
    "6": ("Historial de reservas de un cliente", historial_cliente),
    "7": ("Cancelar una reserva", cancelar_reserva),
    "8": ("Cambiar mi clave", cambiar_clave),
}


def registrar_agente(app):
    print("\n--- Registro de agente de ventas ---")
    print("La clave debe tener 8 a 64 caracteres, con mayúscula, minúscula, número y símbolo.")
    usuario = pedir_validado("Nombre de usuario: ", nombre_usuario_valido)
    correo = pedir_validado("Correo: ", correo_valido)
    clave = pedir_clave_nueva(usuario)
    # El Autenticador vuelve a validar todo: la interfaz solo adelanta los avisos
    agente = app.autenticador.registrar_agente(usuario, correo, clave, clave)
    print(f"Cuenta creada. Ya puedes iniciar sesión como '{agente.nombreUsuario}'.")


def configurar_primer_admin(app):
    print("\nPrimera ejecución: no existe ningún administrador. Crea la cuenta de administrador.")
    while True:
        try:
            usuario = pedir_validado("Usuario administrador: ", nombre_usuario_valido)
            correo = pedir_validado("Correo: ", correo_valido)
            clave = pedir_clave_nueva(usuario)
            admin = app.autenticador.crear_administrador(usuario, correo, clave, clave)
            print(f"Administrador '{admin.nombreUsuario}' creado.")
            return
        except ViajesError as error:
            print(f"  {error}")


def iniciar_sesion(app):
    sesion = app.autenticador.iniciar_sesion(pedir_texto("Usuario: "), pedir_clave())
    usuario = sesion.usuario()
    print(f"Bienvenido/a, {usuario.descripcion()}")
    if usuario.puedeGestionarCatalogo():
        ejecutar_menu("Viajes Aventura - Administración", MENU_ADMIN, app, sesion)
    else:
        ejecutar_menu("Viajes Aventura - Agentes de ventas", MENU_AGENTE, app, sesion)


def menu():
    try:
        app = SistemaViajes(crear_cifrador())
        print(f"Conexión exitosa a la base de datos (SQLite {app.bd.probar_conexion()}) - archivo {Path(str(app.bd.ruta)).name}")
    except ViajesError as error:
        print(f"No se pudo iniciar el sistema: {error}")
        return
    try:
        if not app.usuarios.existe_administrador():
            configurar_primer_admin(app)
        while True:
            print("\n=== Viajes Aventura ===\n 1. Iniciar sesión\n 2. Registrarme como agente de ventas\n"
                  " 3. Ejecutar demostración automática\n 0. Salir")
            eleccion = input("Opción: ").strip()
            try:
                if eleccion == "1":
                    iniciar_sesion(app)
                elif eleccion == "2":
                    registrar_agente(app)
                elif eleccion == "3":
                    demostracion()
                elif eleccion == "0":
                    break
                else:
                    print("Opción no válida.")
            except (CredencialesInvalidasError, CuentaBloqueadaError) as error:
                print(error)
            except ViajesError as error:
                print(f"No se pudo completar la operación: {error}")
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma finalizado.")
    finally:
        app.cerrar()


# Demostración automática

def titulo(texto):
    print(f"\n>>> {texto}")


def demostracion():
    claves = CifradorDatos.generar_claves()          # claves temporales: la demo no toca el .env
    app = SistemaViajes(CifradorDatos(*claves), ":memory:")
    hoy = date.today()
    try:
        titulo("1. Conexión a la base de datos")
        print(f"Conexión exitosa (SQLite {app.bd.probar_conexion()}), tablas creadas desde datos/schema.sql")

        titulo("2. Registro de agentes con validación de datos")
        auth = app.autenticador
        auth.crear_administrador("admin.viajes", "admin@viajesaventura.cl", "Aventura#2026", "Aventura#2026")
        print("Administrador 'admin.viajes' creado.")
        pruebas = [
            ("Clave débil", lambda: auth.registrar_agente("marcela.s", "marcela@mail.cl", "clave123", "clave123")),
            ("Confirmación distinta", lambda: auth.registrar_agente(
                "marcela.s", "marcela@mail.cl", "Ventas#2026", "Ventas#2027")),
        ]
        for nombre, accion in pruebas:
            try:
                accion()
            except DatoInvalidoError as error:
                print(f"  {nombre}: rechazado -> {error}")
        auth.registrar_agente("marcela.s", "marcela@mail.cl", "Ventas#2026", "Ventas#2026")
        auth.registrar_agente("tomas.v", "tomas@mail.cl", "Ventas#2026", "Ventas#2026")
        print("Agentes 'marcela.s' y 'tomas.v' registrados.")
        agente = auth.iniciar_sesion("marcela.s", "Ventas#2026")

        titulo("3. Clientes de la agencia (RUT validado y único)")
        try:
            app.clientes.registrar(agente, "Camila Rojas", "11111111-2", "+56912345678")
        except DatoInvalidoError as error:
            print(f"  RUT con dígito verificador incorrecto: rechazado -> {error}")
        camila = app.clientes.registrar(agente, "Camila Rojas", "11111111-1", "+56912345678")
        diego = app.clientes.registrar(agente, "Diego Muñoz", "12345678-5", "+56987654321")
        print(f"  Registrados: {camila} | {diego}")
        try:
            app.clientes.registrar(agente, "Otra Persona", "11.111.111-1", "+56911112222")
        except ViajesError as error:
            print(f"  RUT repetido: rechazado -> {error}")

        titulo("4. Qué queda guardado en la base de datos (datos sensibles protegidos)")
        fila = app.bd.conexion.execute("SELECT u.nombre_usuario, u.clave_hash, c.rut_cifrado, c.telefono_cifrado "
                                       "FROM usuario u JOIN cliente c ON c.id_agente = u.id_usuario LIMIT 1").fetchone()
        print(f"  agente:   {fila[0]}\n  clave:    {fila[1]}  (hash bcrypt)\n"
              f"  rut:      {fila[2][:50]}...  (cifrado Fernet)\n  teléfono: {fila[3][:50]}...")

        titulo("5. Autenticación y control de intentos")
        try:
            auth.iniciar_sesion("marcela.s", "' OR '1'='1")
        except CredencialesInvalidasError as error:
            print(f"  Inyección SQL en la clave: {error}")
        try:
            auth.iniciar_sesion("' OR '1'='1' --", "cualquiera")
        except CredencialesInvalidasError as error:
            print(f"  Inyección SQL en el usuario: {error}")
        try:
            auth.iniciar_sesion("no.existe", "Ventas#2026")
        except CredencialesInvalidasError as error:
            print(f"  Usuario inexistente: {error}  (mismo mensaje: no revela qué usuarios existen)")
        for intento in range(1, 4):
            try:
                auth.iniciar_sesion("tomas.v", "ClaveMala#1")
            except (CredencialesInvalidasError, CuentaBloqueadaError) as error:
                print(f"  Intento fallido {intento}: {type(error).__name__} -> {error}")
        try:
            auth.iniciar_sesion("tomas.v", "Ventas#2026")
        except CuentaBloqueadaError as error:
            print(f"  Clave correcta, pero cuenta bloqueada: {error}")
        admin = auth.iniciar_sesion("admin.viajes", "Aventura#2026")
        print(f"  Sesiones iniciadas: {admin.usuario()} | {agente.usuario()}")

        titulo("6. CRUD de destinos (administrador)")
        cat = app.catalogo
        torres = cat.crear_destino(admin, "Torres del Paine", "Chile", "Parque nacional", 450_000)
        atacama = cat.crear_destino(admin, "San Pedro de Atacama", "Chile", "Desierto y geysers", 380_000)
        uyuni = cat.crear_destino(admin, "Salar de Uyuni", "Bolivia", "Salar más grande del mundo", 320_000)
        cusco = cat.crear_destino(admin, "Cusco", "Perú", "Machu Picchu", 520_000)
        mostrar(cat.listar_destinos(admin), "")
        cat.modificar_destino(admin, uyuni.idDestino, "Salar de Uyuni", "Bolivia", "Tour 3 días", 340_000)
        print("  Uyuni actualizado:", app.destinos.obtener_por_id(uyuni.idDestino))
        cat.eliminar_destino(admin, cusco.idDestino)
        print("  Cusco eliminado. Destinos restantes:", len(cat.listar_destinos(admin)))

        titulo("7. Paquetes que combinan destinos y cálculo de costos")
        norte = cat.crear_paquete(admin, "Altiplano Andino", hoy + timedelta(days=40), hoy + timedelta(days=47),
                                  3, 10, [atacama.idDestino, uyuni.idDestino])
        sur = cat.crear_paquete(admin, "Patagonia Express", hoy + timedelta(days=60), hoy + timedelta(days=65),
                                20, 0, [torres.idDestino])
        print(f"  Altiplano: {pesos(norte.costoSinDescuento())} - 10% = {pesos(norte.calcularCosto())} por persona")
        mostrar(cat.consultar_disponibles(agente), "")
        _, por_persona, total = cat.cotizar(agente, [torres.idDestino, atacama.idDestino], 2)
        print(f"  Cotización Torres + Atacama para 2: {pesos(por_persona)} p/p, total {pesos(total)}")
        try:
            cat.eliminar_destino(admin, atacama.idDestino)
        except RegistroEnUsoError as error:
            print(f"  Eliminar Atacama: {error}")

        titulo("8. Reservas que el agente hace para sus clientes (transacción y control de cupos)")
        res = app.reservas
        r1 = res.reservar(agente, norte.idPaquete, camila.idCliente, 2)
        print(f"  {r1}")
        try:
            res.reservar(agente, norte.idPaquete, diego.idCliente, 2)
        except ReservaInvalidaError as error:
            print(f"  Reservar 2 cupos más para Diego: {error}")
        r2 = res.reservar(agente, sur.idPaquete, diego.idCliente, 1)
        print("  Historial de Camila:")
        mostrar(res.historial(agente, camila.idCliente), "")
        res.cancelar(agente, r2.idReserva)
        print(f"  Reserva #{r2.idReserva} cancelada. Cupos Patagonia: "
              f"{app.paquetes.obtener_por_id(sur.idPaquete).cuposDisponibles}/20")

        titulo("9. Control de acceso por rol")
        try:
            cat.crear_destino(agente, "Isla de Pascua", "Chile", "", 900_000)
        except AccesoDenegadoError as error:
            print(f"  Agente intenta crear un destino: {error}")
        try:
            res.reservar(admin, sur.idPaquete, camila.idCliente, 1)
        except AccesoDenegadoError as error:
            print(f"  Administrador intenta reservar: {error}")
        print("  El administrador ve todas las reservas:")
        for r in res.listar_todas(admin):
            print(f"    {r.idReserva} | agente {r.agente.nombreUsuario} | {r.cliente.nombreCompleto} | {r.estado.value}")

        titulo("10. Expiración y cierre de sesión")
        try:
            agente.usuario(datetime.now() + timedelta(minutes=20))
        except SesionExpiradaError as error:
            print(f"  20 minutos sin actividad: {error}")
        admin.cerrar()
        try:
            cat.listar_paquetes(admin)
        except SesionExpiradaError as error:
            print(f"  Usar una sesión cerrada: {error}")

        titulo("11. Bitácora de accesos")
        for fecha, usuario, resultado in app.usuarios.listar_accesos(6):
            print(f"  {fecha}  {usuario:<18} {resultado}")
    except ViajesError as error:
        print(f"Error inesperado del sistema: {error}")
    finally:
        app.cerrar()


if __name__ == "__main__":
    if "--demo" in sys.argv:
        demostracion()
    else:
        menu()
