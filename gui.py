import sys, json, os
from PyQt6.QtWidgets import (
    QApplication, QWidget, QMainWindow, QDialog, QPushButton,
    QLabel, QLineEdit, QVBoxLayout, QMessageBox, QTextEdit
)
from PyQt6.QtGui import QAction
from PyQt6.QtCore import Qt
from gestor_fat import GestorFAT

USUARIOS_FILE = "usuarios.json"

def cargar_usuarios():
    if not os.path.exists(USUARIOS_FILE):
        usuarios_default = {
            "admin": {"password": "1234", "rol": "admin"},
            "usuario": {"password": "abcd", "rol": "user"},
        }
        guardar_usuarios(usuarios_default)
        return usuarios_default
    try:
        with open(USUARIOS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error al cargar usuarios: {e}")
        return {}

def guardar_usuarios(usuarios):
    with open(USUARIOS_FILE, "w", encoding="utf-8") as f:
        json.dump(usuarios, f, indent=4, ensure_ascii=False)

class LoginWindow(QDialog):
    def __init__(self, usuarios):
        super().__init__()
        self.usuarios = usuarios
        self.usuario_actual = None
        self.setWindowTitle("Inicio de sesión")
        self.setFixedSize(320, 220)

        layout = QVBoxLayout()
        self.user_label = QLabel("Usuario:")
        self.user_input = QLineEdit()
        self.pass_label = QLabel("Contraseña:")
        self.pass_input = QLineEdit()
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.login_btn = QPushButton("Iniciar sesión")
        self.login_btn.clicked.connect(self.verificar_login)

        layout.addWidget(self.user_label)
        layout.addWidget(self.user_input)
        layout.addWidget(self.pass_label)
        layout.addWidget(self.pass_input)
        layout.addWidget(self.login_btn)
        self.setLayout(layout)

    def verificar_login(self):
        usuario = self.user_input.text().strip()
        contrasena = self.pass_input.text().strip()

        if usuario in self.usuarios and self.usuarios[usuario]["password"] == contrasena:
            self.usuario_actual = {"nombre": usuario, "rol": self.usuarios[usuario]["rol"]}
            self.accept()
        else:
            QMessageBox.warning(self, "Error", "Usuario o contraseña incorrectos.")

class CrearUsuarioDialog(QDialog):
    def __init__(self, usuarios):
        super().__init__()
        self.usuarios = usuarios
        self.setWindowTitle("Crear nuevo usuario")
        self.setFixedSize(320, 240)

        layout = QVBoxLayout()
        self.user_label = QLabel("Nombre de usuario:")
        self.user_input = QLineEdit()
        self.pass_label = QLabel("Contraseña:")
        self.pass_input = QLineEdit()
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.rol_label = QLabel("Rol (admin / user):")
        self.rol_input = QLineEdit()
        self.create_btn = QPushButton("Crear usuario")
        self.create_btn.clicked.connect(self.crear_usuario)

        for w in [self.user_label, self.user_input, self.pass_label, self.pass_input, self.rol_label, self.rol_input, self.create_btn]:
            layout.addWidget(w)
        self.setLayout(layout)

    def crear_usuario(self):
        nombre = self.user_input.text().strip()
        password = self.pass_input.text().strip()
        rol = self.rol_input.text().lower().strip()

        if not nombre or not password:
            QMessageBox.warning(self, "Error", "Debe ingresar nombre y contraseña.")
            return
        if nombre in self.usuarios:
            QMessageBox.warning(self, "Error", "El usuario ya existe.")
            return
        if rol not in ("admin", "user"):
            QMessageBox.warning(self, "Error", "El rol debe ser 'admin' o 'user'.")
            return

        self.usuarios[nombre] = {"password": password, "rol": rol}
        QMessageBox.information(self, "Éxito", f"Usuario '{nombre}' creado correctamente.")
        self.accept()

class PermisosDialog(QDialog):
    def __init__(self, usuarios, gestor):
        super().__init__()
        self.usuarios = usuarios
        self.gestor = gestor
        self.setWindowTitle("Asignar permisos a archivos")
        self.setFixedSize(450, 400)

        layout = QVBoxLayout()

        self.archivo_label = QLabel("Selecciona archivo:")
        layout.addWidget(self.archivo_label)

        self.archivo_input = QLineEdit()
        layout.addWidget(self.archivo_input)

        self.info_label = QLabel("Usuarios con permiso de lectura y escritura:")
        layout.addWidget(self.info_label)

        self.text_permisos = QTextEdit()
        self.text_permisos.setReadOnly(True)
        layout.addWidget(self.text_permisos)

        self.user_label = QLabel("Usuario a modificar:")
        layout.addWidget(self.user_label)

        self.user_input = QLineEdit()
        layout.addWidget(self.user_input)

        self.btn_ver = QPushButton("Ver permisos actuales")
        self.btn_ver.clicked.connect(self.ver_permisos)
        layout.addWidget(self.btn_ver)

        self.btn_add_lectura = QPushButton("Agregar permiso de lectura")
        self.btn_add_lectura.clicked.connect(lambda: self.modificar_permiso("lectura", agregar=True))
        layout.addWidget(self.btn_add_lectura)

        self.btn_remove_lectura = QPushButton("Quitar permiso de lectura")
        self.btn_remove_lectura.clicked.connect(lambda: self.modificar_permiso("lectura", agregar=False))
        layout.addWidget(self.btn_remove_lectura)

        self.btn_add_escritura = QPushButton("Agregar permiso de escritura")
        self.btn_add_escritura.clicked.connect(lambda: self.modificar_permiso("escritura", agregar=True))
        layout.addWidget(self.btn_add_escritura)

        self.btn_remove_escritura = QPushButton("Quitar permiso de escritura")
        self.btn_remove_escritura.clicked.connect(lambda: self.modificar_permiso("escritura", agregar=False))
        layout.addWidget(self.btn_remove_escritura)

        self.btn_cerrar = QPushButton("Cerrar")
        self.btn_cerrar.clicked.connect(self.close)
        layout.addWidget(self.btn_cerrar)

        self.setLayout(layout)

    def ver_permisos(self):
        nombre = self.archivo_input.text().strip()
        if not nombre:
            QMessageBox.warning(self, "Error", "Ingrese el nombre del archivo.")
            return
        if nombre not in self.gestor.tabla_fat:
            QMessageBox.warning(self, "Error", "Archivo no encontrado.")
            return
        permisos = self.gestor.tabla_fat[nombre].get("permisos", {})
        texto = (
            f"Archivo: {nombre}\n\n"
            f"Lectura: {', '.join(permisos.get('lectura', [])) or 'Ninguno'}\n"
            f"Escritura: {', '.join(permisos.get('escritura', [])) or 'Ninguno'}"
        )
        self.text_permisos.setPlainText(texto)

    def modificar_permiso(self, tipo, agregar=True):
        nombre = self.archivo_input.text().strip()
        usuario = self.user_input.text().strip()

        if not nombre or not usuario:
            QMessageBox.warning(self, "Error", "Debe ingresar nombre de archivo y usuario.")
            return
        if nombre not in self.gestor.tabla_fat:
            QMessageBox.warning(self, "Error", "Archivo no encontrado.")
            return
        if usuario not in self.usuarios:
            QMessageBox.warning(self, "Error", "El usuario no existe.")
            return

        archivo = self.gestor.tabla_fat[nombre]
        permisos = archivo.get("permisos", {"lectura": [], "escritura": []})

        if agregar:
            if usuario not in permisos[tipo]:
                permisos[tipo].append(usuario)
        else:
            if usuario in permisos[tipo]:
                permisos[tipo].remove(usuario)

        archivo["permisos"] = permisos
        self.gestor.guardar_tabla_fat()
        QMessageBox.information(self, "Actualizado", f"Permisos de '{nombre}' modificados correctamente.")
        self.ver_permisos()

class MainWindow(QMainWindow):
    def __init__(self, usuario_actual, usuarios):
        super().__init__()
        self.usuario = usuario_actual
        self.usuarios = usuarios
        self.setWindowTitle(f"Sesión: {self.usuario['nombre']} ({self.usuario['rol']})")
        self.setMinimumSize(700, 500)

        self.gestor = GestorFAT()

        if self.usuario["rol"] == "admin":
            self.menu_bar = self.menuBar()
            self.menu_admin = self.menu_bar.addMenu("Administración")
            self.crear_usuario_action = QAction("Crear usuario", self)
            self.permisos_action = QAction("Asignar permisos", self)
            self.menu_admin.addAction(self.crear_usuario_action)
            self.menu_admin.addAction(self.permisos_action)
            self.crear_usuario_action.triggered.connect(self.mostrar_crear_usuario)
            self.permisos_action.triggered.connect(self.mostrar_permisos)

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout()

        header = QLabel(f"Usuario actual: {self.usuario['nombre']}  —  Rol: {self.usuario['rol']}")
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(header)

        self.input_nombre = QLineEdit()
        self.input_nombre.setPlaceholderText("Nombre del archivo ")
        layout.addWidget(self.input_nombre)

        self.input_datos = QTextEdit()
        self.input_datos.setPlaceholderText("Contenido del archivo")
        layout.addWidget(self.input_datos)

        btn_crear = QPushButton("Crear archivo")
        btn_crear.clicked.connect(self.crear_archivo)

        btn_leer = QPushButton("Abrir archivo")
        btn_leer.clicked.connect(self.abrir_archivo)

        btn_modificar = QPushButton("Modificar archivo")
        btn_modificar.clicked.connect(self.modificar_archivo_dialog)

        btn_eliminar = QPushButton("Eliminar archivo")
        btn_eliminar.clicked.connect(self.eliminar_archivo)

        btn_recuperar = QPushButton("Recuperar archivo")
        btn_recuperar.clicked.connect(self.recuperar_archivo)

        btn_listar = QPushButton("Listar archivos")
        btn_listar.clicked.connect(self.listar_archivos)

        btn_papelera = QPushButton("Mostrar papelera")
        btn_papelera.clicked.connect(self.mostrar_papelera)

        for b in [btn_crear, btn_leer, btn_modificar, btn_eliminar, btn_recuperar, btn_listar, btn_papelera]:
            layout.addWidget(b)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    def crear_archivo(self):
        nombre = self.input_nombre.text().strip()
        contenido = self.input_datos.toPlainText()
        if not nombre:
            QMessageBox.warning(self, "Error", "Debe ingresar el nombre del archivo.")
            return
        owner = self.usuario["nombre"]
        permisos = {"lectura": [owner], "escritura": [owner]}
        try:
            self.gestor.crear_archivo(nombre, contenido, owner, permisos)
            QMessageBox.information(self, "Éxito", f"Archivo '{nombre}' creado correctamente.")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def abrir_archivo(self):
        nombre = self.input_nombre.text().strip()
        if not nombre:
            QMessageBox.warning(self, "Error", "Ingrese el nombre del archivo.")
            return
        try:
            contenido = self.gestor.abrir_archivo(nombre)
            if contenido:
                self.input_datos.setPlainText(contenido)
            else:
                QMessageBox.information(self, "Atención", "Archivo vacío o no encontrado.")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def modificar_archivo_dialog(self):
        nombre = self.input_nombre.text().strip()
        nuevo_contenido = self.input_datos.toPlainText()
        if not nombre:
            QMessageBox.warning(self, "Error", "Ingrese el nombre del archivo.")
            return
        try:
            self.gestor.modificar_archivo(nombre, nuevo_contenido)
            QMessageBox.information(self, "Modificado", f"Archivo '{nombre}' actualizado.")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def eliminar_archivo(self):
        nombre = self.input_nombre.text().strip()
        if not nombre:
            QMessageBox.warning(self, "Error", "Ingrese el nombre del archivo.")
            return
        try:
            self.gestor.eliminar_archivo(nombre)
            QMessageBox.information(self, "Eliminado", f"Archivo '{nombre}' movido a papelera.")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def recuperar_archivo(self):
        nombre = self.input_nombre.text().strip()
        if not nombre:
            QMessageBox.warning(self, "Error", "Ingrese el nombre del archivo.")
            return
        try:
            self.gestor.recuperar_archivo(nombre)
            QMessageBox.information(self, "Recuperado", f"Archivo '{nombre}' restaurado.")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def listar_archivos(self):
        try:
            archivos = [n for n, m in self.gestor.tabla_fat.items() if not m.get("papelera", False)]
            if not archivos:
                QMessageBox.information(self, "Archivos", "No hay archivos disponibles.")
                return
            QMessageBox.information(self, "Archivos activos", "\n".join(archivos))
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def mostrar_papelera(self):
        try:
            eliminados = [n for n, m in self.gestor.tabla_fat.items() if m.get("papelera", False)]
            if not eliminados:
                QMessageBox.information(self, "Papelera", "La papelera está vacía.")
                return
            QMessageBox.information(self, "Papelera", "\n".join(eliminados))
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def mostrar_crear_usuario(self):
        dialogo = CrearUsuarioDialog(self.usuarios)
        if dialogo.exec():
            guardar_usuarios(self.usuarios)

    def mostrar_permisos(self):
        dialogo = PermisosDialog(self.usuarios, self.gestor)
        dialogo.exec()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    usuarios = cargar_usuarios()
    login = LoginWindow(usuarios)

    if login.exec() == QDialog.DialogCode.Accepted:
        ventana = MainWindow(login.usuario_actual, usuarios)
        ventana.show()
        sys.exit(app.exec())