# ESCLABOT-333 v5.0 - PyQt5
# Plataforma de Automatización Empresarial
# Interfaz: PyQt5 | Funcionalidad: Cambio de IEPS + Pago Clientes

import sys
import os
import threading
import time
import pandas as pd
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLineEdit, QLabel, QTextEdit, QFileDialog, QMessageBox,
    QGroupBox, QTabWidget, QFrame, QScrollArea, QListWidget, QListWidgetItem,
    QDialog, QProgressDialog, QTableWidget, QTableWidgetItem
)
from PyQt5.QtCore import Qt, pyqtSignal, QObject, QThread, QTimer, QMetaObject, Q_ARG, QMimeData
from PyQt5.QtGui import QFont, QColor, QIcon, QPixmap, QDragEnterEvent, QDropEvent

script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, script_dir)
sys.path.insert(0, os.path.dirname(script_dir))

from config.colores import COLORES
from utils.helpers import sleep_inteligente, mostrar_ventana_personalizada
from flujos.cambio_ieps.controller import CambioIepsController
from flujos.pago_clientes.controller import PagoClientesController
from flujos.conciliacion_flujos.ui import ConciliacionWidget


class CargarArchivoWorker(QObject):
    """Worker para cargar archivo sin bloquear UI"""
    completado_signal = pyqtSignal(object)  # dataframe
    error_signal = pyqtSignal(str)
    
    def __init__(self, ruta):
        super().__init__()
        self.ruta = ruta
    
    def run(self):
        try:
            df = pd.read_excel(self.ruta)
            self.completado_signal.emit(df)
        except Exception as e:
            self.error_signal.emit(str(e))


class AuthWorker(QObject):
    """Worker para autenticación sin bloquear UI"""
    mostrar_dialogo_signal = pyqtSignal()
    autenticacion_exitosa_signal = pyqtSignal(str)  # window handle
    error_signal = pyqtSignal(str)
    log_signal = pyqtSignal(str)
    
    def __init__(self, driver):
        super().__init__()
        self.driver = driver
    
    def run(self):
        try:
            self.log_signal.emit("🌐 Abriendo Contalink...")
            self.driver.get('https://app.contalink.com/login')
            
            self.log_signal.emit("⏳ Esperando autenticación...")
            self.log_signal.emit("Por favor inicia sesión en el navegador que se abrió")
            
            # Emitir signal para mostrar diálogo en thread principal
            self.mostrar_dialogo_signal.emit()
            
        except Exception as e:
            self.error_signal.emit(str(e))


class WorkerThread(QObject):
    """Thread worker para automatización"""
    log_signal = pyqtSignal(str)
    progreso_signal = pyqtSignal(int, int, int)  # porcentaje, num_folio, total
    folio_signal = pyqtSignal(int, str, bool)  # folio, estado, es_error
    completado_signal = pyqtSignal()
    error_signal = pyqtSignal(str)
    
    def __init__(self, driver, df_datos, pausado_ref, ventana_principal_id):
        super().__init__()
        self.driver = driver
        self.df_datos = df_datos
        self.pausado_ref = pausado_ref
        self.ventana_principal_id = ventana_principal_id
        self.ejecutandose = True
    
    def log(self, mensaje, success=False, error=False, warning=False):
        """Emitir log"""
        self.log_signal.emit(mensaje)
    
    def actualizar_progreso(self, porcentaje, num_folio, total_folios):
        """Actualizar barra de progreso"""
        self.progreso_signal.emit(porcentaje, num_folio, total_folios)
    
    def actualizar_folio(self, folio, estado='procesado', error=False):
        """Actualizar estado de folio"""
        self.folio_signal.emit(folio, estado, error)
    
    def run(self):
        """Ejecutar automatización"""
        try:
            callbacks = {
                'imprimir': self.log,
                'actualizar_progreso': self.actualizar_progreso,
                'actualizar_folio': self.actualizar_folio,
                'sleep_inteligente': sleep_inteligente
            }
            
            self.log("✓ Iniciando automatización")
            controller = CambioIepsController(
                self.driver, self.df_datos, self.pausado_ref, callbacks
            )
            controller.establecer_ventana_principal(self.ventana_principal_id)
            controller.ejecutar()
            
            self.log("✓ Automatización completada")
            self.completado_signal.emit()
            
        except Exception as e:
            self.log(f"✗ Error: {str(e)}")
            self.error_signal.emit(str(e))


