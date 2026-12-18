def pesos(monto):
    """Formatea un monto en pesos chilenos: 1296000 -> $1.296.000"""
    return "$" + f"{monto:,.0f}".replace(",", ".")
