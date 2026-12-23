class DatabaseUnavailable(Exception):
    """La base de datos falló; main.py la convierte en un 503."""


class InvalidCursor(Exception):
    """El cursor de paginación no es válido; main.py la convierte en un 400."""
