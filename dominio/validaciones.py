"""Validaciones compartidas por las clases del dominio y por el registro de usuarios."""
import re
from datetime import date

from dominio.excepciones import DatoInvalidoError

_PATRON_USUARIO = re.compile(r"^[a-z0-9_.]{4,20}$")
_PATRON_CORREO = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
_PATRON_TELEFONO = re.compile(r"^\+569\d{8}$")


def texto_no_vacio(valor, campo, maximo=100):
    if not isinstance(valor, str) or not valor.strip():
        raise DatoInvalidoError(f"{campo} no puede estar vacío.")
    valor = valor.strip()
    if len(valor) > maximo:
        raise DatoInvalidoError(f"{campo} no puede superar los {maximo} caracteres.")
    return valor


def entero_positivo(valor, campo):
    if isinstance(valor, bool) or not isinstance(valor, int) or valor <= 0:
        raise DatoInvalidoError(f"{campo} debe ser un número entero mayor a 0.")
    return valor


def entero_en_rango(valor, campo, minimo, maximo):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not minimo <= valor <= maximo:
        raise DatoInvalidoError(f"{campo} debe estar entre {minimo} y {maximo}.")
    return valor


def fecha_valida(valor, campo):
    if not isinstance(valor, date):
        raise DatoInvalidoError(f"{campo} debe ser una fecha.")
    return valor


def correo_valido(valor):
    valor = texto_no_vacio(valor, "El correo", 120).lower()
    if not _PATRON_CORREO.match(valor):
        raise DatoInvalidoError("El correo no tiene un formato válido (ej: nombre@dominio.cl).")
    return valor


def nombre_usuario_valido(valor):
    valor = texto_no_vacio(valor, "El nombre de usuario", 20).lower()
    if not _PATRON_USUARIO.match(valor):
        raise DatoInvalidoError("El usuario debe tener entre 4 y 20 caracteres: letras minúsculas, "
                                "números, punto o guion bajo.")
    return valor


def telefono_valido(valor):
    valor = texto_no_vacio(valor, "El teléfono", 20).replace(" ", "")
    if not _PATRON_TELEFONO.match(valor):
        raise DatoInvalidoError("El teléfono debe tener el formato +569XXXXXXXX.")
    return valor


def rut_valido(valor):
    """Valida un RUT chileno con su dígito verificador (módulo 11) y lo deja como 12345678-9."""
    valor = texto_no_vacio(valor, "El RUT", 12).upper().replace(".", "").replace(" ", "")
    if "-" not in valor:
        raise DatoInvalidoError("El RUT debe incluir guion y dígito verificador (ej: 12345678-5).")
    cuerpo, dv = valor.split("-", 1)
    if not cuerpo.isdigit() or not 6 <= len(cuerpo) <= 8 or len(dv) != 1:
        raise DatoInvalidoError("El RUT no tiene un formato válido.")
    suma, factor = 0, 2
    for digito in reversed(cuerpo):
        suma += int(digito) * factor
        factor = 2 if factor == 7 else factor + 1
    resto = 11 - suma % 11
    esperado = {11: "0", 10: "K"}.get(resto, str(resto))
    if dv != esperado:
        raise DatoInvalidoError("El dígito verificador del RUT no es correcto.")
    return f"{cuerpo}-{dv}"


def clave_robusta(valor):
    """Política de claves: 8 a 64 caracteres, con mayúscula, minúscula, número y símbolo.
    El máximo de 64 evita el límite de 72 bytes de bcrypt (los caracteres con tilde ocupan 2 bytes)."""
    if not isinstance(valor, str) or not 8 <= len(valor) <= 64:
        raise DatoInvalidoError("La clave debe tener entre 8 y 64 caracteres.")
    faltantes = []
    if not re.search(r"[A-Z]", valor):
        faltantes.append("una mayúscula")
    if not re.search(r"[a-z]", valor):
        faltantes.append("una minúscula")
    if not re.search(r"\d", valor):
        faltantes.append("un número")
    if not re.search(r"[^A-Za-z0-9]", valor):
        faltantes.append("un símbolo")
    if faltantes:
        texto = faltantes[0] if len(faltantes) == 1 else ", ".join(faltantes[:-1]) + " y " + faltantes[-1]
        raise DatoInvalidoError(f"La clave debe incluir {texto}.")
    return valor
