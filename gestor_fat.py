import os, json, datetime, uuid
from archivo_fat import ArchivoFAT

DATA_DIR = "data"
BLOQUES_DIR = os.path.join(DATA_DIR, "bloques")
FAT_FILE = os.path.join(DATA_DIR, "fat_table.json")

os.makedirs(BLOQUES_DIR, exist_ok=True)
if not os.path.exists(FAT_FILE):
    with open(FAT_FILE, "w", encoding="utf-8") as f:
        json.dump({}, f, indent=4)


class GestorFAT:
    ARCHIVO_FAT="tabla_fat.json"
    def __init__(self):
        self.tabla_fat = self.cargar_tabla_fat()

    def guardar_tabla_fat(self):
        with open(self.ARCHIVO_FAT, "w", encoding="utf-8") as f:
            json.dump(self.tabla_fat, f, indent=4, ensure_ascii=False)

    def cargar_tabla_fat(self):
        if os.path.exists(self.ARCHIVO_FAT):
            with open(self.ARCHIVO_FAT, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def _crear_bloque(self, datos, siguiente=None, eof=False):
        bloque_id = str(uuid.uuid4())
        bloque_path = os.path.join(BLOQUES_DIR, f"{bloque_id}.json")
        bloque_data = {
            "datos": datos,
            "siguiente": siguiente,
            "eof": eof
        }
        with open(bloque_path, "w", encoding="utf-8") as f:
            json.dump(bloque_data, f, indent=4, ensure_ascii=False)
        return bloque_path

    def _leer_bloque(self, ruta):
        with open(ruta, "r", encoding="utf-8") as f:
            return json.load(f)

    def _borrar_bloques(self, ruta_inicial):
        actual = ruta_inicial
        while actual:
            with open(actual, "r", encoding="utf-8") as f:
                data = json.load(f)
            siguiente = data.get("siguiente")
            os.remove(actual)
            actual = siguiente if not data.get("eof") else None

    def crear_archivo(self, nombre, contenido, owner, permisos):
        bloques = [contenido[i:i+20] for i in range(0, len(contenido), 20)]

        ruta_inicial = None
        ruta_anterior = None
        for i, datos in enumerate(bloques):
            eof = (i == len(bloques) - 1)
            bloque_path = self._crear_bloque(datos, None, eof)
            if i == 0:
                ruta_inicial = bloque_path
            else:
                with open(ruta_anterior, "r+", encoding="utf-8") as f:
                    bloque_prev = json.load(f)
                    bloque_prev["siguiente"] = bloque_path
                    f.seek(0)
                    json.dump(bloque_prev, f, indent=4, ensure_ascii=False)
                    f.truncate()
            ruta_anterior = bloque_path

        archivo = ArchivoFAT(nombre, ruta_inicial, owner, permisos)
        archivo.tamano = len(contenido)
        self.tabla_fat[nombre] = archivo.to_dict()
        self.guardar_tabla_fat()
        print(f"Archivo '{nombre}' creado correctamente.")

    def abrir_archivo(self, nombre):
        if nombre not in self.tabla_fat:
            print("Archivo no encontrado.")
            return
        archivo_data = self.tabla_fat[nombre]
        archivo = ArchivoFAT.from_dict(archivo_data)
        if archivo.papelera:
            print("El archivo está en la papelera.")
            return
        contenido = ""
        actual = archivo.ruta_inicial
        while actual:
            bloque = self._leer_bloque(actual)
            contenido += bloque["datos"]
            actual = bloque["siguiente"] if not bloque["eof"] else None
        print(f"\n--- {nombre} ---\n{contenido}\n")
        return contenido

    def eliminar_archivo(self, nombre):
        if nombre in self.tabla_fat:
            self.tabla_fat[nombre]["papelera"] = True
            self.tabla_fat[nombre]["fechas"]["eliminacion"] = self._fecha_actual()
            self.guardar_tabla_fat()
            print(f"Archivo '{nombre}' movido a papelera.")
        else:
            print("Archivo no encontrado.")

    def recuperar_archivo(self, nombre):
        if nombre in self.tabla_fat and self.tabla_fat[nombre]["papelera"]:
            self.tabla_fat[nombre]["papelera"] = False
            self.tabla_fat[nombre]["fechas"]["eliminacion"] = None
            self.guardar_tabla_fat()
            print(f"Archivo '{nombre}' recuperado.")
        else:
            print("Archivo no encontrado o no está en la papelera.")

    def modificar_archivo(self, nombre, nuevo_contenido):
        if nombre not in self.tabla_fat:
            print("Archivo no encontrado.")
            return
        archivo_data = self.tabla_fat[nombre]
        archivo = ArchivoFAT.from_dict(archivo_data)

        self._borrar_bloques(archivo.ruta_inicial)

        bloques = [nuevo_contenido[i:i+20] for i in range(0, len(nuevo_contenido), 20)]
        ruta_inicial = None
        ruta_anterior = None
        for i, datos in enumerate(bloques):
            eof = (i == len(bloques) - 1)
            bloque_path = self._crear_bloque(datos, None, eof)
            if i == 0:
                ruta_inicial = bloque_path
            else:
                with open(ruta_anterior, "r+", encoding="utf-8") as f:
                    bloque_prev = json.load(f)
                    bloque_prev["siguiente"] = bloque_path
                    f.seek(0)
                    json.dump(bloque_prev, f, indent=4, ensure_ascii=False)
                    f.truncate()
            ruta_anterior = bloque_path

        archivo.ruta_inicial = ruta_inicial
        archivo.tamano = len(nuevo_contenido)
        archivo.marcar_modificado()
        self.tabla_fat[nombre] = archivo.to_dict()
        self.guardar_tabla_fat()
        print(f"Archivo '{nombre}' modificado correctamente.")

    def _fecha_actual(self):
        return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