class EsclaBot333(QMainWindow):
    """Interfaz principal PyQt5 - ESCLABOT-333"""
    # Signals para autenticación thread-safe
    mostrar_dialogo_auth_signal = pyqtSignal()
    autenticacion_exitosa_signal = pyqtSignal(str)
    autenticacion_error_signal = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        
        self.archivo_cargado = None
        self.df_datos = None
        self.tiene_fecha = False  # Flag para verificar si existe columna FECHA
        self.bot_ejecutandose = False
        # Control central de pausa/detener compartido con los controladores
        self.pausado_ref = {'valor': False, 'detener': False}
        self.driver = None
        self.sesion_iniciada = False
        self.ventana_principal_id = None
        self.lista_folios_items = {}
        self.worker_thread = None
        self.worker = None
        self.auth_worker = None
        self.auth_thread = None
        self.cargar_thread = None
        self.cargar_worker = None
        
        # Colores
        self.colores = COLORES
        
        # Conectar signals de autenticación
        self.mostrar_dialogo_auth_signal.connect(self._mostrar_dialogo_autenticacion)
        self.autenticacion_exitosa_signal.connect(self._autenticacion_exitosa)
        self.autenticacion_error_signal.connect(self._autenticacion_error)
        
        self._init_ui()
    
    def _init_ui(self):
        """Inicializar interfaz"""
        self.setWindowTitle("ESCLABOT-333 - Plataforma de Automatización")
        self.setGeometry(100, 100, 1600, 900)
        self.setMinimumSize(1400, 800)
        
        # Widget central
        central = QWidget()
        self.setCentralWidget(central)
        central.setStyleSheet(f"background-color: {self.colores['bg']};")
        
        # Layout principal
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Header
        self._crear_header(main_layout)
        
        # Tabs
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(self._get_estilo_tabs())
        
        self._crear_tab_inicio()
        self._crear_tab_cambio_ieps()
        self._crear_tab_pago_clientes()
        self._crear_tab_conciliacion()
        
        main_layout.addWidget(self.tabs, 1)
        
        # Footer
        self._crear_footer(main_layout)
        
        self.show()
    
    def _crear_header(self, layout):
        """Header corporativo"""
        header = QWidget()
        header.setStyleSheet(f"""
            QWidget {{
                background-color: {self.colores['primary']};
                border: none;
            }}
        """)
        header.setFixedHeight(90)
        
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(30, 15, 30, 15)
        h_layout.setSpacing(20)
        
        # Logo
        logo = QLabel("ESCLABOT")
        logo.setFont(QFont("Helvetica", 28, QFont.Bold))
        logo.setStyleSheet("color: white;")
        
        dash = QLabel("-333")
        dash.setFont(QFont("Helvetica", 20))
        dash.setStyleSheet("color: #f8f9fa;")
        
        subtitle = QLabel("Plataforma de Automatización Empresarial")
        subtitle.setFont(QFont("Helvetica", 9))
        subtitle.setStyleSheet("color: #f8f9fa;")
        
        left = QVBoxLayout()
        left_h = QHBoxLayout()
        left_h.addWidget(logo)
        left_h.addWidget(dash)
        left_h.addSpacing(20)
        left.addLayout(left_h)
        left.addWidget(subtitle)
        
        h_layout.addLayout(left)
        h_layout.addStretch()
        
        layout.addWidget(header)
    
    def _crear_tab_inicio(self):
        """Tab de inicio"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(50, 40, 50, 40)
        layout.setSpacing(30)
        
        # Título
        titulo = QLabel("BIENVENIDO A ESCLABOT-333")
        titulo.setFont(QFont("Helvetica", 28, QFont.Bold))
        titulo.setStyleSheet(f"color: {self.colores['primary']};")
        
        # Subtítulo
        subtitulo = QLabel("Selecciona el módulo de automatización que deseas utilizar")
        subtitulo.setFont(QFont("Helvetica", 11))
        subtitulo.setStyleSheet(f"color: {self.colores['text_light']};")
        
        layout.addWidget(titulo)
        layout.addWidget(subtitulo)
        layout.addSpacing(30)
        
        # Cards
        cards_layout = QHBoxLayout()
        
        # Card 1: Cambio IEPS
        card1 = self._crear_card(
            "CAMBIO DE IEPS",
            "Procesamiento automático de cambios de IEPS",
            ["✓ Validación automática", "✓ Cambio de cuentas", "✓ Balanceo de montos", "✓ Guardado seguro"],
            self.colores['primary'],
            0
        )
        
        # Card 2: Pago Clientes
        card2 = self._crear_card(
            "PAGO DE CLIENTES",
            "Gestión automático de pagos a clientes",
            ["✓ Procesamiento de pagos", "✓ Validación de montos", "✓ Reportes", "✓ Auditoría"],
            self.colores['accent'],
            1
        )
        
        # Card 3: Conciliación
        card3 = self._crear_card(
            "CONCILIACIÓN",
            "Conciliación de flujos: CFDI vs Contalink",
            ["✓ Upload de CFDI", "✓ Liquidación secuencial", "✓ Validación automática", "✓ Exportación de reportes"],
            "#e74c3c",  # Rojo corporativo
            2
        )
        
        cards_layout.addWidget(card1)
        cards_layout.addWidget(card2)
        
        # Segunda fila con la tercera card centrada
        second_row = QHBoxLayout()
        second_row.addStretch()
        second_row.addWidget(card3)
        second_row.addStretch()
        
        layout.addLayout(cards_layout)
        layout.addLayout(second_row)
        
        layout.addStretch()
        
        self.tabs.addTab(widget, "📋 INICIO")
    
    def _crear_card(self, titulo, descripcion, features, color, tab_index):
        """Crear tarjeta de opción"""
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: {self.colores['card']};
                border: 1px solid {self.colores['border']};
                border-radius: 8px;
            }}
        """)
        
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Header
        header = QWidget()
        header.setStyleSheet(f"background-color: {color}; border-radius: 8px 8px 0 0;")
        header.setFixedHeight(70)
        
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(20, 15, 20, 15)
        
        title = QLabel(titulo)
        title.setFont(QFont("Helvetica", 14, QFont.Bold))
        title.setStyleSheet("color: white;")
        
        header_layout.addWidget(title)
        
        # Content
        content = QWidget()
        content.setStyleSheet(f"background-color: {self.colores['card']};")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(20, 20, 20, 20)
        content_layout.setSpacing(10)
        
        # Descripción
        desc = QLabel(descripcion)
        desc.setFont(QFont("Helvetica", 10))
        desc.setStyleSheet(f"color: {self.colores['text']};")
        desc.setWordWrap(True)
        
        content_layout.addWidget(desc)
        content_layout.addSpacing(10)
        
        # Features
        for feature in features:
            feat = QLabel(feature)
            feat.setFont(QFont("Helvetica", 9))
            feat.setStyleSheet(f"color: {self.colores['secondary']};")
            content_layout.addWidget(feat)
        
        content_layout.addStretch()
        
        # Botón
        btn = QPushButton("SELECCIONAR")
        btn.setFont(QFont("Helvetica", 10, QFont.Bold))
        btn.setMinimumHeight(40)
        btn.setStyleSheet(self._get_estilo_boton(color))
        btn.clicked.connect(lambda: self.tabs.setCurrentIndex(tab_index + 1))
        
        content_layout.addWidget(btn)
        
        layout.addWidget(header)
        layout.addWidget(content, 1)
        
        return frame
    
    def _crear_tab_cambio_ieps(self):
        """Tab de Cambio IEPS - MANTIENE TODA LA FUNCIONALIDAD"""
        widget = QWidget()
        layout = QGridLayout(widget)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # Panel izquierdo: Pasos
        left_layout = QVBoxLayout()
        
        # Paso 1
        paso1_group = self._crear_paso_group(
            "PASO 1: AUTENTICACIÓN",
            "Inicia sesión en Contalink"
        )
        self.btn_login = QPushButton("▶ INICIAR SESIÓN")
        self.btn_login.setMinimumHeight(40)
        self.btn_login.setFont(QFont("Helvetica", 9, QFont.Bold))
        self.btn_login.setStyleSheet(self._get_estilo_boton(self.colores['primary']))
        self.btn_login.clicked.connect(self.iniciar_sesion)
        paso1_group.layout().addWidget(self.btn_login)
        
        # Paso 2
        paso2_group = self._crear_paso_group(
            "PASO 2: CARGAR DATOS",
            "Arrastra archivo Excel o usa el botón"
        )
        
        # Drag and Drop Area
        self.drop_area = QFrame()
        self.drop_area.setStyleSheet(f"""
            QFrame {{
                border: 2px dashed {self.colores['primary']};
                border-radius: 8px;
                background-color: {self.colores['bg']};
                min-height: 80px;
                padding: 10px;
            }}
        """)
        self.drop_area.setAcceptDrops(True)
        self.drop_area.dragEnterEvent = self._drag_enter_event
        self.drop_area.dropEvent = self._drop_event
        
        drop_layout = QVBoxLayout(self.drop_area)
        drop_layout.setContentsMargins(10, 10, 10, 10)
        drop_label = QLabel("📦 ARRASTRA ARCHIVO AQUÍ\no usa el botón de abajo")
        drop_label.setFont(QFont("Helvetica", 9))
        drop_label.setStyleSheet(f"color: {self.colores['text']};")
        drop_label.setAlignment(Qt.AlignCenter)
        drop_layout.addWidget(drop_label)
        
        # Botones
        btn_frame = QHBoxLayout()
        self.btn_cargar = QPushButton("📁 CARGAR ARCHIVO")
        self.btn_cargar.setFont(QFont("Helvetica", 9, QFont.Bold))
        self.btn_cargar.setStyleSheet(self._get_estilo_boton(self.colores['primary']))
        self.btn_cargar.clicked.connect(self.cargar_archivo)
        
        self.btn_generar_plantilla = QPushButton("📄 GENERAR PLANTILLA")
        self.btn_generar_plantilla.setFont(QFont("Helvetica", 9, QFont.Bold))
        self.btn_generar_plantilla.setStyleSheet(self._get_estilo_boton(self.colores['warning']))
        self.btn_generar_plantilla.clicked.connect(self.generar_plantilla)
        
        btn_frame.addWidget(self.btn_cargar)
        btn_frame.addWidget(self.btn_generar_plantilla)
        
        # Label de estado
        self.label_archivo = QLabel("[SIN ARCHIVO]")
        self.label_archivo.setFont(QFont("Helvetica", 9))
        self.label_archivo.setStyleSheet(f"color: {self.colores['text_light']};")
        
        # Tabla de preview
        self.tabla_preview = QTableWidget()
        self.tabla_preview.setMaximumHeight(150)
        self.tabla_preview.setStyleSheet(f"""
            QTableWidget {{
                background-color: {self.colores['bg']};
                border: 1px solid {self.colores['border']};
                border-radius: 4px;
            }}
            QHeaderView::section {{
                background-color: {self.colores['primary']};
                color: white;
                padding: 4px;
                border: none;
                font-weight: bold;
            }}
        """)
        self.tabla_preview.setVisible(False)
        
        paso2_group.layout().addWidget(self.drop_area)
        paso2_group.layout().addLayout(btn_frame)
        paso2_group.layout().addWidget(self.label_archivo)
        paso2_group.layout().addWidget(self.tabla_preview)
        
        # Paso 3
        paso3_group = self._crear_paso_group(
            "PASO 3: EJECUTAR",
            "Procesa todos los folios"
        )
        
        btn_exec = QHBoxLayout()
        self.btn_ejecutar = QPushButton("▶ EJECUTAR")
        self.btn_ejecutar.setFont(QFont("Helvetica", 9, QFont.Bold))
        self.btn_ejecutar.setStyleSheet(self._get_estilo_boton(self.colores['success']))
        self.btn_ejecutar.setEnabled(False)
        self.btn_ejecutar.clicked.connect(self.ejecutar_cambio_ieps)
        
        self.btn_pausa = QPushButton("⏸ PAUSA")
        self.btn_pausa.setFont(QFont("Helvetica", 9, QFont.Bold))
        self.btn_pausa.setStyleSheet(self._get_estilo_boton(self.colores['warning']))
        self.btn_pausa.setEnabled(False)
        self.btn_pausa.clicked.connect(self.pausar_bot)
        
        self.btn_reiniciar = QPushButton("🔄 REINICIAR")
        self.btn_reiniciar.setFont(QFont("Helvetica", 9, QFont.Bold))
        self.btn_reiniciar.setStyleSheet(self._get_estilo_boton(self.colores['danger']))
        self.btn_reiniciar.setEnabled(False)
        self.btn_reiniciar.clicked.connect(self.reiniciar_bot)
        
        btn_exec.addWidget(self.btn_ejecutar)
        btn_exec.addWidget(self.btn_pausa)
        btn_exec.addWidget(self.btn_reiniciar)
        paso3_group.layout().addLayout(btn_exec)
        
        left_layout.addWidget(paso1_group)
        left_layout.addWidget(paso2_group)
        left_layout.addWidget(paso3_group)
        left_layout.addStretch()
        
        # Panel derecho: Lista de folios + consola
        right_layout = QVBoxLayout()
        
        # Lista de folios
        folios_group = QGroupBox("📋 REGISTRO DE FOLIOS")
        folios_group.setStyleSheet(self._get_estilo_group())
        folios_layout = QVBoxLayout(folios_group)
        
        self.label_contador = QLabel("Folios: 0 | Completados: 0")
        self.label_contador.setFont(QFont("Helvetica", 8))
        self.label_contador.setStyleSheet(f"color: {self.colores['text']};")
        
        self.lista_folios = QTableWidget()
        self.lista_folios.setColumnCount(7)
        self.lista_folios.setHorizontalHeaderLabels(["CLIENTE", "FOLIO", "FECHA", "S.TOTAL", "IVA", "IEPS", "TOTAL"])
        self.lista_folios.setStyleSheet(f"""
            QTableWidget {{
                background-color: {self.colores['bg']};
                border: 1px solid {self.colores['border']};
                border-radius: 4px;
            }}
            QHeaderView::section {{
                background-color: {self.colores['primary']};
                color: white;
                padding: 4px;
                border: none;
                font-weight: bold;
            }}
            QTableWidget::item {{
                padding: 4px;
                border: none;
            }}
        """)
        self.lista_folios.horizontalHeader().setStretchLastSection(True)
        self.lista_folios.setMaximumHeight(200)
        
        folios_layout.addWidget(self.label_contador)
        folios_layout.addWidget(self.lista_folios)
        
        # Consola
        console_group = QGroupBox("📡 TERMINAL DE EVENTOS")
        console_group.setStyleSheet(self._get_estilo_group())
        console_layout = QVBoxLayout(console_group)
        
        self.texto_consola = QTextEdit()
        self.texto_consola.setReadOnly(True)
        self.texto_consola.setFont(QFont("Courier", 8))
        self.texto_consola.setStyleSheet(f"""
            QTextEdit {{
                background-color: {self.colores['bg']};
                color: {self.colores['text']};
                border: 1px solid {self.colores['border']};
                border-radius: 4px;
            }}
        """)
        
        console_layout.addWidget(self.texto_consola)
        
        right_layout.addWidget(folios_group, 1)
        right_layout.addWidget(console_group, 2)
        
        # Layout principal
        layout.addLayout(left_layout, 0, 0)
        layout.addLayout(right_layout, 0, 1)
        
        self.tabs.addTab(widget, "⚙️ CAMBIO DE IEPS")
    
    def _crear_tab_pago_clientes(self):
        """Tab de Pago Clientes"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(50, 50, 50, 50)
        layout.setSpacing(20)
        
        titulo = QLabel("PAGO DE CLIENTES")
        titulo.setFont(QFont("Helvetica", 24, QFont.Bold))
        titulo.setStyleSheet(f"color: {self.colores['accent']};")
        
        grupo = QGroupBox()
        grupo.setStyleSheet(f"""
            QGroupBox {{
                background-color: {self.colores['card']};
                border: 1px solid {self.colores['border']};
                border-radius: 8px;
            }}
        """)
        
        g_layout = QVBoxLayout(grupo)
        g_layout.setContentsMargins(30, 30, 30, 30)
        
        header_label = QLabel("MÓDULO EN DESARROLLO")
        header_label.setFont(QFont("Helvetica", 12, QFont.Bold))
        header_label.setStyleSheet(f"color: {self.colores['accent']};")
        
        desc = QLabel("""Este módulo permite procesar pagos a clientes de forma automática.

