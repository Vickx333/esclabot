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
    QDialog, QProgressDialog
)
from PyQt5.QtCore import Qt, pyqtSignal, QObject, QThread, QTimer, QMetaObject, Q_ARG
from PyQt5.QtGui import QFont, QColor, QIcon, QPixmap

script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, script_dir)
sys.path.insert(0, os.path.dirname(script_dir))

from config.colores import COLORES
from utils.helpers import sleep_inteligente, mostrar_ventana_personalizada
from flujos.cambio_ieps.controller import CambioIepsController
from flujos.pago_clientes.controller import PagoClientesController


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
        self.bot_ejecutandose = False
        self.pausado_ref = {'valor': False}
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
            "Gestión automática de pagos a clientes",
            ["✓ Procesamiento de pagos", "✓ Validación de montos", "✓ Reportes", "✓ Auditoría"],
            self.colores['accent'],
            1
        )
        
        cards_layout.addWidget(card1)
        cards_layout.addWidget(card2)
        layout.addLayout(cards_layout)
        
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
            "Selecciona archivo Excel"
        )
        
        btn_frame = QHBoxLayout()
        self.btn_cargar = QPushButton("📁 CARGAR ARCHIVO")
        self.btn_cargar.setFont(QFont("Helvetica", 9, QFont.Bold))
        self.btn_cargar.setStyleSheet(self._get_estilo_boton(self.colores['primary']))
        self.btn_cargar.clicked.connect(self.cargar_archivo)
        
        self.label_archivo = QLabel("[SIN ARCHIVO]")
        self.label_archivo.setFont(QFont("Helvetica", 9))
        self.label_archivo.setStyleSheet(f"color: {self.colores['text_light']};")
        
        btn_frame.addWidget(self.btn_cargar)
        btn_frame.addWidget(self.label_archivo, 1)
        paso2_group.layout().addLayout(btn_frame)
        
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
        
        self.lista_folios = QListWidget()
        self.lista_folios.setStyleSheet(f"""
            QListWidget {{
                background-color: {self.colores['bg']};
                border: 1px solid {self.colores['border']};
                border-radius: 4px;
            }}
        """)
        self.lista_folios.setMaximumHeight(150)
        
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
    
    def cargar_archivo(self):
        """Cargar archivo Excel en thread separado"""
        if not self.sesion_iniciada:
            self._mostrar_dialogo_error("Advertencia", "⚠️ Por favor inicia sesión primero\n\nDebes conectarte a Contalink antes de cargar archivos")
            return
        
        ruta, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar archivo Excel",
            "",
            "Excel (*.xlsx *.xls);;Todos (*.*)"
        )
        
        if ruta:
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
    
    def _archivo_cargado(self, df, progress):
        """Callback cuando se carga el archivo"""
        progress.close()
        
        try:
            requeridas = ['FOLIO', 'SUBTOTAL', 'IEPS']
            faltantes = [c for c in requeridas if c not in df.columns]
            
            if faltantes:
                self._mostrar_dialogo_error(
                    "Columnas faltantes",
                    f"❌ Faltan las siguientes columnas:\n\n{chr(10).join(faltantes)}\n\nAsegúrate de que el archivo tenga las columnas requeridas"
                )
                return
            
            # VALIDAR QUE IEPS NO SEA MAYOR QUE SUBTOTAL
            folios_invalidos = []
            for idx, row in df.iterrows():
                try:
                    folio = int(row['FOLIO']) if 'FOLIO' in row else idx
                    subtotal = float(row['SUBTOTAL']) if 'SUBTOTAL' in row else 0
                    ieps = float(row['IEPS']) if 'IEPS' in row else 0
                    
                    if ieps > subtotal:
                        folios_invalidos.append({
                            'folio': folio,
                            'subtotal': subtotal,
                            'ieps': ieps,
                            'fila': idx + 2  # +2 porque fila 1 es header
                        })
                except:
                    pass
            
            # Si hay folios inválidos, mostrar alerta vibrante
            if folios_invalidos:
                mensaje = "❌ ERROR EN ARCHIVO\n\n"
                mensaje += "IEPS NO PUEDE SER MAYOR QUE SUBTOTAL\n\n"
                mensaje += "Folios con error:\n"
                for item in folios_invalidos[:5]:  # Mostrar máximo 5
                    mensaje += f"  • Folio {item['folio']}: IEPS ${item['ieps']:.2f} > SUBTOTAL ${item['subtotal']:.2f} (Fila {item['fila']})\n"
                
                if len(folios_invalidos) > 5:
                    mensaje += f"  ... y {len(folios_invalidos) - 5} más\n"
                
                mensaje += "\n📝 Por favor corrige los valores y carga el archivo de nuevo"
                
                self._mostrar_dialogo_error_vibrador(
                    "Error de Validación",
                    mensaje
                )
                return
            
            self.df_datos = df
            nombre_archivo = os.path.basename(self.cargar_worker.ruta)
            self.label_archivo.setText(f"✓ {nombre_archivo}")
            self.label_archivo.setStyleSheet(f"color: {self.colores['success']};")
            
            self.mostrar_lista_folios()
            self.btn_ejecutar.setEnabled(True)
            self.imprimir_consola(f"✓ Archivo cargado: {nombre_archivo} ({len(df)} folios)")
            self.imprimir_consola(f"✓ Validación: Todos los IEPS ≤ SUBTOTAL")
            
            self._mostrar_dialogo_exito(
                "Archivo cargado",
                f"✓ Archivo cargado correctamente\n\nTotal de folios: {len(df)}\n✓ Validación de IEPS completada\n\nAhora puedes ejecutar la automatización"
            )
            
        except Exception as e:
            self._mostrar_dialogo_error("Error", f"❌ Error procesando archivo:\n\n{str(e)}")
            self.df_datos = None
        finally:
            self.cargar_thread.quit()
            self.cargar_thread.wait()
    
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
    
    def mostrar_lista_folios(self):
        """Mostrar lista de folios con SUBTOTAL e IEPS"""
        self.lista_folios.clear()
        self.lista_folios_items = {}
        self.lista_folios_datos = {}  # Guardar datos para actualización
        
        if self.df_datos is None or self.df_datos.empty:
            return
        
        total = len(self.df_datos)
        self.label_contador.setText(f"Folios: {total} | Completados: 0")
        
        for idx, row in self.df_datos.iterrows():
            folio = int(row['FOLIO']) if 'FOLIO' in row else idx
            subtotal = float(row['SUBTOTAL']) if 'SUBTOTAL' in row else 0
            ieps = float(row['IEPS']) if 'IEPS' in row else 0
            
            # Formato: [#] Folio | SUBTOTAL | IEPS
            texto = f"  ◾ [{idx+1:2d}] {folio:6d} | ${subtotal:10.2f} | ${ieps:10.2f}"
            
            item = QListWidgetItem(texto)
            item.setFont(QFont("Courier", 8))  # Monospace para alineación
            item.setForeground(QColor(self.colores['text_light']))
            
            self.lista_folios.addItem(item)
            self.lista_folios_items[folio] = item
            self.lista_folios_datos[folio] = {'subtotal': subtotal, 'ieps': ieps}
    
    def actualizar_folio_en_lista(self, folio, estado='procesado', error=False):
        """Actualizar folio en lista con estado"""
        if folio not in self.lista_folios_items:
            return
        
        item = self.lista_folios_items[folio]
        datos = self.lista_folios_datos.get(folio, {'subtotal': 0, 'ieps': 0})
        subtotal = datos['subtotal']
        ieps = datos['ieps']
        
        # Actualizar texto con datos de SUBTOTAL e IEPS
        if error:
            texto = f"  ✗ {folio:6d} | ${subtotal:10.2f} | ${ieps:10.2f} [ERROR]"
            item.setForeground(QColor(self.colores['danger']))
        elif estado == 'procesado':
            texto = f"  ✓ {folio:6d} | ${subtotal:10.2f} | ${ieps:10.2f} [OK]"
            item.setForeground(QColor(self.colores['success']))
        else:
            texto = f"  ⟳ {folio:6d} | ${subtotal:10.2f} | ${ieps:10.2f} [...]"
            item.setForeground(QColor(self.colores['warning']))
        
        item.setText(texto)
    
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
            # Detener worker actual
            if self.worker_thread and self.worker_thread.isRunning():
                self.worker_thread.quit()
                self.worker_thread.wait()
            
            # Resetear estado
            self.bot_ejecutandose = False
            self.pausado_ref['valor'] = False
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
        """Ejecutar cambio IEPS - FUNCIONALIDAD ÍNTEGRA PRESERVADA"""
        if not self.sesion_iniciada:
            self._mostrar_dialogo_error("Advertencia", "⚠️ Por favor inicia sesión primero")
            return
        
        if self.df_datos is None or self.df_datos.empty:
            self._mostrar_dialogo_error("Advertencia", "⚠️ Por favor carga un archivo primero")
            return
        
        if self.bot_ejecutandose:
            self._mostrar_dialogo_error("Información", "ℹ️ La automatización ya está en ejecución")
            return
        
        self.bot_ejecutandose = True
        self.btn_ejecutar.setEnabled(False)
        self.btn_pausa.setEnabled(True)
        self.pausado_ref['valor'] = False
        self.imprimir_consola("▶ INICIANDO CAMBIO DE IEPS")
        
        self.worker = WorkerThread(self.driver, self.df_datos, self.pausado_ref, self.ventana_principal_id)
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
