# ESCLABOT-333 - Automatización Contalink
# Interfaz PyQt5 - Elegante y Moderna

import sys
import threading
import time
from datetime import datetime
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QGridLayout, QVBoxLayout, QHBoxLayout,
    QPushButton, QLineEdit, QLabel, QTextEdit, QFileDialog, QMessageBox,
    QGroupBox, QSpinBox, QComboBox
)
from PyQt5.QtCore import Qt, pyqtSignal, QObject, QThread
from PyQt5.QtGui import QFont, QIcon, QColor, QPixmap
from PyQt5.QtCore import QSize


class AutomatizacionWorker(QObject):
    """Worker thread para la automatización"""
    progreso = pyqtSignal(str)
    error = pyqtSignal(str)
    exito = pyqtSignal()
    
    def __init__(self, folio, cuenta_ieps, archivo=None):
        super().__init__()
        self.folio = folio
        self.cuenta_ieps = cuenta_ieps
        self.archivo = archivo
        self.driver = None
    
    def log(self, mensaje):
        """Emitir log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.progreso.emit(f"[{timestamp}] {mensaje}")
    
    def ejecutar(self):
        """Ejecutar automatización"""
        try:
            self.log(f"✅ Folio a buscar: {self.folio}")
            self.log(f"✅ Cuenta contable: {self.cuenta_ieps}")
            
            # Configurar navegador
            self.log("⏳ Configurando navegador Chrome...")
            opciones = webdriver.ChromeOptions()
            opciones.add_argument('--disable-blink-features=AutomationControlled')
            servicio = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=servicio, options=opciones)
            self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': 'Object.defineProperty(navigator, "webdriver", {get: () => false})'
            })
            
            # Abrir login
            self.log("🌐 Abriendo página de login...")
            self.driver.get('https://app.contalink.com/login')
            self.log("⏳ ACCIÓN REQUERIDA: Inicia sesión manualmente en el navegador")
            self.log("   Una vez en la lista de facturas, cierra este mensaje...")
            
            # Esperar a que usuario inicie sesión
            QMessageBox.information(
                None,
                "Autenticación",
                "Por favor inicia sesión en el navegador y navega a la lista de facturas.\n\nHaz clic en OK cuando estés listo."
            )
            
            # Buscar folio
            self.log(f"🔍 Buscando folio: {self.folio}...")
            self._buscar_folio()
            
            # Verificar cuenta
            self.log(f"📋 Verificando cuenta contable: {self.cuenta_ieps}...")
            self._verificar_cuenta()
            
            self.log("✅ Proceso completado exitosamente")
            self.exito.emit()
            
        except Exception as e:
            self.log(f"❌ Error: {str(e)}")
            self.error.emit(str(e))
        finally:
            try:
                if self.driver:
                    self.driver.quit()
            except:
                pass
    
    def _buscar_folio(self):
        """Buscar folio en la tabla"""
        selector_principal = f"//a[@class='invoice-details'][contains(text(), '{self.folio}')]"
        elemento = None
        pagina = 1
        max_intentos = 15
        
        while pagina <= max_intentos:
            self.log(f"📄 Revisando página {pagina}...")
            
            try:
                elemento = WebDriverWait(self.driver, 3).until(
                    EC.presence_of_element_located((By.XPATH, selector_principal))
                )
                self.log(f"✅ Folio encontrado en página {pagina}")
                break
            except:
                pass
            
            if elemento is None:
                estrategias = [
                    (By.XPATH, f"//a[contains(@class, 'invoice-details')][contains(text(), '{self.folio}')]"),
                    (By.XPATH, f"//a[contains(text(), '{self.folio}')]"),
                    (By.XPATH, f"//tr[contains(., '{self.folio}')]"),
                ]
                
                for estrategia, selector in estrategias:
                    try:
                        elemento = WebDriverWait(self.driver, 2).until(
                            EC.presence_of_element_located((estrategia, selector))
                        )
                        self.log(f"✅ Folio encontrado en página {pagina}")
                        break
                    except:
                        continue
            
            if elemento is not None:
                break
            
            try:
                boton_siguiente = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((By.ID, "invoices-grid-table_next"))
                )
                
                if "disabled" in boton_siguiente.get_attribute("class"):
                    self.log("❌ No hay más páginas disponibles")
                    break
                
                self.driver.execute_script("arguments[0].scrollIntoView(true);", boton_siguiente)
                time.sleep(0.5)
                boton_siguiente.click()
                time.sleep(2)
                pagina += 1
                
            except Exception as e:
                self.log(f"⚠️ Error navegando: {str(e)}")
                break
        
        if elemento is None:
            raise Exception(f"No se encontró el folio {self.folio}")
        
        # Hacer clic en el folio
        self.log("🔗 Haciendo clic en el folio...")
        self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", elemento)
        time.sleep(1)
        
        # Dibujar borde rojo
        self.driver.execute_script("""
            arguments[0].style.border = '3px solid #c41e3a';
            arguments[0].style.boxShadow = '0 0 10px rgba(196, 30, 58, 0.7)';
        """, elemento)
        
        elemento.click()
        self.log("✅ Folio abierto")
        time.sleep(3)
        
        # Cambiar a nueva pestaña
        ventanas = self.driver.window_handles
        if len(ventanas) > 1:
            self.driver.switch_to.window(ventanas[-1])
            self.log("✅ Cambiado a nueva pestaña")
            time.sleep(2)
    
    def _verificar_cuenta(self):
        """Verificar y agregar cuenta si es necesario"""
        # Esperar contenido
        time.sleep(2)
        
        try:
            # Buscar button toggle
            boton_toggle = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.ID, "poliza-provision-toggle"))
            )
            
            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", boton_toggle)
            time.sleep(1)
            
            for i in range(2):
                boton_toggle.click()
                time.sleep(2)
            
            self.log("✅ Tabla de pólizas cargada")
            
        except:
            self.log("⚠️ No se encontró botón toggle")
        
        # Verificar si cuenta existe
        try:
            accordion_body = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "collapseOne"))
            )
            
            contenido = accordion_body.text
            
            if self.cuenta_ieps in contenido or "209-02" in contenido:
                self.log(f"✅ Cuenta {self.cuenta_ieps} ya existe")
                return
            
            self.log(f"❌ Cuenta NO existe. Agregando...")
            self._agregar_cuenta()
            
        except Exception as e:
            self.log(f"⚠️ Error verificando: {str(e)}")
    
    def _agregar_cuenta(self):
        """Agregar cuenta contable"""
        try:
            # Buscar botón editar
            boton_editar = None
            
            try:
                accordion = self.driver.find_element(By.ID, "accordion1")
                boton_editar = accordion.find_element(By.XPATH, ".//a[contains(@href, 'edit=true')]")
            except:
                pass
            
            if boton_editar is None:
                boton_editar = WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located((By.XPATH, "//a[contains(@href, 'edit=true')]"))
                )
            
            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", boton_editar)
            time.sleep(2)
            
            boton_editar.click()
            self.log("✅ Modo edición activado")
            time.sleep(3)
            
            # Buscar botón agregar
            boton_agregar = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//a[@class='btn btn-small btn-primary add-line']"))
            )
            
            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", boton_agregar)
            time.sleep(1)
            
            boton_agregar.click()
            self.log("✅ Nuevo asiento agregado")
            time.sleep(2)
            
            # Llenar cuenta
            campos = self.driver.find_elements(By.XPATH, "//input[@class='autocomplete cuenta_contables_id ui-autocomplete-input']")
            
            if campos:
                campo_cuenta = campos[-1]
                
                self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", campo_cuenta)
                time.sleep(1)
                
                campo_cuenta.click()
                time.sleep(0.5)
                
                campo_cuenta.send_keys(self.cuenta_ieps)
                self.log("✅ Cuenta ingresada")
                time.sleep(2)
                
                try:
                    opcion = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, "//li[contains(text(), '209-02')]"))
                    )
                    opcion.click()
                    self.log(f"✅ Cuenta {self.cuenta_ieps} seleccionada y agregada")
                    time.sleep(1)
                except:
                    self.log("⚠️ Opción no encontrada pero puede estar seleccionada")
        
        except Exception as e:
            self.log(f"❌ Error agregando cuenta: {str(e)}")
            raise


class AutomatizacionContalinkGUI(QMainWindow):
    """Interfaz gráfica PyQt5"""
    
    def __init__(self):
        super().__init__()
        self.worker = None
        self.thread = None
        self._init_ui()
    
    def _init_ui(self):
        """Inicializar interfaz"""
        self.setWindowTitle("ESCLABOT-333 - Automatización Contalink")
        self.setGeometry(100, 100, 1000, 800)
        self.setMinimumSize(900, 700)
        
        # Colores corporativos
        self.color_primary = "#c41e3a"
        self.color_secondary = "#374151"
        self.color_bg = "#f8f9fa"
        self.color_card = "#ffffff"
        self.color_text = "#111827"
        self.color_success = "#059669"
        self.color_danger = "#dc2626"
        
        # Widget principal
        central = QWidget()
        self.setCentralWidget(central)
        central.setStyleSheet(f"background-color: {self.color_bg};")
        
        # Layout principal
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Header
        self._crear_header(main_layout)
        
        # Contenido
        grid = QGridLayout()
        grid.setSpacing(15)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        
        # Grupo datos de entrada
        self._crear_grupo_entrada(grid)
        
        # Grupo consola
        self._crear_grupo_consola(grid)
        
        main_layout.addLayout(grid, 1)
        
        # Footer
        self._crear_footer(main_layout)
        
        # Aplicar estilos
        self._aplicar_estilos()
    
    def _crear_header(self, layout):
        """Header corporativo"""
        header = QWidget()
        header.setStyleSheet(f"""
            QWidget {{
                background-color: {self.color_primary};
                border-radius: 8px;
            }}
        """)
        header.setFixedHeight(80)
        
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(20, 15, 20, 15)
        
        # Logo
        logo = QLabel("ESCLABOT-333")
        logo_font = QFont("Helvetica", 24, QFont.Bold)
        logo.setFont(logo_font)
        logo.setStyleSheet("color: white;")
        
        subtitle = QLabel("Automatización Inteligente Contalink")
        subtitle.setFont(QFont("Helvetica", 10))
        subtitle.setStyleSheet("color: #f8f9fa;")
        
        left_layout = QVBoxLayout()
        left_layout.addWidget(logo)
        left_layout.addWidget(subtitle)
        
        h_layout.addLayout(left_layout)
        h_layout.addStretch()
        
        layout.addWidget(header)
    
    def _crear_grupo_entrada(self, grid):
        """Grupo de datos de entrada"""
        grupo = QGroupBox("📋 DATOS DE ENTRADA")
        grupo.setStyleSheet(f"""
            QGroupBox {{
                color: {self.color_text};
                border: 2px solid {self.color_primary};
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 10px;
                font-weight: bold;
                font-size: 11px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }}
        """)
        
        layout = QGridLayout(grupo)
        layout.setSpacing(12)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # Folio
        label_folio = QLabel("Folio a buscar:")
        label_folio.setFont(QFont("Helvetica", 10, QFont.Bold))
        label_folio.setStyleSheet(f"color: {self.color_text};")
        
        self.input_folio = QLineEdit()
        self.input_folio.setPlaceholderText("Ej: 5400")
        self.input_folio.setMinimumHeight(36)
        self._estilo_input(self.input_folio)
        
        layout.addWidget(label_folio, 0, 0)
        layout.addWidget(self.input_folio, 0, 1)
        
        # Cuenta IEPS
        label_cuenta = QLabel("Cuenta IEPS:")
        label_cuenta.setFont(QFont("Helvetica", 10, QFont.Bold))
        label_cuenta.setStyleSheet(f"color: {self.color_text};")
        
        self.input_cuenta = QLineEdit()
        self.input_cuenta.setPlaceholderText("Ej: 209-02~IEPS trasladado no cobrado")
        self.input_cuenta.setMinimumHeight(36)
        self._estilo_input(self.input_cuenta)
        
        layout.addWidget(label_cuenta, 1, 0)
        layout.addWidget(self.input_cuenta, 1, 1)
        
        # Botones de acción
        btn_layout = QHBoxLayout()
        
        self.btn_ejecutar = QPushButton("▶ EJECUTAR AUTOMATIZACIÓN")
        self.btn_ejecutar.setMinimumHeight(40)
        self.btn_ejecutar.setFont(QFont("Helvetica", 10, QFont.Bold))
        self.btn_ejecutar.clicked.connect(self.ejecutar)
        self._estilo_boton(self.btn_ejecutar, self.color_success)
        
        self.btn_limpiar = QPushButton("🔄 LIMPIAR")
        self.btn_limpiar.setMinimumHeight(40)
        self.btn_limpiar.setFont(QFont("Helvetica", 10, QFont.Bold))
        self.btn_limpiar.clicked.connect(self.limpiar_campos)
        self._estilo_boton(self.btn_limpiar, self.color_secondary)
        
        btn_layout.addWidget(self.btn_ejecutar)
        btn_layout.addWidget(self.btn_limpiar)
        
        layout.addLayout(btn_layout, 2, 0, 1, 2)
        
        grid.addWidget(grupo, 0, 0, 1, 2)
    
    def _crear_grupo_consola(self, grid):
        """Grupo de consola"""
        grupo = QGroupBox("📡 TERMINAL DE EVENTOS")
        grupo.setStyleSheet(f"""
            QGroupBox {{
                color: {self.color_text};
                border: 2px solid {self.color_primary};
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 10px;
                font-weight: bold;
                font-size: 11px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }}
        """)
        
        layout = QVBoxLayout(grupo)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)
        
        self.texto_consola = QTextEdit()
        self.texto_consola.setReadOnly(True)
        self.texto_consola.setMinimumHeight(350)
        self.texto_consola.setFont(QFont("Courier", 9))
        self.texto_consola.setStyleSheet(f"""
            QTextEdit {{
                background-color: {self.color_card};
                color: {self.color_text};
                border: 1px solid #e5e7eb;
                border-radius: 4px;
                padding: 10px;
            }}
            QScrollBar::vertical {{
                background-color: {self.color_bg};
                width: 10px;
                border-radius: 5px;
            }}
            QScrollBar::handle:vertical {{
                background-color: {self.color_primary};
                border-radius: 5px;
            }}
        """)
        
        layout.addWidget(self.texto_consola)
        
        # Botones de consola
        console_btn_layout = QHBoxLayout()
        
        btn_limpiar_console = QPushButton("🗑️ LIMPIAR CONSOLA")
        btn_limpiar_console.setMaximumWidth(200)
        btn_limpiar_console.clicked.connect(self.texto_consola.clear)
        self._estilo_boton(btn_limpiar_console, "#6b7280")
        
        btn_copiar = QPushButton("📋 COPIAR LOG")
        btn_copiar.setMaximumWidth(200)
        btn_copiar.clicked.connect(self.copiar_log)
        self._estilo_boton(btn_copiar, self.color_secondary)
        
        console_btn_layout.addWidget(btn_limpiar_console)
        console_btn_layout.addWidget(btn_copiar)
        console_btn_layout.addStretch()
        
        layout.addLayout(console_btn_layout)
        
        grid.addWidget(grupo, 1, 0, 1, 2)
    
    def _crear_footer(self, layout):
        """Footer corporativo"""
        footer = QWidget()
        footer.setStyleSheet(f"""
            QWidget {{
                background-color: {self.color_secondary};
                border-radius: 8px;
            }}
        """)
        footer.setFixedHeight(50)
        
        f_layout = QHBoxLayout(footer)
        f_layout.setContentsMargins(20, 0, 20, 0)
        
        info = QLabel("ESCLABOT-333 v4.0  •  Automatización Inteligente  •  © 2026")
        info.setFont(QFont("Helvetica", 8))
        info.setStyleSheet("color: white;")
        
        f_layout.addWidget(info)
        f_layout.addStretch()
        
        btn_cerrar = QPushButton("✕ CERRAR")
        btn_cerrar.setMaximumWidth(100)
        btn_cerrar.clicked.connect(self.close)
        self._estilo_boton(btn_cerrar, self.color_danger)
        
        f_layout.addWidget(btn_cerrar)
        
        layout.addWidget(footer)
    
    def _estilo_input(self, widget):
        """Estilo para inputs"""
        widget.setStyleSheet(f"""
            QLineEdit {{
                background-color: {self.color_card};
                border: 2px solid #e5e7eb;
                border-radius: 4px;
                padding: 8px;
                font-size: 10px;
                color: {self.color_text};
            }}
            QLineEdit:focus {{
                border: 2px solid {self.color_primary};
                background-color: #ffffff;
            }}
        """)
    
    def _estilo_boton(self, widget, color):
        """Estilo para botones"""
        widget.setStyleSheet(f"""
            QPushButton {{
                background-color: {color};
                color: white;
                border: none;
                border-radius: 4px;
                font-weight: bold;
                padding: 8px;
            }}
            QPushButton:hover {{
                background-color: {self._ajustar_color(color, -20)};
            }}
            QPushButton:pressed {{
                background-color: {self._ajustar_color(color, -40)};
            }}
            QPushButton:disabled {{
                background-color: #d1d5db;
                color: #9ca3af;
            }}
        """)
    
    def _ajustar_color(self, color, ajuste):
        """Ajustar luminosidad del color"""
        # Convertir hex a RGB
        hex_color = color.lstrip('#')
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        
        # Ajustar
        r = max(0, min(255, r + ajuste))
        g = max(0, min(255, g + ajuste))
        b = max(0, min(255, b + ajuste))
        
        return f'#{r:02x}{g:02x}{b:02x}'
    
    def _aplicar_estilos(self):
        """Aplicar estilos globales"""
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: {self.color_bg};
            }}
            QLabel {{
                color: {self.color_text};
            }}
        """)
    
    def log(self, mensaje):
        """Agregar mensaje al log"""
        self.texto_consola.append(mensaje)
    
    def ejecutar(self):
        """Ejecutar automatización"""
        folio = self.input_folio.text().strip()
        cuenta = self.input_cuenta.text().strip()
        
        if not folio:
            QMessageBox.warning(self, "Validación", "Por favor ingresa un folio")
            return
        
        if not cuenta:
            QMessageBox.warning(self, "Validación", "Por favor ingresa una cuenta IEPS")
            return
        
        self.log("=" * 60)
        self.log("🚀 INICIANDO AUTOMATIZACIÓN CONTALINK")
        self.log("=" * 60)
        
        # Deshabilitar botones
        self.btn_ejecutar.setEnabled(False)
        self.btn_limpiar.setEnabled(False)
        self.input_folio.setEnabled(False)
        self.input_cuenta.setEnabled(False)
        
        # Crear worker
        self.worker = AutomatizacionWorker(folio, cuenta)
        self.thread = QThread()
        
        self.worker.moveToThread(self.thread)
        self.worker.progreso.connect(self.log)
        self.worker.exito.connect(self._automatizacion_exito)
        self.worker.error.connect(self._automatizacion_error)
        self.thread.started.connect(self.worker.ejecutar)
        
        self.thread.start()
    
    def _automatizacion_exito(self):
        """Cuando la automatización termina exitosamente"""
        self.log("=" * 60)
        self.log("✅ AUTOMATIZACIÓN COMPLETADA EXITOSAMENTE")
        self.log("=" * 60)
        
        self.btn_ejecutar.setEnabled(True)
        self.btn_limpiar.setEnabled(True)
        self.input_folio.setEnabled(True)
        self.input_cuenta.setEnabled(True)
        
        QMessageBox.information(self, "Éxito", "¡Automatización completada exitosamente!")
        
        self.thread.quit()
        self.thread.wait()
    
    def _automatizacion_error(self, error):
        """Cuando hay un error"""
        self.log("=" * 60)
        self.log(f"❌ ERROR EN AUTOMATIZACIÓN")
        self.log("=" * 60)
        
        self.btn_ejecutar.setEnabled(True)
        self.btn_limpiar.setEnabled(True)
        self.input_folio.setEnabled(True)
        self.input_cuenta.setEnabled(True)
        
        QMessageBox.critical(self, "Error", f"Error: {error}")
        
        self.thread.quit()
        self.thread.wait()
    
    def limpiar_campos(self):
        """Limpiar campos de entrada"""
        self.input_folio.clear()
        self.input_cuenta.clear()
        self.input_folio.setFocus()
    
    def copiar_log(self):
        """Copiar log al portapapeles"""
        from PyQt5.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setText(self.texto_consola.toPlainText())
        QMessageBox.information(self, "Éxito", "Log copiado al portapapeles")


def main():
    app = QApplication(sys.argv)
    ventana = AutomatizacionContalinkGUI()
    ventana.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
