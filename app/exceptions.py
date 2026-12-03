class BuildError(Exception):
    """Falló la generación de un sitio. `log` trae el final de la salida del comando, si hubo."""

    def __init__(self, message: str, log: str = ""):
        super().__init__(message)
        self.message = message
        self.log = log
