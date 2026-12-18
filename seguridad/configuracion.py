"""Lectura de la configuración desde el archivo .env con python-dotenv (https://pypi.org/project/python-dotenv/).
Las claves de cifrado NUNCA se escriben en el código: viven en .env, que está en .gitignore."""
import os
from pathlib import Path

from dotenv import load_dotenv, set_key

from seguridad.cifrador_datos import CifradorDatos

RAIZ = Path(__file__).resolve().parent.parent
RUTA_ENV = RAIZ / ".env"


def cargar_configuracion():
    load_dotenv(RUTA_ENV)       # una variable ya definida en el sistema tiene prioridad sobre el archivo


def crear_cifrador():
    """Devuelve el CifradorDatos con las claves del .env. Si es la primera ejecución y no existen,
    las genera y las agrega al .env (avisando al usuario que debe respaldar ese archivo)."""
    cargar_configuracion()
    clave_cifrado = os.environ.get("VIAJES_CLAVE_CIFRADO")
    clave_indice = os.environ.get("VIAJES_CLAVE_INDICE")
    if not clave_cifrado or not clave_indice:
        clave_cifrado, clave_indice = CifradorDatos.generar_claves()
        RUTA_ENV.touch(exist_ok=True)
        set_key(RUTA_ENV, "VIAJES_CLAVE_CIFRADO", clave_cifrado, quote_mode="never")   # reemplaza o agrega la línea
        set_key(RUTA_ENV, "VIAJES_CLAVE_INDICE", clave_indice, quote_mode="never")
        try:
            os.chmod(RUTA_ENV, 0o600)   # solo el dueño puede leerlo (en Windows no tiene efecto)
        except OSError:
            pass
        os.environ["VIAJES_CLAVE_CIFRADO"], os.environ["VIAJES_CLAVE_INDICE"] = clave_cifrado, clave_indice
        print("Se generaron las claves de cifrado en el archivo .env. Respáldalo: sin él no se pueden "
              "leer los datos cifrados de los clientes.")
    return CifradorDatos(clave_cifrado, clave_indice)
