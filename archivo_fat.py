import datetime

class ArchivoFAT:
 
    def __init__(self, nombre, ruta_inicial, owner, permisos):
        self.nombre = nombre
        self.ruta_inicial = ruta_inicial
        self.papelera = False
        self.tamano = 0
        self.fechas = {
            "creacion": self._fecha_actual(),
            "modificacion": None,
            "eliminacion": None
        }
        self.owner = owner
        self.permisos = permisos  
    def _fecha_actual(self):
        return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def marcar_modificado(self):
        self.fechas["modificacion"] = self._fecha_actual()

    def marcar_eliminado(self):
        self.fechas["eliminacion"] = self._fecha_actual()
        self.papelera = True

    def recuperar(self):
        self.papelera = False
        self.fechas["eliminacion"] = None

    def to_dict(self):
        return {
            "nombre": self.nombre,
            "ruta_inicial": self.ruta_inicial,
            "papelera": self.papelera,
            "tamano": self.tamano,
            "fechas": self.fechas,
            "owner": self.owner,
            "permisos": self.permisos
        }

    @staticmethod
    def from_dict(data):
        obj = ArchivoFAT(
            nombre=data["nombre"],
            ruta_inicial=data["ruta_inicial"],
            owner=data["owner"],
            permisos=data["permisos"]
        )
        obj.papelera = data["papelera"]
        obj.tamano = data["tamano"]
        obj.fechas = data["fechas"]
        return obj