CARACTERÍSTICAS:
  ✓ Procesamiento de múltiples pagos
  ✓ Validación automática de montos
  ✓ Generación de comprobantes
  ✓ Reportes detallados
  ✓ Auditoría completa
  ✓ Integración con plataforma

ESTADO: En desarrollo
Las funcionalidades estarán disponibles próximamente.""")
        
        desc.setFont(QFont("Helvetica", 10))
        desc.setStyleSheet(f"color: {self.colores['text']};")
        desc.setWordWrap(True)
        
        g_layout.addWidget(header_label)
        g_layout.addWidget(desc)
        g_layout.addStretch()
        
        layout.addWidget(titulo)
        layout.addWidget(grupo, 1)
        layout.addStretch()
        
        self.tabs.addTab(widget, "💳 PAGO CLIENTES")
    
    def _crear_tab_conciliacion(self):
        """Tab de Conciliación de Flujos"""
        widget = ConciliacionWidget()
        self.tabs.addTab(widget, "📊 CONCILIACIÓN")
    
    def _crear_paso_group(self, titulo, descripcion):
        """Crear grupo de paso"""
        group = QGroupBox()
        group.setStyleSheet(f"""
            QGroupBox {{
                border: 2px solid {self.colores['primary']};
                border-radius: 6px;
                margin-top: 5px;
                font-weight: bold;
                font-size: 9px;
            }}
        """)
        
        layout = QVBoxLayout(group)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(8)
        
        title = QLabel(titulo)
        title.setFont(QFont("Helvetica", 9, QFont.Bold))
        title.setStyleSheet(f"color: {self.colores['primary']};")
        
        desc = QLabel(descripcion)
        desc.setFont(QFont("Helvetica", 8))
        desc.setStyleSheet(f"color: {self.colores['text_light']};")
        
        layout.addWidget(title)
        layout.addWidget(desc)
        
        return group
    
    def _crear_footer(self, layout):
        """Footer corporativo"""
        footer = QWidget()
        footer.setStyleSheet(f"background-color: {self.colores['secondary']};")
        footer.setFixedHeight(50)
        
        f_layout = QHBoxLayout(footer)
        f_layout.setContentsMargins(30, 0, 30, 0)
        
        info = QLabel("ESCLABOT-333 v5.0  •  Plataforma de Automatización  •  © 2026")
        info.setFont(QFont("Helvetica", 8))
        info.setStyleSheet("color: white;")
        
        f_layout.addWidget(info)
        f_layout.addStretch()
        
        btn_cerrar = QPushButton("✕ CERRAR")
        btn_cerrar.setMaximumWidth(100)
        btn_cerrar.setStyleSheet(self._get_estilo_boton(self.colores['danger']))
        btn_cerrar.clicked.connect(self.close)
        
        f_layout.addWidget(btn_cerrar)
        
        layout.addWidget(footer)
    
    def _get_estilo_boton(self, color):
        """Estilo para botones"""
        return f"""
            QPushButton {{
                background-color: {color};
                color: white;
                border: none;
                border-radius: 4px;
                font-weight: bold;
                padding: 8px;
            }}
            QPushButton:hover {{
                background-color: {self._ajustar_color(color, -25)};
            }}
            QPushButton:pressed {{
                background-color: {self._ajustar_color(color, -50)};
            }}
            QPushButton:disabled {{
                background-color: #d1d5db;
                color: #9ca3af;
            }}
        """
    
    def _get_estilo_group(self):
        """Estilo para grupos"""
        return f"""
            QGroupBox {{
                color: {self.colores['text']};
                border: 2px solid {self.colores['primary']};
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 10px;
                font-weight: bold;
                font-size: 10px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }}
        """
    
    def _get_estilo_tabs(self):
        """Estilo para tabs"""
        return f"""
            QTabWidget::pane {{
                border: none;
            }}
            QTabBar::tab {{
                background-color: {self.colores['bg']};
                color: {self.colores['text']};
                padding: 8px 20px;
                margin-right: 2px;
                font-weight: bold;
                border: none;
            }}
            QTabBar::tab:selected {{
                background-color: {self.colores['card']};
                color: {self.colores['primary']};
                border-bottom: 3px solid {self.colores['primary']};
            }}
            QTabBar::tab:hover {{
                background-color: {self.colores['card']};
            }}
        """
    
    def _ajustar_color(self, color, ajuste):
        """Ajustar luminosidad de color hex"""
        hex_color = color.lstrip('#')
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        r = max(0, min(255, r + ajuste))
        g = max(0, min(255, g + ajuste))
        b = max(0, min(255, b + ajuste))
        return f'#{r:02x}{g:02x}{b:02x}'
    
    def _drag_enter_event(self, event: QDragEnterEvent):
        """Validar si se puede soltar el archivo"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.drop_area.setStyleSheet(f"""
                QFrame {{
                    border: 2px solid {self.colores['success']};
                    border-radius: 8px;
                    background-color: {self.colores['bg']};
                    min-height: 80px;
                    padding: 10px;
                }}
            """)
    
    def _drop_event(self, event: QDropEvent):
        """Manejar archivo soltado"""
        self.drop_area.setStyleSheet(f"""
            QFrame {{
                border: 2px dashed {self.colores['primary']};
                border-radius: 8px;
                background-color: {self.colores['bg']};
                min-height: 80px;
                padding: 10px;
            }}
        """)
        
        if event.mimeData().hasUrls():
            url = event.mimeData().urls()[0]
            ruta = url.toLocalFile()
            
            # Validar que sea Excel
            if ruta.lower().endswith(('.xlsx', '.xls')):
                self._cargar_archivo_ruta(ruta)
            else:
                self._mostrar_dialogo_error(
                    "Archivo inválido",
                    "❌ Por favor arrastra un archivo Excel (.xlsx o .xls)"
                )
            event.acceptProposedAction()
    
    def generar_plantilla(self):
        """Generar plantilla Excel con columnas requeridas"""
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        
        try:
            # Crear workbook
            wb = Workbook()
            ws = wb.active
            ws.title = "Datos"
            
            # Headers
            headers = ['FOLIO', 'SUBTOTAL', 'IEPS', 'FECHA']
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
                cell.alignment = Alignment(horizontal="center", vertical="center")
            
            # Ejemplo de datos
            ejemplo_datos = [
                [100001, 1000.00, 160.00, "2026-02-24"],
                [100002, 2000.00, 320.00, "2026-02-24"],
                [100003, 500.00, 80.00, "2026-02-24"],
            ]
            
            for row_idx, row_data in enumerate(ejemplo_datos, 2):
                for col_idx, value in enumerate(row_data, 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)
                    cell.alignment = Alignment(horizontal="center", vertical="center")
            
            # Ajustar anchos de columnas
            ws.column_dimensions['A'].width = 12
            ws.column_dimensions['B'].width = 12
            ws.column_dimensions['C'].width = 12
            ws.column_dimensions['D'].width = 15
            
            # Guardar
            archivo_guardado = os.path.expanduser("~/Desktop/plantilla_esclabot.xlsx")
            wb.save(archivo_guardado)
            
            self._mostrar_dialogo_exito(
                "Plantilla generada",
                f"✓ Plantilla creada en:\n\n{archivo_guardado}\n\nPuedes editarla y cargarla en ESCLABOT"
            )
            
            # Intentar abrir con Excel
            import subprocess
            subprocess.Popen(["start", archivo_guardado], shell=True)
            
        except ImportError:
            self._mostrar_dialogo_error(
                "Dependencia faltante",
                "❌ Se requiere 'openpyxl' para generar plantillas\n\nEjecuta: pip install openpyxl"
            )
        except Exception as e:
            self._mostrar_dialogo_error(
                "Error",
                f"❌ Error generando plantilla: {str(e)}"
            )
    
    def _cargar_archivo_ruta(self, ruta):
        """Cargar archivo desde ruta (drag-drop o dialog)"""
        # Mostrar diálogo de progreso
        progress = QProgressDialog(
            "Cargando archivo...",
            None,
            0,
            0,
            self
        )
        progress.setWindowTitle("ESCLABOT-333")
        progress.setStyleSheet(f"""
            QProgressDialog {{
                background-color: {self.colores['card']};
                border: 1px solid {self.colores['border']};
                border-radius: 4px;
            }}
            QLabel {{
                color: {self.colores['text']};
                font-weight: bold;
            }}
        """)
        progress.setCancelButton(None)
        progress.show()
        
        # Crear worker
        self.cargar_worker = CargarArchivoWorker(ruta)
        self.cargar_thread = QThread()
        
        self.cargar_worker.moveToThread(self.cargar_thread)
        self.cargar_worker.completado_signal.connect(lambda df: self._archivo_cargado(df, progress))
        self.cargar_worker.error_signal.connect(lambda err: self._error_cargando(err, progress))
        self.cargar_thread.started.connect(self.cargar_worker.run)
        
        self.cargar_thread.start()
    
    def cargar_archivo(self):
        """Cargar archivo Excel con dialog file"""
        ruta, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar archivo Excel",
            "",
            "Excel (*.xlsx *.xls);;Todos (*.*)"
        )
        
        if ruta:
            self._cargar_archivo_ruta(ruta)
    
    def _archivo_cargado(self, df, progress):
        """Callback cuando se carga el archivo"""
        progress.close()
        
        try:
            # Verificar si existe columna F.EXP. (opcional)
            self.tiene_fecha = 'F. EXP.' in df.columns
            
            # FILTRAR REGISTROS CON IEPS NEGATIVO
            total_original = len(df)
            filas_a_eliminar = []
            
            for idx, row in df.iterrows():
                try:
                    subtotal = self._limpiar_valor_moneda(row['SUBTOTAL']) if 'SUBTOTAL' in row else 0
                    t_impuestos = self._limpiar_valor_moneda(row['T. IMPUESTOS']) if 'T. IMPUESTOS' in row else 0
                    
                    # Calcular IEPS = SUBTOTAL - (T. IMPUESTOS / 0.16)
                    s_total = t_impuestos / 0.16 if t_impuestos != 0 else 0
                    ieps = subtotal - s_total
                    
                    # Si IEPS es negativo, marcar para eliminar
                    if ieps < 0:
                        filas_a_eliminar.append(idx)
                except:
                    pass
            
            # Eliminar las filas con IEPS negativo
            if filas_a_eliminar:
                df = df.drop(filas_a_eliminar)
                df = df.reset_index(drop=True)
                total_eliminados = len(filas_a_eliminar)
                total_restante = len(df)
                
                self.imprimir_consola(f"⚠️  FILTRADO AUTOMÁTICO:")
                self.imprimir_consola(f"   Original: {total_original} folios")
                self.imprimir_consola(f"   Eliminados (IEPS negativo): {total_eliminados} folios")
                self.imprimir_consola(f"   Mantienen: {total_restante} folios")
            
            self.df_datos = df
            nombre_archivo = os.path.basename(self.cargar_worker.ruta)
            self.label_archivo.setText(f"✓ {nombre_archivo} ({len(df)} folios)")
            self.label_archivo.setStyleSheet(f"color: {self.colores['success']};")
            
            # Mostrar DataFrame en terminal (5 primeras filas, todas las columnas)
            print("\n" + "="*80)
            print(f"📊 ARCHIVO CARGADO: {nombre_archivo} ({len(df)} filas)")
            print("="*80)
            print("\n🔍 PRIMERAS 5 FILAS - TODAS LAS COLUMNAS:\n")
            pd.set_option('display.max_columns', None)
            pd.set_option('display.width', None)
            pd.set_option('display.max_colwidth', None)
            print(df.head(5))
            print("\n" + "="*80 + "\n")
            
            self.mostrar_lista_folios()
            self.btn_ejecutar.setEnabled(True)
            self.imprimir_consola(f"✓ Archivo cargado: {nombre_archivo} ({len(df)} folios)")
            self.imprimir_consola(f"✓ Validación completada")
            self.imprimir_consola(f"\n📋 REVISA LOS DATOS EN LA TERMINAL")
            self.imprimir_consola(f"Ahi verás todas las columnas y 5 filas de ejemplo")
            
            self._mostrar_dialogo_exito(
                "Archivo cargado",
                f"✓ Archivo cargado correctamente\n\nTotal de folios: {len(df)}\n✓ Validación completada\n\nRevisa los datos en la TERMINAL\n(Verás todas las columnas)\n\nAhora me dices qué hacer con cada una"
            )
            
        except Exception as e:
            self._mostrar_dialogo_error("Error", f"❌ Error procesando archivo:\n\n{str(e)}")
            self.df_datos = None
        finally:
            self.cargar_thread.quit()
            self.cargar_thread.wait()
    
    def _mostrar_preview_tabla(self, df):
        """Mostrar preview de los datos en tabla"""
        try:
            # Limpiar tabla
            self.tabla_preview.setRowCount(0)
            self.tabla_preview.setColumnCount(0)
            
            # Obtener encabezados
            encabezados = list(df.columns)
            self.tabla_preview.setColumnCount(len(encabezados))
            self.tabla_preview.setHorizontalHeaderLabels(encabezados)
            
            # Mostrar primeras 10 filas
            num_filas = min(10, len(df))
            self.tabla_preview.setRowCount(num_filas)
            
            for row_idx in range(num_filas):
                for col_idx, encabezado in enumerate(encabezados):
                    valor = str(df.iloc[row_idx][encabezado])
                    item = QTableWidgetItem(valor)
                    item.setFont(QFont("Courier", 8))
                    self.tabla_preview.setItem(row_idx, col_idx, item)
            
            # Ajustar tamaño de columnas
            self.tabla_preview.resizeColumnsToContents()
            self.tabla_preview.setVisible(True)
            
        except Exception as e:
            print(f"Error mostrando preview: {e}")
    
    def _error_cargando(self, error, progress):
        """Callback cuando hay error cargando"""
        progress.close()
        self._mostrar_dialogo_error(
            "Error al cargar",
            f"❌ No se pudo cargar el archivo\n\n{error}\n\nVerifica que el archivo sea un Excel válido (.xlsx o .xls)"
        )
        self.cargar_thread.quit()
        self.cargar_thread.wait()
    
    def _mostrar_dialogo_exito(self, titulo, mensaje):
        """Mostrar diálogo de éxito elegante"""
        dialog = QMessageBox(self)
        dialog.setWindowTitle(titulo)
        dialog.setText(mensaje)
        dialog.setIcon(QMessageBox.Information)
        dialog.setStyleSheet(f"""
            QMessageBox {{
                background-color: {self.colores['card']};
            }}
            QMessageBox QLabel {{
                color: {self.colores['text']};
            }}
            QPushButton {{
                background-color: {self.colores['success']};
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 20px;
                font-weight: bold;
                min-width: 60px;
            }}
            QPushButton:hover {{
                background-color: {self._ajustar_color(self.colores['success'], -20)};
            }}
        """)
        dialog.setFont(QFont("Helvetica", 10))
        dialog.exec_()
    
    def _mostrar_dialogo_error(self, titulo, mensaje):
        """Mostrar diálogo de error elegante"""
        dialog = QMessageBox(self)
        dialog.setWindowTitle(titulo)
        dialog.setText(mensaje)
        dialog.setIcon(QMessageBox.Critical)
        dialog.setStyleSheet(f"""
            QMessageBox {{
                background-color: {self.colores['card']};
            }}
            QMessageBox QLabel {{
                color: {self.colores['text']};
            }}
            QPushButton {{
                background-color: {self.colores['danger']};
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 20px;
                font-weight: bold;
                min-width: 60px;
            }}
            QPushButton:hover {{
                background-color: {self._ajustar_color(self.colores['danger'], -20)};
            }}
        """)
        dialog.setFont(QFont("Helvetica", 10))
        dialog.exec_()
    
    def _mostrar_dialogo_error_vibrador(self, titulo, mensaje):
        """Mostrar diálogo de error CON VIBRACIÓN (alerta importante)"""
        dialog = QMessageBox(self)
        dialog.setWindowTitle(titulo)
        dialog.setText(mensaje)
        dialog.setIcon(QMessageBox.Warning)  # Warning icon
        dialog.setStyleSheet(f"""
            QMessageBox {{
                background-color: {self.colores['card']};
                border: 3px solid {self.colores['danger']};
            }}
            QMessageBox QLabel {{
                color: {self.colores['text']};
                font-weight: bold;
            }}
            QPushButton {{
                background-color: {self.colores['danger']};
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 20px;
                font-weight: bold;
                min-width: 80px;
                font-size: 11px;
            }}
            QPushButton:hover {{
                background-color: {self._ajustar_color(self.colores['danger'], -20)};
            }}
        """)
        dialog.setFont(QFont("Helvetica", 11, QFont.Bold))
        
        # Efecto de vibración: mover ventana
        x, y = self.geometry().x(), self.geometry().y()
        for i in range(6):  # 6 vibraciones
            if i % 2 == 0:
                dialog.move(x + 10, y)
            else:
                dialog.move(x - 10, y)
            QApplication.processEvents()
            time.sleep(0.05)
        
        # Volver a posición original
        dialog.move(x, y)
        
        dialog.exec_()
    
    def _limpiar_valor_moneda(self, valor):
        """Convierte valor con formato de moneda a float. Ej: '$1,545.13' -> 1545.13"""
        try:
            if isinstance(valor, str):
                # Eliminar $, espacios y comas
                valor = valor.replace('$', '').replace(',', '').strip()
            return float(valor)
        except:
            return 0.0
    
    def _limpiar_fecha(self, fecha):
        """Convierte fecha de guiones a barras. Ej: '02-02-2026' -> '02/02/2026'"""
        try:
            if isinstance(fecha, str):
                fecha = str(fecha).strip()
                if fecha and fecha != 'nan':
                    # Reemplazar guiones por barras
                    fecha = fecha.replace('-', '/')
                    return fecha
            return ""
        except:
            return ""
    
    def mostrar_lista_folios(self):
        """Mostrar tabla de folios con CLIENTE, FECHA, S.TOTAL, IVA, IEPS, TOTAL"""
        self.lista_folios.setRowCount(0)
        self.lista_folios_items = {}  # Mapeo folio -> row index
        self.lista_folios_datos = {}  # Guardar datos para actualización
        
        if self.df_datos is None or self.df_datos.empty:
            return
        
        num_folios = len(self.df_datos)
        self.label_contador.setText(f"Folios: {num_folios} | Completados: 0")
        
        for idx, row in self.df_datos.iterrows():
            # Extraer datos del Excel
            folio = str(row['FOLIO']).strip() if 'FOLIO' in row else str(idx)
            cliente = str(row['CLIENTE']).strip() if 'CLIENTE' in row else ""
            fecha = self._limpiar_fecha(row['F. EXP.']) if 'F. EXP.' in row else ""
            subtotal = self._limpiar_valor_moneda(row['SUBTOTAL']) if 'SUBTOTAL' in row else 0
            t_impuestos = self._limpiar_valor_moneda(row['T. IMPUESTOS']) if 'T. IMPUESTOS' in row else 0
            
            # Cálculos según las fórmulas:
            # S.TOTAL = T. IMPUESTOS / 0.16
            s_total = t_impuestos / 0.16 if t_impuestos != 0 else 0
            # IVA = T. IMPUESTOS (tal cual)
            iva = t_impuestos
            # IEPS = SUBTOTAL - S.TOTAL
            ieps = subtotal - s_total
            # TOTAL = S.TOTAL + IVA + IEPS
            total = s_total + iva + ieps
            
            # Agregar fila a la tabla
            row_pos = self.lista_folios.rowCount()
            self.lista_folios.insertRow(row_pos)
            
            # Columna 0: CLIENTE
            item_cliente = QTableWidgetItem(cliente)
            item_cliente.setFont(QFont("Arial", 9))
            self.lista_folios.setItem(row_pos, 0, item_cliente)
            
            # Columna 1: FOLIO
            item_folio = QTableWidgetItem(folio)
            item_folio.setFont(QFont("Arial", 9))
            self.lista_folios.setItem(row_pos, 1, item_folio)
            
            # Columna 2: FECHA (F.EXP.)
            item_fecha = QTableWidgetItem(fecha)
            item_fecha.setFont(QFont("Arial", 9))
            self.lista_folios.setItem(row_pos, 2, item_fecha)
            
            # Columna 3: S.TOTAL (T. IMPUESTOS / 0.16)
            item_stotal = QTableWidgetItem(f"${s_total:.2f}")
            item_stotal.setFont(QFont("Arial", 9))
            item_stotal.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.lista_folios.setItem(row_pos, 3, item_stotal)
            
            # Columna 4: IVA (T. IMPUESTOS)
            item_iva = QTableWidgetItem(f"${iva:.2f}")
            item_iva.setFont(QFont("Arial", 9))
            item_iva.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.lista_folios.setItem(row_pos, 4, item_iva)
            
            # Columna 5: IEPS (SUBTOTAL - S.TOTAL)
            item_ieps = QTableWidgetItem(f"${ieps:.2f}")
            item_ieps.setFont(QFont("Arial", 9))
            item_ieps.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.lista_folios.setItem(row_pos, 5, item_ieps)
            
            # Columna 6: TOTAL (S.TOTAL + IVA + IEPS)
            item_total = QTableWidgetItem(f"${total:.2f}")
            item_total.setFont(QFont("Arial", 9))
            item_total.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.lista_folios.setItem(row_pos, 6, item_total)
            
            # Guardar referencias
            self.lista_folios_items[folio] = row_pos
            self.lista_folios_datos[folio] = {
                'cliente': cliente,
                'fecha': fecha,
                'subtotal': subtotal,
                't_impuestos': t_impuestos,
                's_total': s_total,
                'iva': iva,
                'ieps': ieps,
                'total': total
            }
    
    def actualizar_folio_en_lista(self, folio, estado='procesado', error=False):
        """Actualizar folio en tabla con estado (cambiar color de fila)"""
        folio_str_key = str(folio).strip()
        if folio_str_key not in self.lista_folios_items:
            return
        
        row_pos = self.lista_folios_items[folio_str_key]
        
        # Cambiar color de la fila según estado
        if error:
            color = QColor(self.colores['danger'])
            color.setAlpha(100)
        elif estado == 'procesado':
            color = QColor(self.colores['success'])
            color.setAlpha(100)
        else:
            color = QColor(self.colores['warning'])
            color.setAlpha(100)
        
        # Aplicar color a todas las celdas de la fila
        for col in range(self.lista_folios.columnCount()):
            item = self.lista_folios.item(row_pos, col)
            if item:
                item.setBackground(color)
    
    def iniciar_sesion(self):
        """Iniciar sesión"""
        if self.sesion_iniciada:
            self._mostrar_dialogo_exito("Sesión activa", "✓ Ya tienes una sesión activa")
            return
        
        self.btn_login.setEnabled(False)
        self.imprimir_consola("⏳ Configurando navegador...")
        
        # Usar QThread en lugar de threading.Thread para mejor integración con PyQt5
        self.auth_thread = QThread()
        
        try:
            # Crear opciones de Chrome
            opciones = webdriver.ChromeOptions()
            opciones.add_argument('--disable-blink-features=AutomationControlled')
            opciones.add_argument('--start-maximized')
            opciones.add_argument('--no-sandbox')
            opciones.add_argument('--disable-dev-shm-usage')
            opciones.add_argument('--disable-gpu')
            opciones.add_argument('--disable-web-resources')
            
            # Crear driver
            servicio = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=servicio, options=opciones)
            self.driver.set_page_load_timeout(30)
            self.driver.set_script_timeout(15)
            self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': 'Object.defineProperty(navigator, "webdriver", {get: () => false})'
            })
            
            # Crear worker de autenticación
            self.auth_worker = AuthWorker(self.driver)
            self.auth_worker.moveToThread(self.auth_thread)
            
            # Conectar signals
            self.auth_thread.started.connect(self.auth_worker.run)
            self.auth_worker.mostrar_dialogo_signal.connect(self._mostrar_dialogo_autenticacion)
            self.auth_worker.error_signal.connect(self._autenticacion_error)
            self.auth_worker.log_signal.connect(self.imprimir_consola)
            
            # Iniciar thread
            self.auth_thread.start()
            
        except Exception as e:
            self.imprimir_consola(f"✗ Error configurando navegador: {str(e)}")
            self.btn_login.setEnabled(True)
            self._mostrar_dialogo_error(
                "Error de configuración",
                f"❌ No se pudo configurar el navegador\n\n{str(e)}"
            )
    
    def _mostrar_dialogo_autenticacion(self):
        """Muestra diálogo de autenticación en el thread principal"""
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Autenticación - ESCLABOT-333")
        dialog.setText("🔐 Inicia sesión en Contalink\n\nSe ha abierto el navegador. Por favor:\n\n1. Inicia sesión con tus credenciales\n2. Navega a la lista de facturas\n3. Haz clic en OK cuando estés listo")
        dialog.setIcon(QMessageBox.Information)
        dialog.setStyleSheet(f"""
            QMessageBox {{
                background-color: {self.colores['card']};
            }}
            QMessageBox QLabel {{
                color: {self.colores['text']};
            }}
            QPushButton {{
                background-color: {self.colores['primary']};
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 20px;
                font-weight: bold;
                min-width: 60px;
            }}
            QPushButton:hover {{
                background-color: {self._ajustar_color(self.colores['primary'], -20)};
            }}
        """)
        dialog.setFont(QFont("Helvetica", 10))
        resultado = dialog.exec_()
        
        if resultado == QMessageBox.Ok:
            self._autenticacion_exitosa(self.driver.current_window_handle)
    
    def _autenticacion_exitosa(self, window_handle):
        """Maneja autenticación exitosa"""
        self.sesion_iniciada = True
        self.ventana_principal_id = window_handle
        
        self.imprimir_consola("✓ Sesión iniciada correctamente")
        self.btn_login.setEnabled(True)
        self.btn_login.setText("✓ CONECTADO")
        self.btn_login.setStyleSheet(self._get_estilo_boton(self.colores['success']))
        self.btn_cargar.setEnabled(True)
        
        self._mostrar_dialogo_exito(
            "Conectado",
            "✓ Sesión iniciada correctamente\n\nAhora puedes cargar archivos y ejecutar la automatización"
        )
        
        if self.auth_thread:
            self.auth_thread.quit()
    
    def _autenticacion_error(self, mensaje_error):
        """Maneja error de autenticación"""
        self.imprimir_consola(f"✗ Error: {mensaje_error}")
        self.btn_login.setEnabled(True)
        
        try:
            if self.driver:
                self.driver.quit()
                self.driver = None
        except:
            pass
        
        if self.auth_thread:
            self.auth_thread.quit()
        
        self._mostrar_dialogo_error(
            "Error de conexión",
            f"❌ No se pudo conectar a Contalink\n\n{mensaje_error}\n\nVerifica tu conexión a internet"
        )
    
    def _iniciar_sesion_thread(self):
        """Thread para iniciar sesión (DEPRECATED - usar iniciar_sesion)"""
        pass
    
    def pausar_bot(self):
        """Pausar/reanudar bot"""
        self.pausado_ref['valor'] = not self.pausado_ref['valor']
        
        if self.pausado_ref['valor']:
            self.btn_pausa.setText("⏯ REANUDAR")
            self.btn_reiniciar.setEnabled(True)
            self.imprimir_consola("● PAUSADO - Puedes reanudar o reiniciar")
        else:
            self.btn_pausa.setText("⏸ PAUSA")
            self.btn_reiniciar.setEnabled(False)
            self.imprimir_consola("● REANUDADO")
    
    def reiniciar_bot(self):
        """Reiniciar bot desde el principio"""
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Reiniciar ESCLABOT-333")
        dialog.setText("⚠️ ¿Deseas reiniciar el bot?\n\nSe volverá a procesar desde el primer folio.")
        dialog.setIcon(QMessageBox.Question)
        dialog.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        dialog.setStyleSheet(f"""
            QMessageBox {{
                background-color: {self.colores['card']};
            }}
            QMessageBox QLabel {{
                color: {self.colores['text']};
            }}
            QPushButton {{
                background-color: {self.colores['primary']};
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 20px;
                font-weight: bold;
                min-width: 60px;
            }}
            QPushButton:hover {{
                background-color: {self._ajustar_color(self.colores['primary'], -20)};
            }}
        """)
        dialog.setFont(QFont("Helvetica", 10))
        
        if dialog.exec_() == QMessageBox.Yes:
            # Señalizar detener al worker actual
            self.pausado_ref['detener'] = True
            self.pausado_ref['valor'] = False
            # Detener worker actual
            if self.worker_thread and self.worker_thread.isRunning():
                self.worker_thread.quit()
                self.worker_thread.wait()
            
            # Resetear estado
            self.bot_ejecutandose = False
            self.pausado_ref['valor'] = False
            self.pausado_ref['detener'] = False
            self.btn_pausa.setText("⏸ PAUSA")
            self.btn_pausa.setEnabled(False)
            self.btn_reiniciar.setEnabled(False)
            self.btn_ejecutar.setEnabled(True)
            
            # Limpiar lista de folios y reintentar
            self.mostrar_lista_folios()
            self.imprimir_consola("🔄 Bot reiniciado - Listo para ejecutar nuevamente")
            
            # Ejecutar de nuevo
            self.ejecutar_cambio_ieps()
    
    def ejecutar_cambio_ieps(self):
        """Ejecutar cambio IEPS usando datos de la tabla"""
        if not self.sesion_iniciada:
            self._mostrar_dialogo_error("Advertencia", "⚠️ Por favor inicia sesión primero")
            return
        
        if self.df_datos is None or self.df_datos.empty:
            self._mostrar_dialogo_error("Advertencia", "⚠️ Por favor carga un archivo primero")
            return
        
        if not self.lista_folios_datos or len(self.lista_folios_datos) == 0:
            self._mostrar_dialogo_error("Advertencia", "⚠️ No hay datos en la tabla para procesar")
            return
        
        if self.bot_ejecutandose:
            self._mostrar_dialogo_error("Información", "ℹ️ La automatización ya está en ejecución")
            return
        
        # Actualizar DataFrame original con valores de la tabla (FOLIO, IEPS, SUBTOTAL)
        df_procesamiento = self.df_datos.copy()
        for idx, row in df_procesamiento.iterrows():
            folio_original = str(row['FOLIO']).strip()
            
            # Buscar este folio en los datos de la tabla
            for folio_tabla, datos_tabla in self.lista_folios_datos.items():
                if folio_tabla == folio_original:
                    # Actualizar solo FOLIO, IEPS y SUBTOTAL
                    df_procesamiento.at[idx, 'FOLIO'] = folio_tabla
                    df_procesamiento.at[idx, 'IEPS'] = datos_tabla['ieps']
                    df_procesamiento.at[idx, 'SUBTOTAL'] = datos_tabla['subtotal']
                    break
        
        self.bot_ejecutandose = True
        self.btn_ejecutar.setEnabled(False)
        self.btn_pausa.setEnabled(True)
        self.pausado_ref['valor'] = False
        self.pausado_ref['detener'] = False
        self.imprimir_consola("▶ INICIANDO CAMBIO DE IEPS")
        self.imprimir_consola(f"📊 Procesando {len(df_procesamiento)} folios desde la tabla")
        
        self.worker = WorkerThread(self.driver, df_procesamiento, self.pausado_ref, self.ventana_principal_id)
        self.worker_thread = QThread()
        
        self.worker.moveToThread(self.worker_thread)
        self.worker.log_signal.connect(self.imprimir_consola_slot)
        self.worker.progreso_signal.connect(self.actualizar_progreso)
        self.worker.folio_signal.connect(self.actualizar_folio_en_lista)
        self.worker.completado_signal.connect(self._automatizacion_completa)
        self.worker.error_signal.connect(self._automatizacion_error)
        self.worker_thread.started.connect(self.worker.run)
        
        self.worker_thread.start()
    
    def imprimir_consola(self, mensaje):
        """Imprimir en consola"""
        ts = datetime.now().strftime("%H:%M:%S")
        texto = f"[{ts}] {mensaje}"
        
        self.texto_consola.append(texto)
        
        # Auto-scroll al final
        self.texto_consola.verticalScrollBar().setValue(
            self.texto_consola.verticalScrollBar().maximum()
        )
    
    def imprimir_consola_slot(self, mensaje):
        """Slot para imprimir consola"""
        self.imprimir_consola(mensaje)
    
    def actualizar_progreso(self, porcentaje, num_folio, total_folios):
        """Actualizar progreso"""
        self.label_contador.setText(f"Folios: {total_folios} | Completados: {num_folio}")
    
    def _automatizacion_completa(self):
        """Cuando automatización se completa"""
        self.bot_ejecutandose = False
        self.btn_ejecutar.setEnabled(True)
        self.btn_pausa.setEnabled(False)
        self.pausado_ref['detener'] = False
        self.pausado_ref['valor'] = False
        self.imprimir_consola("✓ AUTOMATIZACIÓN COMPLETADA")
        
        self._mostrar_dialogo_exito(
            "Éxito",
            "✓ ¡Automatización completada exitosamente!\n\nTodos los folios han sido procesados"
        )
        
        self.worker_thread.quit()
        self.worker_thread.wait()
    
    def _automatizacion_error(self, error):
        """Cuando hay error en automatización"""
        self.bot_ejecutandose = False
        self.btn_ejecutar.setEnabled(True)
        self.btn_pausa.setEnabled(True)
        self.btn_reiniciar.setEnabled(True)
        self.pausado_ref['valor'] = True
        self.pausado_ref['detener'] = False
        self.btn_pausa.setText("⏯ REANUDAR")
        self.imprimir_consola(f"✗ ERROR: {error}")
        self.imprimir_consola("● BOT PAUSADO AUTOMÁTICAMENTE - Puedes reanudar o Reiniciar")
        
        self._mostrar_dialogo_error(
            "Error en automatización",
            f"❌ Ocurrió un error durante la automatización\n\n{error}\n\n✓ El bot se ha pausado automáticamente\n✓ Puedes REANUDAR para continuar o REINICIAR para comenzar de nuevo"
        )
        
        self.worker_thread.quit()
        self.worker_thread.wait()
    
    def _limpiar_recursos(self):
        """Limpiar todos los recursos antes de cerrar"""
        try:
            # Señalizar que se debe detener
            self.pausado_ref['detener'] = True
            self.pausado_ref['valor'] = False
            self.bot_ejecutandose = False
            time.sleep(0.5)
            
            # Cerrar todos los threads activos
            threads_a_cerrar = [
                ('worker_thread', self.worker_thread),
                ('auth_thread', self.auth_thread),
                ('cargar_thread', self.cargar_thread),
            ]
            
            for nombre_thread, thread in threads_a_cerrar:
                if thread and isinstance(thread, QThread):
                    if thread.isRunning():
                        thread.quit()
                        # Esperar a que se cierre (máximo 3 segundos)
                        if not thread.wait(3000):
                            print(f"[WARN] {nombre_thread} no se cerró en tiempo")
            
            # Cerrar driver de Selenium
            if self.driver:
                try:
                    self.driver.quit()
                except:
                    pass
            
            self.driver = None
            self.sesion_iniciada = False
            print("[CLEAN] Recursos limpiados correctamente")
        except Exception as e:
            print(f"[CLEAN] Error durante limpieza: {str(e)[:40]}")
    
    def closeEvent(self, event):
        """Cerrar aplicación de forma segura"""
        try:
            print("[CLOSE] Iniciando cierre seguro del bot...")
            self._limpiar_recursos()
            print("[CLOSE] Bot cerrado correctamente ✓")
            event.accept()
        except Exception as e:
            print(f"[ERROR] Error en closeEvent: {str(e)}")
            event.accept()


def main():
    app = QApplication(sys.argv)
    ventana = EsclaBot333()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
