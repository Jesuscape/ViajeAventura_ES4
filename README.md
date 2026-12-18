# Viajes Aventura - Sistema de Gestión de Destinos, Paquetes y Reservas (ES4 TI3021)

Aplicación de consola en Python con Programación Orientada a Objetos, persistencia en SQLite y acceso seguro
(autenticación con bcrypt, cifrado de datos sensibles con Fernet y control de acceso por rol).

## Integrantes y Roles
Los roles de Scrum se corresponden con los de la unidad (líder, datos, seguridad y calidad):
- **Amanda Hidalgo:** Líder de Proyecto (Scrum Master) y responsable de seguridad (autenticación, bcrypt, cifrado, sesiones) y de persistencia (repositorios).
- **Roberto Gajardo:** Product Owner y responsable de datos (requerimientos, modelado UML/BPMN, clases de dominio y esquema).
- **Jesús Capetillo:** Equipo de desarrollo y responsable de calidad (servicios y menú, pruebas automatizadas y auditoría de seguridad).

## Actores del sistema
- **Administrador:** gestiona destinos y paquetes, y ve todas las reservas.
- **Agente de ventas:** inicia sesión, registra clientes de la agencia, cotiza, reserva paquetes para sus clientes, consulta su historial y cancela sus reservas.
- **Cliente:** pasajero de la agencia. Lo registra un agente de ventas con su nombre, RUT y teléfono (RUT y teléfono cifrados); no inicia sesión.

## Estructura del Proyecto
- `dominio/`: clases del modelo UML (Usuario, AgenteVentas, Administrador, Cliente, Destino, PaqueteTuristico, Reserva), validaciones y excepciones.
- `seguridad/`: hash de claves (bcrypt), cifrado de datos (cryptography/Fernet), sesiones, roles y autenticación.
- `servicios/`: casos de uso del catálogo y de reservas; cada operación valida la sesión y el rol.
- `repositorio/`: conexión y acceso a SQLite (consultas parametrizadas y transacciones).
- `datos/schema.sql`: tablas con llaves primarias, foráneas y restricciones CHECK.
- `tests/`: 44 pruebas automatizadas con `unittest`.
- `docs/`: diagramas (BPMN, casos de uso, clases, modelo relacional), capturas y evidencias de seguridad.
- `main.py`: menú interactivo por consola y modo demostración automática.

## Instrucciones de Ejecución

1. Instalar las librerías (Python 3.10 o superior):
   ```
   pip install -r requirements.txt
   ```
2. Ejecutar la demostración automática (usa una base temporal en memoria y no pide ninguna clave):
   ```
   python main.py --demo
   ```
   ![Demostración](docs/capturas/demostracion_1.png)
3. Usar el sistema con el menú interactivo:
   ```
   python main.py
   ```
   En la primera ejecución se generan las claves de cifrado en `.env` y se pide crear la cuenta de administrador.
   El usuario y la clave los elige quien ejecuta el programa; no hay credenciales predefinidas.
   Los agentes de ventas se registran desde el menú principal (opción 2), también con datos a elección.

   La clave debe cumplir la política de seguridad:
   - entre 8 y 64 caracteres;
   - al menos una mayúscula, una minúscula, un número y un símbolo;
   - no puede contener el nombre de usuario.

   Ejemplo de clave válida: `Aventura#2026`. Si la clave no cumple, el programa indica qué le falta y la pide de nuevo.
   **Importante:** respaldar el archivo `.env`; sin él no se pueden leer los RUT y teléfonos cifrados.
4. Ejecutar las pruebas:
   ```
   python -m unittest -v
   ```

Si `python` no funciona en Windows, probar con `py`.

## Seguridad implementada
- Claves de usuarios con **bcrypt** (costo 12, sal aleatoria) y política de clave robusta.
- **RUT y teléfono cifrados** con Fernet (AES + HMAC) y un índice HMAC para impedir RUT repetidos.
- Mensaje genérico ante error de login, verificación "señuelo" para usuarios inexistentes y **bloqueo de 5 minutos tras 3 intentos**.
- Sesión que expira tras 15 minutos de inactividad y **control de rol en la capa de servicios**.
- Consultas 100% parametrizadas, `PRAGMA foreign_keys = ON` y transacciones con commit/rollback.
- Claves de cifrado fuera del código (`.env` en `.gitignore`) y bitácora de accesos.
- Análisis estático con `bandit` y revisión de dependencias con `pip-audit` sin hallazgos (ver `docs/evidencias/`).
