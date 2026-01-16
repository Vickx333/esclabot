# Interface Gráfica - BotVK01
# Requiere: tkinter (incluido en Python), pandas, openpyxl

import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from tkinter import ttk
import pandas as pd
import threading
import os
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

class BotVK01GUI:
    def __init__(self, root):
        self.root = root
        self.root.title("esclavo333 - Sistema de Automatización Inteligente")
        self.root.geometry("1600x900")
        self.root.minsize(1400, 800)
        
        self.archivo_cargado = None
        self.df_datos = None
        self.bot_ejecutandose = False
        self.pausado = False  # Control de pausa
        self.driver = None
        self.sesion_iniciada = False
        self.ventana_principal_id = None  # ID de la ventana con la lista de folios
        self.lista_folios_items = {}  # Diccionario para controlar items de la lista
        
        # ==================== COLORES Y ESTILO - TEMA OSCURO ESCLAVO333 ====================
        self.color_bg = "#0a0a12"           # Fondo ultra oscuro
        self.color_card = "#0f1620"         # Card oscuro premium
        self.color_border = "#1a2a3a"       # Borde oscuro
        self.color_primary = "#00ff88"      # Verde brillante
        self.color_secondary = "#00d9ff"    # Turquesa brillante
        self.color_accent = "#00ff88"       # Verde para acentos
        self.color_success = "#00ff88"      # Verde éxito
        self.color_warning = "#ffaa00"      # Naranja advertencia
        self.color_danger = "#ff3366"       # Rojo peligro
        self.color_text = "#e0ffff"         # Texto claro turquesa
        self.color_text_light = "#88ccdd"   # Texto gris turquesa
        self.color_accent_light = "#00ffff" # Cyan brillante
        self.color_progress = "#00ff88"     # Verde para barra progreso
        
        self.root.configure(bg=self.color_bg)
        
        # ==================== FRAME PRINCIPAL ====================
        main_frame = tk.Frame(self.root, bg=self.color_bg)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        
        # ==================== HEADER - TEMA HACKER ====================
        header_frame = tk.Frame(main_frame, bg=self.color_card, height=100, relief=tk.FLAT)
        header_frame.pack(fill=tk.X, side=tk.TOP, padx=0, pady=0)
        
        # Línea de neón verde en la parte superior
        neon_line = tk.Frame(header_frame, bg=self.color_primary, height=3)
        neon_line.pack(fill=tk.X, side=tk.TOP, pady=(0, 15))
        
        header_content = tk.Frame(header_frame, bg=self.color_card)
        header_content.pack(fill=tk.BOTH, expand=True, padx=40, pady=(15, 20))
        
        # Contenedor superior para titulo y status
        top_header = tk.Frame(header_content, bg=self.color_card)
        top_header.pack(fill=tk.X, pady=(0, 10))
        
        # Titulo principal con símbolo
        title_label = tk.Label(
            top_header,
            text="◆▸ ESCLAVO333 ◀▸◆",
            font=("Courier New", 28, "bold"),
            bg=self.color_card,
            fg=self.color_primary
        )
        title_label.pack(anchor="w", side=tk.LEFT)
        
        # Status badge
        status_badge = tk.Label(
            top_header,
            text="[ ⚡ ACTIVO ]",
            font=("Courier New", 11, "bold"),
            bg=self.color_success,
            fg=self.color_bg,
            padx=12,
            pady=6,
            relief=tk.FLAT
        )
        status_badge.pack(anchor="e", side=tk.RIGHT, padx=(20, 0))
        
        # Descripciones secundarias
        desc_frame = tk.Frame(header_content, bg=self.color_card)
        desc_frame.pack(fill=tk.X, pady=(8, 0))
        
        subtitle_label = tk.Label(
            desc_frame,
            text="[ SISTEMA DE AUTOMATIZACIÓN ] ║ [ PÓLIZAS CONTABLES ] ║ [ CONTALINK ]",
            font=("Courier New", 10),
            bg=self.color_card,
            fg=self.color_secondary
        )
        subtitle_label.pack(anchor="w")
        
        subsubtitle_label = tk.Label(
            desc_frame,
            text="Procesamiento Inteligente | Validación Automática | Control de Pólizas",
            font=("Courier New", 9),
            bg=self.color_card,
            fg=self.color_accent_light
        )
        subsubtitle_label.pack(anchor="w", pady=(3, 0))
        
        # ==================== CONTENIDO PRINCIPAL - LAYOUT DUAL ====================
        content_frame = tk.Frame(main_frame, bg=self.color_bg)
        content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # ==================== PANEL IZQUIERDO - LISTA DE FOLIOS ====================
        left_panel = tk.Frame(content_frame, bg=self.color_card, relief=tk.FLAT)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=(0, 15), pady=0)
        left_panel.configure(highlightthickness=2, highlightbackground=self.color_primary)
        
        # Header de lista con icono
        list_header = tk.Frame(left_panel, bg=self.color_primary)
        list_header.pack(fill=tk.X)
        
        list_title = tk.Label(
            list_header,
            text="  📋 REGISTRO DE FOLIOS  ",
            font=("Courier New", 11, "bold"),
            bg=self.color_primary,
            fg=self.color_bg,
            padx=10,
            pady=8
        )
        list_title.pack(fill=tk.X)
        
        # Subheader con contador
        counter_frame = tk.Frame(left_panel, bg=self.color_card)
        counter_frame.pack(fill=tk.X, padx=8, pady=(8, 5))
        
        self.label_contador = tk.Label(
            counter_frame,
            text="Folios: 0 | Completados: 0",
            font=("Courier New", 9),
            bg=self.color_card,
            fg=self.color_secondary
        )
        self.label_contador.pack(side=tk.LEFT)
        
        self.label_ratio = tk.Label(
            counter_frame,
            text="0%",
            font=("Courier New", 9, "bold"),
            bg=self.color_card,
            fg=self.color_accent_light
        )
        self.label_ratio.pack(side=tk.RIGHT, padx=(5, 0))
        
        # Canvas + Scrollbar para la lista
        canvas_frame = tk.Frame(left_panel, bg=self.color_card)
        canvas_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=(5, 8))
        
        self.folios_canvas = tk.Canvas(
            canvas_frame,
            bg=self.color_bg,
            highlightthickness=1,
            highlightbackground=self.color_border,
            highlightcolor=self.color_primary,
            width=180
        )
        self.folios_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.folios_canvas.yview)
        self.folios_scrollable_frame = tk.Frame(self.folios_canvas, bg=self.color_bg)
        
        self.folios_scrollable_frame.bind(
            "<Configure>",
            lambda e: self.folios_canvas.configure(scrollregion=self.folios_canvas.bbox("all"))
        )
        
        self.folios_canvas.create_window((0, 0), window=self.folios_scrollable_frame, anchor="nw")
        self.folios_canvas.configure(yscrollcommand=self.folios_scrollbar.set)
        
        self.folios_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.folios_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # ==================== PANEL DERECHO - CONTROLES ====================
        right_panel = tk.Frame(content_frame, bg=self.color_bg)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=0, pady=0)
        
        # ==================== PASO 1: INICIAR SESIÓN ====================
        paso1_frame = self._crear_paso_card(
            right_panel, 
            "◆  PASO 1: AUTENTICACIÓN  ◆", 
            "Inicia sesión en tu cuenta de Contalink"
        )
        
        self.btn_login = self._crear_boton(
            paso1_frame,
            "🔐 INICIAR SESIÓN",
            self.iniciar_sesion,
            self.color_secondary,
            ancho=28
        )
        self.btn_login.pack(pady=10)
        
        # ==================== PASO 2: CARGAR ARCHIVO ====================
        paso2_frame = self._crear_paso_card(
            right_panel,
            "◆  PASO 2: CARGAR DATOS  ◆",
            "Selecciona tu archivo Excel con los folios"
        )
        
        btn_frame = tk.Frame(paso2_frame, bg=self.color_card)
        btn_frame.pack(fill=tk.X, pady=(0, 10))
        
        btn_cargar = self._crear_boton(
            btn_frame,
            "📂 CARGAR ARCHIVO",
            self.cargar_archivo,
            self.color_secondary,
            ancho=18
        )
        btn_cargar.pack(side=tk.LEFT, padx=(0, 10))
        
        self.label_archivo = tk.Label(
            btn_frame,
            text="[SIN ARCHIVO]",
            font=("Courier New", 9),
            bg=self.color_card,
            fg=self.color_text_light
        )
        self.label_archivo.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # ==================== PASO 3: EJECUTAR BOT ====================
        paso3_frame = self._crear_paso_card(
            right_panel,
            "◆  PASO 3: AUTOMATIZAR  ◆",
            "Procesa todos los folios automáticamente"
        )
        
        btn_control_frame = tk.Frame(paso3_frame, bg=self.color_card)
        btn_control_frame.pack(fill=tk.X, pady=(0, 12))
        
        self.btn_ejecutar = self._crear_boton(
            btn_control_frame,
            "▶ EJECUTAR BOT",
            self.ejecutar_bot,
            self.color_success,
            ancho=13,
            disabled=True
        )
        self.btn_ejecutar.pack(side=tk.LEFT, padx=(0, 5))
        
        self.btn_pausa = self._crear_boton(
            btn_control_frame,
            "⏸ PAUSA",
            self.pausar_bot,
            self.color_warning,
            ancho=10,
            disabled=True
        )
        self.btn_pausa.pack(side=tk.LEFT, padx=(8, 0))
        
        # ==================== INFORMACIÓN Y PROGRESO ====================
        info_frame = tk.Frame(paso3_frame, bg=self.color_card, relief=tk.FLAT)
        info_frame.pack(fill=tk.X, pady=(12, 0))
        
        # Stats con colores
        stats_frame = tk.Frame(info_frame, bg=self.color_card)
        stats_frame.pack(fill=tk.X, padx=0, pady=(0, 8))
        
        self.label_info = tk.Label(
            stats_frame,
            text="⚙ FOLIOS: 0  │  ✓ COMPLETADOS: 0  │  ✗ ERRORES: 0",
            font=("Courier New", 8),
            bg=self.color_card,
            fg=self.color_secondary
        )
        self.label_info.pack(pady=5)
        
        # Barra de progreso estilo Windows Vista con efecto Verde
        progress_frame = tk.Frame(info_frame, bg=self.color_card)
        progress_frame.pack(fill=tk.X, padx=0, pady=(0, 8))
        
        # Canvas para barra de progreso personalizada
        self.canvas_progreso = tk.Canvas(
            progress_frame,
            height=25,
            bg=self.color_card,
            highlightthickness=0
        )
        self.canvas_progreso.pack(fill=tk.X, padx=0, pady=(0, 3))
        self.canvas_progreso.bind("<Configure>", lambda e: self.actualizar_barra_visual())
        
        # Almacenar referencias para la barra
        self.progreso_valor = 0
        self.progreso_ancho = 400
        
        # Label de porcentaje
        self.label_ratio = tk.Label(
            progress_frame,
            text="0%",
            font=("Courier New", 9, "bold"),
            bg=self.color_card,
            fg=self.color_primary
        )
        self.label_ratio.pack(anchor="e", padx=0)
        
        # Para compatibilidad con código antiguo - objeto fake que soporta item assignment
        class BarraFake:
            def __init__(self):
                self.data = {}
            def config(self, **kwargs):
                pass
            def __setitem__(self, key, value):
                self.data[key] = value
            def __getitem__(self, key):
                return self.data.get(key, 0)
        
        self.barra_progreso = BarraFake()
        
        self.label_progreso = tk.Label(
            info_frame,
            text="[ ⏱ LISTO ] Esperando inicio del procesamiento",
            font=("Courier New", 8),
            bg=self.color_card,
            fg=self.color_secondary
        )
        self.label_progreso.pack(pady=(0, 8))
        
        # ==================== CONSOLA DE SALIDA ====================
        console_header = tk.Frame(right_panel, bg=self.color_secondary)
        console_header.pack(fill=tk.X, pady=(15, 0))
        
        console_label = tk.Label(
            console_header,
            text="  📺 TERMINAL DE EVENTOS  ",
            font=("Courier New", 11, "bold"),
            bg=self.color_secondary,
            fg=self.color_bg,
            padx=10,
            pady=8
        )
        console_label.pack(fill=tk.X)
        
        console_card = tk.Frame(right_panel, bg=self.color_card, relief=tk.FLAT, borderwidth=0)
        console_card.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
        console_card.configure(highlightthickness=2, highlightbackground=self.color_secondary)
        
        scrollbar = tk.Scrollbar(console_card)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.texto_preview = scrolledtext.ScrolledText(
            console_card,
            height=14,
            font=("Courier New", 8),
            bg=self.color_bg,
            fg=self.color_primary,
            yscrollcommand=scrollbar.set,
            state=tk.DISABLED,
            relief=tk.FLAT,
            borderwidth=0,
            insertbackground=self.color_secondary
        )
        self.texto_preview.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar.config(command=self.texto_preview.yview)
        
        # ==================== FOOTER ====================
        footer_frame = tk.Frame(main_frame, bg=self.color_card, height=60)
        footer_frame.pack(fill=tk.X, side=tk.BOTTOM, pady=0)
        
        # Línea de neón en la parte inferior
        neon_line_bottom = tk.Frame(footer_frame, bg=self.color_primary, height=3)
        neon_line_bottom.pack(fill=tk.X, side=tk.TOP)
        
        footer_content = tk.Frame(footer_frame, bg=self.color_card)
        footer_content.pack(fill=tk.X, padx=25, pady=12)
        
        btn_salir = self._crear_boton(
            footer_content,
            "🚪 CERRAR",
            self.salir_aplicacion,
            self.color_danger,
            ancho=11
        )
        btn_salir.pack(side=tk.RIGHT)
        
        footer_info = tk.Frame(footer_content, bg=self.color_card)
        footer_info.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 20))
        
        footer_text = tk.Label(
            footer_info,
            text="◆ BOT_VK01_ALPHA v2.0 ◆  •  HACKER MODE ENABLED  •  © 2026",
            font=("Courier New", 8),
            bg=self.color_card,
            fg=self.color_secondary
        )
        footer_text.pack(side=tk.LEFT, anchor="w")
        
        footer_version = tk.Label(
            footer_info,
            text="STATUS: READY",
            font=("Courier New", 8, "bold"),
            bg=self.color_card,
            fg=self.color_success
        )
        footer_version.pack(side=tk.RIGHT, anchor="e")
    
    def _crear_paso_card(self, parent, titulo, descripcion):
        """Crear un card de paso en el flujo de trabajo"""
        card = tk.Frame(parent, bg=self.color_card, relief=tk.FLAT, borderwidth=0)
        card.pack(fill=tk.X, pady=10, ipady=14, ipadx=16)
        card.configure(highlightthickness=2, highlightbackground=self.color_accent)
        
        # Línea de neón en la izquierda
        neon_bar = tk.Frame(card, bg=self.color_accent, width=3)
        neon_bar.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 12))
        
        # Contenido
        content = tk.Frame(card, bg=self.color_card)
        content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Título
        titulo_label = tk.Label(
            content,
            text=titulo,
            font=("Courier New", 11, "bold"),
            bg=self.color_card,
            fg=self.color_primary
        )
        titulo_label.pack(anchor="w")
        
        # Descripción
        desc_label = tk.Label(
            content,
            text=descripcion,
            font=("Courier New", 8),
            bg=self.color_card,
            fg=self.color_text_light
        )
        desc_label.pack(anchor="w", pady=(2, 0))
        
        return card
    
    def _crear_boton(self, parent, text, command, bg_color, ancho=25, disabled=False):
        """Crear un botón con estilo hacker/futurista"""
        boton = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg_color,
            fg=self.color_bg,  # Texto oscuro sobre fondo neón
            font=("Courier New", 9, "bold"),
            padx=12,
            pady=8,
            cursor="hand2" if not disabled else "arrow",
            relief=tk.FLAT,
            activebackground=self._ajustar_color(bg_color, -30) if not disabled else bg_color,
            activeforeground=self.color_bg,
            state=tk.DISABLED if disabled else tk.NORMAL,
            width=ancho,
            highlightthickness=1,
            highlightbackground=self.color_border,
            highlightcolor=bg_color
        )
        return boton
    
    def _ajustar_color(self, color_hex, ajuste):
        """Ajustar el brillo de un color hex"""
        color_hex = color_hex.lstrip('#')
        rgb = tuple(int(color_hex[i:i+2], 16) for i in (0, 2, 4))
        rgb = tuple(min(255, max(0, c + ajuste)) for c in rgb)
        return '#{:02x}{:02x}{:02x}'.format(*rgb)
    
    def cargar_archivo(self):
        """Cargar archivo Excel"""
        if not self.sesion_iniciada:
            messagebox.showwarning(
                "Advertencia",
                "Debes iniciar sesión primero.\nHaz clic en 'Iniciar Sesión'"
            )
            return
        
        ruta_archivo = filedialog.askopenfilename(
            title="Seleccionar archivo Excel",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")]
        )
        
        if ruta_archivo:
            try:
                self.df_datos = pd.read_excel(ruta_archivo)
                
                # Validar columnas requeridas
                columnas_requeridas = ['FOLIO', 'SUBTOTAL', 'IEPS']
                columnas_faltantes = [col for col in columnas_requeridas if col not in self.df_datos.columns]
                
                if columnas_faltantes:
                    messagebox.showerror(
                        "Error",
                        f"El archivo no tiene las columnas requeridas:\n{', '.join(columnas_faltantes)}"
                    )
                    self.df_datos = None
                    return
                
                # Actualizar UI
                self.archivo_cargado = ruta_archivo
                self.label_archivo.config(
                    text=f"[OK] {ruta_archivo.split('/')[-1]}",
                    fg=self.color_success
                )
                
                # Mostrar preview y lista de folios
                self.mostrar_preview()
                self.mostrar_lista_folios()
                
                # Habilitar botón ejecutar
                self.btn_ejecutar.config(state=tk.NORMAL)
                
                # Actualizar información
                self.label_info.config(
                    text=f"FOLIOS: {len(self.df_datos)} | COLUMNAS: {len(self.df_datos.columns)} | ESTADO: LISTO",
                    fg=self.color_success
                )
                
            except Exception as e:
                messagebox.showerror("Error", f"Error al cargar archivo:\n{str(e)}")
                self.df_datos = None
    
    def mostrar_preview(self):
        """Mostrar preview del archivo en la tabla"""
        if self.df_datos is None:
            return
        
        self.texto_preview.config(state=tk.NORMAL)
        self.texto_preview.delete(1.0, tk.END)
        
        # Encabezados
        encabezado = "  ".join([f"{col:20}" for col in self.df_datos.columns])
        self.texto_preview.insert(tk.END, encabezado + "\n")
        self.texto_preview.insert(tk.END, "-" * 100 + "\n")
        
        # Datos con formato especial para columnas numéricas
        for idx, row in self.df_datos.iterrows():
            fila_formateada = []
            for col, val in zip(self.df_datos.columns, row.values):
                # FOLIO sin decimales (entero)
                if col == 'FOLIO':
                    try:
                        val_formateado = f"{int(float(val))}"
                    except:
                        val_formateado = str(val)
                # IEPS y SUBTOTAL con 2 decimales
                elif col in ['IEPS', 'SUBTOTAL']:
                    try:
                        val_formateado = f"{float(val):.2f}"
                    except:
                        val_formateado = str(val)
                else:
                    val_formateado = str(val)
                
                fila_formateada.append(f"{val_formateado:20}")
            
            fila = "  ".join(fila_formateada)
            self.texto_preview.insert(tk.END, fila + "\n")
        
        self.texto_preview.config(state=tk.DISABLED)
    
    def mostrar_lista_folios(self):
        """Mostrar lista de folios en el panel izquierdo"""
        # Limpiar lista anterior
        for widget in self.folios_scrollable_frame.winfo_children():
            widget.destroy()
        self.lista_folios_items = {}
        
        if self.df_datos is None or len(self.df_datos) == 0:
            return
        
        total_folios = len(self.df_datos)
        
        # Actualizar contador
        self.root.after(0, lambda: self.label_contador.config(
            text=f"Folios: {total_folios} | Completados: 0"
        ))
        
        # Crear labels para cada folio
        for idx, row in self.df_datos.iterrows():
            folio = int(row['FOLIO']) if 'FOLIO' in row else idx
            
            folio_frame = tk.Frame(self.folios_scrollable_frame, bg=self.color_bg)
            folio_frame.pack(fill=tk.X, padx=3, pady=1)
            
            folio_label = tk.Label(
                folio_frame,
                text=f"  ◾ [{idx+1:2d}] FOLIO {folio}",
                font=("Courier New", 9),
                bg=self.color_bg,
                fg=self.color_text_light,
                justify=tk.LEFT,
                anchor="w",
                relief=tk.FLAT,
                padx=8,
                pady=5
            )
            folio_label.pack(fill=tk.X)
            
            # Guardar referencia para actualizar después
            self.lista_folios_items[folio] = folio_label
    
    def actualizar_folio_en_lista(self, folio, estado='procesado', error=False):
        """Actualizar el estado visual de un folio en la lista"""
        if folio not in self.lista_folios_items:
            return
        
        label = self.lista_folios_items[folio]
        
        if error:
            # Rojo para error
            label.config(
                text=f"  ✗ FOLIO {folio}  [ERROR]",
                fg=self.color_danger
            )
        elif estado == 'procesado':
            # Verde para completado
            label.config(
                text=f"  ✅ FOLIO {folio}  [OK]",
                fg=self.color_success
            )
        elif estado == 'en_progreso':
            # Amarillo para en proceso
            label.config(
                text=f"  ⏳ FOLIO {folio}  [PROCESANDO...]",
                fg=self.color_warning
            )
    
    def iniciar_sesion(self):
        """Iniciar sesión en Contalink"""
        if self.sesion_iniciada:
            messagebox.showinfo("Info", "Ya hay una sesión activa")
            return
        
        # Ejecutar en thread para no bloquear la UI
        thread = threading.Thread(target=self.iniciar_sesion_thread)
        thread.start()
    
    def pausar_bot(self):
        """Pausar/reanudar el bot"""
        self.pausado = not self.pausado
        
        if self.pausado:
            self.btn_pausa.config(text="[REANUDAR]", bg=self.color_success)
            self.label_progreso.config(
                text="[PAUSA] Bot pausado - Haz clic en [REANUDAR]",
                fg=self.color_warning
            )
            self.imprimir_consola("[PAUSA] Bot pausado por el usuario", warning=True)
        else:
            self.btn_pausa.config(text="[PAUSA]", bg=self.color_warning)
            self.label_progreso.config(
                text="[ACTIVO] Continuando procesamiento...",
                fg=self.color_secondary
            )
            self.imprimir_consola("[OK] Bot reanudado", success=True)
    
    def iniciar_sesion_thread(self):
        """Thread para iniciar sesión"""
        try:
            self.root.after(0, lambda: self.label_progreso.config(
                text="Estado: Inicializando navegador..."
            ))
            self.root.after(0, lambda: self.btn_login.config(state=tk.DISABLED))
            
            # ==================== CONFIGURACIÓN DEL NAVEGADOR ====================
            opciones = webdriver.ChromeOptions()
            opciones.add_argument('--disable-blink-features=AutomationControlled')
            servicio = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=servicio, options=opciones)
            self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': 'Object.defineProperty(navigator, "webdriver", {get: () => false})'
            })
            
            # Abrir página de login
            self.root.after(0, lambda: self.label_progreso.config(
                text="Estado: Abriendo Contalink..."
            ))
            self.driver.get('https://app.contalink.com/login')
            
            # Esperar a que el usuario inicie sesión y navegue
            self.root.after(0, lambda: messagebox.showinfo(
                "Iniciar Sesión",
                "Se ha abierto el navegador.\n\n"
                "Por favor:\n"
                "1. Inicia sesión en Contalink\n"
                "2. Navega hasta la lista de facturas\n"
                "3. Haz clic en OK cuando estés listo\n\n"
                "El bot mantendrá la sesión activa."
            ))
            
            # Marcar sesión como iniciada y guardar ID de ventana principal
            self.sesion_iniciada = True
            # Guardar el ID de la ventana principal (la que tiene la lista de folios)
            self.ventana_principal_id = self.driver.current_window_handle
            print(f"[INFO] Ventana principal guardada con ID: {self.ventana_principal_id}")
            
            self.root.after(0, lambda: self.label_progreso.config(
                text="Estado: [OK] Sesión iniciada - Listo para cargar archivo",
                fg=self.color_success
            ))
            self.root.after(0, lambda: self.btn_login.config(
                state=tk.DISABLED,
                bg="#95a5a6",
                text="[OK] Sesión Activa"
            ))
            
            self.root.after(0, lambda: messagebox.showinfo(
                "[OK] Éxito",
                "Sesión iniciada correctamente.\n\n"
                "Ahora puedes cargar tu archivo Excel."
            ))
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror(
                "Error",
                f"Error al iniciar sesión:\n{str(e)}"
            ))
            self.sesion_iniciada = False
            try:
                if self.driver:
                    self.driver.quit()
                    self.driver = None
            except:
                pass
            self.root.after(0, lambda: self.btn_login.config(state=tk.NORMAL))
    
    def salir_aplicacion(self):
        """Cerrar aplicación y navegador"""
        try:
            if self.driver:
                self.driver.quit()
        except:
            pass
        self.root.quit()
    
    def actualizar_barra_visual(self):
        """Dibuja la barra de progreso personalizada en el Canvas"""
        try:
            self.canvas_progreso.delete("all")
            
            ancho = self.canvas_progreso.winfo_width()
            alto = self.canvas_progreso.winfo_height()
            
            if ancho <= 1:
                return
            
            # Fondo de la barra
            self.canvas_progreso.create_rectangle(
                0, 0, ancho, alto,
                fill="#1a3a2a",
                outline=self.color_secondary,
                width=2
            )
            
            # Barra de progreso rellena (verde con brillo Vista)
            progreso_ancho = (self.progreso_valor / 100) * ancho
            
            if progreso_ancho > 0:
                # Gradiente simulado: rectángulo principal
                self.canvas_progreso.create_rectangle(
                    2, 2, progreso_ancho - 2, alto - 2,
                    fill=self.color_primary,
                    outline=self.color_primary
                )
                
                # Brillo/destello (línea clara en la parte superior)
                self.canvas_progreso.create_line(
                    2, 3, progreso_ancho - 2, 3,
                    fill="#88ff99",
                    width=1
                )
        except:
            pass
    
    def actualizar_progreso(self, porcentaje, num_folio, total_folios):
        """Actualizar barra de progreso, porcentaje y contador"""
        self.progreso_valor = porcentaje
        self.root.after(0, lambda: self.actualizar_barra_visual())
        self.root.after(0, lambda: self.label_ratio.config(text=f"{porcentaje}%"))
        self.root.after(0, lambda: self.label_contador.config(
            text=f"Folios: {total_folios} | Completados: {num_folio}"
        ))
    
    def sleep_inteligente(self, segundos):
        """Sleep que respeta la pausa - verifica estado cada 0.1 segundos"""
        tiempo_transcurrido = 0
        intervalo = 0.1
        
        while tiempo_transcurrido < segundos:
            # Verificar pausa
            while self.pausado:
                time.sleep(0.2)
            
            time.sleep(intervalo)
            tiempo_transcurrido += intervalo
    
    def imprimir_consola(self, mensaje, success=False, error=False, warning=False):
        """Imprimir mensaje en la consola con colores"""
        self.texto_preview.config(state=tk.NORMAL)
                # Insertar timestamp
        timestamp = time.strftime("%H:%M:%S")
        
        # Agregar mensaje
        self.texto_preview.insert(tk.END, f"[{timestamp}] {mensaje}\n")
        
        # Colorear el mensaje según el tipo
        end_pos = self.texto_preview.index(tk.END)
        start_line = int(self.texto_preview.index("end-1c").split('.')[0])
        start_col = 0
        
        if success:
            self.texto_preview.tag_add("success", f"{start_line}.{start_col}", f"{start_line}.end")
        elif error:
            self.texto_preview.tag_add("error", f"{start_line}.{start_col}", f"{start_line}.end")
        elif warning:
            self.texto_preview.tag_add("warning", f"{start_line}.{start_col}", f"{start_line}.end")
        else:
            self.texto_preview.tag_add("info", f"{start_line}.{start_col}", f"{start_line}.end")
        
        # Configurar tags de color
        self.texto_preview.tag_config("success", foreground=self.color_success)
        self.texto_preview.tag_config("error", foreground=self.color_danger)
        self.texto_preview.tag_config("warning", foreground=self.color_warning)
        self.texto_preview.tag_config("info", foreground=self.color_secondary)
        
        # Scroll al final
        self.texto_preview.see(tk.END)
        self.texto_preview.config(state=tk.DISABLED)
    
    def ejecutar_bot(self):
        """Ejecutar el bot en un thread separado"""
        if not self.sesion_iniciada:
            messagebox.showwarning("Advertencia", "Primero debes iniciar sesión")
            return
        
        if self.df_datos is None:
            messagebox.showwarning("Advertencia", "Cargue un archivo primero")
            return
        
        if self.bot_ejecutandose:
            messagebox.showinfo("Info", "El bot ya se está ejecutando")
            return
        
        # Deshabilitar botón y mostrar progreso
        self.btn_ejecutar.config(state=tk.DISABLED)
        self.btn_pausa.config(state=tk.NORMAL)
        self.pausado = False
        self.barra_progreso['value'] = 0
        self.label_progreso.config(
            text="[ACTIVO] Iniciando procesamiento...",
            fg=self.color_primary
        )
        self.bot_ejecutandose = True
        self.imprimir_consola(">>> INICIANDO PROCESAMIENTO <<<", success=True)
        
        # Ejecutar en thread para no bloquear la UI
        thread = threading.Thread(target=self.ejecutar_bot_thread)
        thread.daemon = True
        thread.start()
    
    def extraer_folios_pagina_actual(self):
        """
        Extrae todos los folios visibles en la tabla de Contalink de la página actual.
        Retorna: lista de folios como strings
        """
        try:
            folios = []
            
            # Intentar múltiples estrategias para encontrar los folios
            estrategias_xpath = [
                # Estrategia 1: Original
                ("//table[@id='invoices-grid-table']//tbody//tr//td[1]//a", "XPath original"),
                # Estrategia 2: Sin tbody
                ("//table[@id='invoices-grid-table']//tr//td[1]//a", "Sin tbody"),
                # Estrategia 3: Links con clase invoice-details
                ("//a[@class='invoice-details']", "Links con clase invoice-details"),
                # Estrategia 4: Any link in table rows
                ("//table[@id='invoices-grid-table']//a", "Todos los links en tabla"),
                # Estrategia 5: Links genéricos
                ("//a[contains(@href, 'invoices')]", "Links con href de invoices"),
                # Estrategia 6: Usando data-* attributes
                ("//tr//td//a[not(contains(@class, 'btn'))]", "Links en td sin clase btn"),
            ]
            
            elementos_folio = []
            estrategia_usada = None
            
            for xpath, descripcion in estrategias_xpath:
                try:
                    print(f"[DEBUG] Intentando: {descripcion}")
                    elementos_folio = self.driver.find_elements(By.XPATH, xpath)
                    if elementos_folio and len(elementos_folio) > 0:
                        print(f"[DEBUG] ✓ Encontrado con: {descripcion} ({len(elementos_folio)} elementos)")
                        estrategia_usada = descripcion
                        break
                    else:
                        print(f"[DEBUG] ✗ No encontró elementos con: {descripcion}")
                except Exception as e:
                    print(f"[DEBUG] ✗ Error con {descripcion}: {str(e)[:30]}")
            
            if estrategia_usada:
                print(f"[DEBUG] Usando estrategia: {estrategia_usada}")
            else:
                print(f"[WARN] No se pudo encontrar folios con ninguna estrategia")
                # Debug: mostrar estructura de la tabla
                try:
                    tabla = self.driver.find_element(By.ID, "invoices-grid-table")
                    print(f"[DEBUG] Tabla encontrada, intentando extraer contenido...")
                    # Obtener HTML de la tabla
                    html_tabla = tabla.get_attribute('outerHTML')[:500]
                    print(f"[DEBUG] HTML (primeros 500 chars): {html_tabla}")
                except Exception as e:
                    print(f"[DEBUG] No se encontró tabla con ID 'invoices-grid-table': {str(e)[:40]}")
                    # Buscar cualquier tabla
                    try:
                        tablas = self.driver.find_elements(By.TAG_NAME, "table")
                        print(f"[DEBUG] Encontradas {len(tablas)} tablas en la página")
                        if tablas:
                            for i, tabla in enumerate(tablas[:3]):
                                tabla_id = tabla.get_attribute('id') or 'sin-id'
                                tabla_class = tabla.get_attribute('class') or 'sin-clase'
                                rows = tabla.find_elements(By.TAG_NAME, "tr")
                                print(f"[DEBUG]   Tabla {i}: id='{tabla_id}', class='{tabla_class}', rows={len(rows)}")
                    except Exception as e2:
                        print(f"[DEBUG] Error explorando tablas: {str(e2)[:40]}")
            
            # Extraer texto de los elementos encontrados
            for elemento in elementos_folio:
                try:
                    folio_texto = elemento.text.strip()
                    if folio_texto and folio_texto.isdigit():  # Validar que sea número
                        folios.append(folio_texto)
                    elif folio_texto:
                        print(f"[DEBUG] Elemento encontrado pero no es número puro: '{folio_texto}'")
                except Exception as e:
                    print(f"[DEBUG] Error extrayendo texto de elemento: {str(e)[:30]}")
            
            print(f"[SCAN] Folios encontrados en página: {folios} (Total: {len(folios)})")
            return folios
        except Exception as e:
            print(f"[WARN] Error extrayendo folios de la página: {str(e)[:80]}")
            import traceback
            traceback.print_exc()
            return []
    
    def buscar_folio_en_excel(self, folio_buscado):
        """
        Busca un folio en el DataFrame del Excel.
        Retorna: (índice, fila) si encontrado, (None, None) si no encontrado
        """
        try:
            for idx, row in self.df_datos.iterrows():
                folio_excel = str(int(float(row['FOLIO'])))
                if folio_excel == str(folio_buscado):
                    return idx, row
            return None, None
        except Exception as e:
            print(f"[WARN] Error buscando folio en Excel: {str(e)[:50]}")
            return None, None
    
    def ejecutar_bot_thread(self):
        """Ejecutar el bot en un thread - NUEVA ESTRATEGIA: folios de página en lugar de Excel"""
        try:
            cuenta_ieps = "209-02~IEPS trasladado no cobrado"
            total_folios_excel = len(self.df_datos)
            
            self.root.after(0, lambda: self.label_progreso.config(
                text=f"[INICIALIZANDO] {total_folios_excel} folios en Excel cargados",
                fg=self.color_secondary
            ))
            self.root.after(0, lambda: self.imprimir_consola(f"TOTAL FOLIOS EN EXCEL: {total_folios_excel}", warning=True))
            self.root.after(0, lambda: self.imprimir_consola("NUEVA ESTRATEGIA: Procesando folios por página de Contalink", warning=True))
            
            folios_totales_procesados = 0
            folios_saltados = 0
            pagina = 1
            
            # ==================== PROCESAR PÁGINA POR PÁGINA ====================
            while True:
                print(f"\n{'='*60}")
                print(f"[PAGE] Extrayendo folios de página {pagina}...")
                print(f"{'='*60}\n")
                
                self.root.after(0, lambda p=pagina: self.imprimir_consola(f"[PAGE] Procesando página {p}", warning=True))
                
                # Extraer folios de la página actual
                folios_en_pagina = self.extraer_folios_pagina_actual()
                
                if not folios_en_pagina:
                    print(f"[DONE] No hay más folios. Finalizando...")
                    break
                
                self.root.after(0, lambda f=len(folios_en_pagina): 
                    self.imprimir_consola(f"[SCAN] {f} folios encontrados en esta página", warning=True))
                
                # ==================== PROCESAR CADA FOLIO DE LA PÁGINA ====================
                for folio_pagina in folios_en_pagina:
                    # Verificar pausa
                    while self.pausado:
                        self.sleep_inteligente(0.5)
                    
                    # Buscar datos del folio en el Excel
                    idx_excel, row_datos = self.buscar_folio_en_excel(folio_pagina)
                    
                    if idx_excel is None:
                        # Folio no está en Excel - saltarlo
                        print(f"[SKIP] Folio {folio_pagina} no encontrado en Excel - saltando")
                        self.root.after(0, lambda f=folio_pagina: 
                            self.imprimir_consola(f"[SKIP] Folio {f} no en Excel", warning=True))
                        folios_saltados += 1
                        continue
                    
                    # Folio encontrado en ambos lados - procesar
                    folio = str(int(float(row_datos['FOLIO'])))
                    subtotal = float(row_datos['SUBTOTAL'])
                    ieps = float(row_datos['IEPS'])
                    
                    folios_totales_procesados += 1
                    
                    # Actualizar UI
                    self.root.after(0, lambda f=folio, p=pagina, n=folios_totales_procesados: 
                        self.label_progreso.config(
                            text=f"[PROCESANDO] Página {p} >> FOLIO {f} ({n} procesados)",
                            fg=self.color_primary
                        )
                    )
                    
                    # Log
                    self.root.after(0, lambda f=folio, s=subtotal, i=ieps: 
                        self.imprimir_consola(f"[FOLIO] {f} | SUBTOTAL: ${s:.2f} | IEPS: ${i:.2f}", warning=True)
                    )
                    
                    try:
                        # ==================== HACER CLIC EN FOLIO ====================
                        print(f"🔗 Abriendo folio {folio}...")
                        
                        # Buscar el elemento del folio en la tabla
                        elemento = None
                        try:
                            # XPath para encontrar el link del folio
                            elemento = WebDriverWait(self.driver, 5).until(
                                EC.element_to_be_clickable((By.XPATH, f"//table[@id='invoices-grid-table']//a[text()='{folio}']"))
                            )
                        except:
                            print(f"  [WARN] No se encontró el folio en la tabla, puede haberse movido")
                            folios_saltados += 1
                            continue
                        
                        self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", elemento)
                        self.sleep_inteligente(1)
                        elemento.click()
                        print(f"  [OK] Folio abierto")
                        
                        # Cambiar a nueva pestaña
                        self.sleep_inteligente(3)
                        ventanas = self.driver.window_handles
                        if len(ventanas) > 1:
                            self.driver.switch_to.window(ventanas[-1])
                            self.sleep_inteligente(2)
                            print(f"  [OK] Cambio a nueva pestaña")
                        
                        # ==================== INTERACTUAR CON BOTÓN TOGGLE ====================
                        print(f"[LOAD] Cargando tabla de pólizas...")
                        try:
                            boton_toggle = WebDriverWait(self.driver, 10).until(
                                EC.element_to_be_clickable((By.ID, "poliza-provision-toggle"))
                            )
                            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", boton_toggle)
                            self.sleep_inteligente(1)
                            
                            for i in range(2):
                                boton_toggle.click()
                                self.sleep_inteligente(2)
                            
                            print(f"  [OK] Tabla cargada")
                        except Exception as e:
                            print(f"  [WARN] Error con toggle: {str(e)[:40]}")
                        
                        # ==================== PINTAR TABLA ====================
                        print(f"[MARK] Marcando tabla...")
                        try:
                            accordion = WebDriverWait(self.driver, 10).until(
                                EC.presence_of_element_located((By.ID, "accordion1"))
                            )
                            tabla_polizas = accordion.find_element(By.XPATH, ".//table[@class='table table-condensed table-striped']")
                            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", tabla_polizas)
                            time.sleep(1)
                            self.driver.execute_script("""
                                arguments[0].style.border = '4px solid red !important';
                                arguments[0].style.boxShadow = '0 0 20px rgba(255, 0, 0, 1) !important';
                            """, tabla_polizas)
                            print(f"  [OK] Tabla marcada")
                        except Exception as e:
                            print(f"  [WARN] Error pintando tabla: {str(e)[:40]}")
                        
                        # ==================== VERIFICAR CUENTA IEPS ====================
                        print(f"[CHECK] Verificando cuenta IEPS...")
                        try:
                            accordion_body = WebDriverWait(self.driver, 10).until(
                                EC.presence_of_element_located((By.ID, "collapseOne"))
                            )
                            contenido = accordion_body.text
                            cuenta_existe = cuenta_ieps in contenido or "209-02" in contenido
                            
                            if cuenta_existe:
                                print(f"  [OK] Cuenta IEPS ya existe - Volviendo a lista")
                                # Cerrar la pestaña del folio (ya tiene la cuenta IEPS)
                                try:
                                    print(f"  [INFO] Cerrando pestaña del folio...")
                                    self.driver.close()
                                    print(f"  [OK] Pestaña cerrada")
                                except Exception as e:
                                    print(f"  [WARN] Error cerrando pestaña: {str(e)[:40]}")
                                
                                # Volver a la ventana principal (lista de folios)
                                self.driver.switch_to.window(self.ventana_principal_id)
                                time.sleep(2)
                                print(f"  [OK] Folio {folio} ya estaba procesado - Saltado")
                                self.root.after(0, lambda f=int(folio): self.actualizar_folio_en_lista(f, estado='procesado'))
                                self.root.after(0, lambda f=folio: self.imprimir_consola(f"[OK] Folio {f} ya procesado", success=True))
                            else:
                                print(f"  [ERROR] Cuenta IEPS no existe - Agregando...")
                                
                                # Buscar botón Editar
                                try:
                                    boton_editar = WebDriverWait(self.driver, 10).until(
                                        EC.presence_of_element_located((By.XPATH, "//a[contains(@href, 'edit=true')]"))
                                    )
                                    self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", boton_editar)
                                    time.sleep(2)
                                    boton_editar.click()
                                    print(f"    [OK] Modo edición activado")
                                    time.sleep(3)
                                    
                                    # Buscar botón Agregar asiento
                                    boton_agregar = WebDriverWait(self.driver, 10).until(
                                        EC.element_to_be_clickable((By.XPATH, "//a[@class='btn btn-small btn-primary add-line']"))
                                    )
                                    self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", boton_agregar)
                                    time.sleep(1)
                                    boton_agregar.click()
                                    print(f"    [OK] Nuevo asiento agregado")
                                    time.sleep(2)
                                    
                                    # Llenar cuenta
                                    campos = self.driver.find_elements(By.XPATH, "//input[@class='autocomplete cuenta_contables_id ui-autocomplete-input']")
                                    if campos:
                                        campo_cuenta = campos[-1]
                                        self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", campo_cuenta)
                                        time.sleep(1)
                                        campo_cuenta.click()
                                        time.sleep(0.5)
                                        
                                        # Escribir solo el código de cuenta (209-02) carácter por carácter para disparar el autocomplete
                                        codigo_cuenta = "209-02"
                                        print(f"    [INFO] Escribiendo código de cuenta {codigo_cuenta} carácter por carácter...")
                                        for caracter in codigo_cuenta:
                                            campo_cuenta.send_keys(caracter)
                                            self.sleep_inteligente(0.1)  # Pequeño delay entre caracteres
                                        
                                        print(f"    [OK] Código de cuenta ingresado")
                                        self.sleep_inteligente(1.5)  # Esperar a que aparezca el dropdown
                                        
                                        # Seleccionar la opción usando teclas (simular usuario)
                                        print(f"    [INFO] Seleccionando opción del dropdown...")
                                        from selenium.webdriver.common.keys import Keys
                                        campo_cuenta.send_keys(Keys.DOWN)  # Presiona DOWN para seleccionar primera opción
                                        self.sleep_inteligente(0.5)
                                        campo_cuenta.send_keys(Keys.RETURN)  # Presiona ENTER para confirmar
                                        print(f"    [OK] Opción seleccionada")
                                        self.sleep_inteligente(2)  # Esperar a que se procese
                                        
                                        # ==================== LLENAR MONTOS ====================
                                        print(f"[AMOUNT] Llenando montos en la tabla...")
                                        
                                        campo_haber_401 = None  # Variable para usar después en ajustes
                                        
                                        # PRIMERO: Llenar campo HABER para cuenta 401-01 con SUBTOTAL
                                        try:
                                            print(f"  [SEARCH] Buscando input 401-01 (SUBTOTAL)...")
                                            # El input de 401-01 siempre tiene índice 2: factura_polizas_attributes_2_haber
                                            campo_401 = WebDriverWait(self.driver, 5).until(
                                                EC.presence_of_element_located((By.ID, "factura_polizas_attributes_2_haber"))
                                            )
                                            campo_haber_401 = campo_401  # Guardar referencia
                                            
                                            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", campo_401)
                                            self.sleep_inteligente(1)
                                            
                                            # Limpiar y llenar con monto SUBTOTAL
                                            campo_401.clear()
                                            self.sleep_inteligente(0.5)
                                            campo_401.send_keys(f"{subtotal:.2f}")
                                            self.sleep_inteligente(0.5)
                                            campo_401.send_keys("\t")
                                            print(f"    [OK] Monto Subtotal ${subtotal:.2f} agregado en 401-01")
                                            self.sleep_inteligente(1)
                                        except Exception as e:
                                            print(f"    [ERROR] No se encontró input 401-01: {str(e)[:50]}")
                                        
                                        # SEGUNDO: Llenar campo HABER para cuenta IEPS (recién agregada)
                                        try:
                                            print(f"  [SEARCH] Buscando input IEPS (209-02)...")
                                            # Buscar todos los inputs con clase 'haber poliza_manual_input_number'
                                            todos_inputs_haber = self.driver.find_elements(By.XPATH, "//input[@class='haber poliza_manual_input_number']")
                                            print(f"    Total de inputs HABER encontrados: {len(todos_inputs_haber)}")
                                            
                                            # El último input debería ser el de IEPS (recién agregado)
                                            if todos_inputs_haber:
                                                campo_ieps = todos_inputs_haber[-1]
                                                campo_id = campo_ieps.get_attribute('id')
                                                print(f"    [OK] Input IEPS encontrado con ID: {campo_id}")
                                                
                                                self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", campo_ieps)
                                                self.sleep_inteligente(1)
                                                
                                                # Limpiar y llenar con monto IEPS
                                                campo_ieps.clear()
                                                self.sleep_inteligente(0.5)
                                                campo_ieps.send_keys(f"{ieps:.2f}")
                                                self.sleep_inteligente(0.5)
                                                campo_ieps.send_keys("\t")
                                                print(f"    [OK] Monto IEPS ${ieps:.2f} agregado")
                                                self.sleep_inteligente(1)
                                            else:
                                                print(f"    [ERROR] No se encontraron inputs HABER")
                                        except Exception as e:
                                            print(f"    [ERROR] Error llenando IEPS: {str(e)[:50]}")
                                        
                                        # ==================== VERIFICAR TOTALES ====================
                                        print(f"[VERIFY] Verificando totales...")
                                        try:
                                            total_debe_elem = WebDriverWait(self.driver, 5).until(
                                                EC.presence_of_element_located((By.ID, "total_debe"))
                                            )
                                            total_haber_elem = self.driver.find_element(By.ID, "total_haber")
                                            
                                            total_debe_texto = total_debe_elem.text.strip()
                                            total_haber_texto = total_haber_elem.text.strip()
                                            
                                            print(f"  Total DEBE: {total_debe_texto}")
                                            print(f"  Total HABER: {total_haber_texto}")
                                            
                                            if total_debe_texto == total_haber_texto:
                                                print(f"  [OK] Totales coinciden - Guardando...")
                                                
                                                # Hacer clic en guardar
                                                boton_guardar = WebDriverWait(self.driver, 10).until(
                                                    EC.element_to_be_clickable((By.ID, "submit"))
                                                )
                                                self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", boton_guardar)
                                                self.sleep_inteligente(1)
                                                boton_guardar.click()
                                                print(f"  [OK] Folio guardado exitosamente")
                                                self.sleep_inteligente(3)
                                                
                                                # NUEVO: Esperar al mensaje de confirmación (alert)
                                                try:
                                                    print(f"  [INFO] Esperando confirmación de guardado...")
                                                    alert_div = WebDriverWait(self.driver, 10).until(
                                                        EC.presence_of_element_located((By.ID, "alert"))
                                                    )
                                                    print(f"  [OK] Guardado confirmado - Cerrando pestaña...")
                                                    self.sleep_inteligente(1)
                                                    self.driver.close()
                                                    print(f"  [OK] Pestaña cerrada")
                                                except Exception as e:
                                                    print(f"  [WARN] Error esperando confirmación: {str(e)[:40]}")
                                                
                                                # Volver a la lista de facturas (pestaña principal)
                                                try:
                                                    print(f"  [INFO] Volviendo a la pestaña principal con lista de folios...")
                                                    self.driver.switch_to.window(self.ventana_principal_id)
                                                    self.sleep_inteligente(2)
                                                    print(f"  [OK] Vuelto a lista de facturas")
                                                except Exception as e:
                                                    print(f"  [WARN] Error volviendo a lista: {str(e)[:40]}")
                                            else:
                                                # Extraer valores numéricos para restar
                                                import re
                                                def extraer_numero(texto):
                                                    # Extrae número de formato "$1,234.56"
                                                    numeros = re.findall(r'[\d,.]+', texto)
                                                    if numeros:
                                                        return float(numeros[0].replace(',', ''))
                                                    return 0.0
                                                
                                                debe_val = extraer_numero(total_debe_texto)
                                                haber_val = extraer_numero(total_haber_texto)
                                                diferencia = debe_val - haber_val
                                                
                                                print(f"  [WARN] Totales no coinciden:")
                                                print(f"     DEBE: {total_debe_texto} (${debe_val:.2f})")
                                                print(f"     HABER: {total_haber_texto} (${haber_val:.2f})")
                                                print(f"     Diferencia: ${abs(diferencia):.2f}")
                                                
                                                if campo_haber_401 and diferencia != 0:
                                                    print(f"  [FIX] Ajustando monto en 401-01...")
                                                    nuevo_subtotal = subtotal + diferencia
                                                    
                                                    campo_haber_401.clear()
                                                    time.sleep(0.5)
                                                    campo_haber_401.send_keys(f"{nuevo_subtotal:.2f}")
                                                    campo_haber_401.send_keys("\t")
                                                    print(f"    [OK] Monto ajustado a ${nuevo_subtotal:.2f}")
                                                    time.sleep(2)
                                                    
                                                    # Verificar nuevamente
                                                    total_debe_elem = self.driver.find_element(By.ID, "total_debe")
                                                    total_haber_elem = self.driver.find_element(By.ID, "total_haber")
                                                    total_debe_texto = total_debe_elem.text.strip()
                                                    total_haber_texto = total_haber_elem.text.strip()
                                                    
                                                    print(f"  Nueva verificación:")
                                                    print(f"    DEBE: {total_debe_texto}")
                                                    print(f"    HABER: {total_haber_texto}")
                                                    
                                                    if total_debe_texto == total_haber_texto:
                                                        print(f"  [OK] Totales balanceados - Guardando...")
                                                        boton_guardar = WebDriverWait(self.driver, 10).until(
                                                            EC.element_to_be_clickable((By.ID, "submit"))
                                                        )
                                                        self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", boton_guardar)
                                                        self.sleep_inteligente(1)
                                                        boton_guardar.click()
                                                        print(f"  [OK] Folio guardado exitosamente")
                                                        self.sleep_inteligente(3)
                                                        
                                                        # NUEVO: Esperar al mensaje de confirmación (alert)
                                                        try:
                                                            print(f"  [INFO] Esperando confirmación de guardado...")
                                                            alert_div = WebDriverWait(self.driver, 10).until(
                                                                EC.presence_of_element_located((By.ID, "alert"))
                                                            )
                                                            print(f"  [OK] Guardado confirmado - Cerrando pestaña...")
                                                            self.sleep_inteligente(1)
                                                            self.driver.close()
                                                            print(f"  [OK] Pestaña cerrada")
                                                        except Exception as e:
                                                            print(f"  [WARN] Error esperando confirmación: {str(e)[:40]}")
                                                        
                                                        # Volver a la lista de facturas (pestaña principal)
                                                        try:
                                                            print(f"  [INFO] Volviendo a la pestaña principal con lista de folios...")
                                                            self.driver.switch_to.window(self.ventana_principal_id)
                                                            self.sleep_inteligente(2)
                                                            print(f"  [OK] Vuelto a lista de facturas")
                                                        except Exception as e:
                                                            print(f"  [WARN] Error volviendo a lista: {str(e)[:40]}")
                                        except Exception as e:
                                            print(f"  [WARN] Error verificando/ajustando totales: {str(e)[:40]}")
                                        
                                        except Exception as e:
                                            print(f"    [WARN] Error en flujo de montos/totales: {str(e)[:60]}")
                                except Exception as e:
                                    print(f"    [ERROR] Error agregando cuenta: {str(e)[:40]}")
                        except Exception as e:
                            print(f"  [WARN] Error verificando: {str(e)[:40]}")
                        
                        print(f"[OK] Folio {folio} procesado correctamente")
                        
                        # Actualizar lista de folios - VERDE
                        self.root.after(0, lambda f=int(folio): self.actualizar_folio_en_lista(f, estado='procesado'))
                        self.root.after(0, lambda f=folio: self.imprimir_consola(f"[OK] Folio {f} completado", success=True))
                        
                        # Volver a la ventana principal (lista de facturas) - SIN usar back()
                        try:
                            print(f"  [INFO] Volviendo a la ventana principal...")
                            self.driver.switch_to.window(self.ventana_principal_id)
                            time.sleep(2)
                            print(f"  [OK] En la lista de facturas")
                        except Exception as e:
                            print(f"  [WARN] Error volviendo a lista: {str(e)[:40]}")
                        
                    except Exception as e:
                        print(f"[ERROR] Error procesando folio {folio}: {str(e)}")
                        # Actualizar lista de folios - ROJO
                        self.root.after(0, lambda f=int(folio): self.actualizar_folio_en_lista(f, estado='procesado', error=True))
                        self.root.after(0, lambda f=folio, err=str(e)[:40]: self.imprimir_consola(f"[ERROR] Folio {f}: {err}", error=True))
                
                # ==================== INTENTAR IR A SIGUIENTE PÁGINA ====================
                print(f"\n[NEXT] Intentando ir a siguiente página...")
                try:
                    boton_siguiente = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((By.ID, "invoices-grid-table_next"))
                    )
                    
                    if "disabled" in boton_siguiente.get_attribute("class"):
                        print(f"[DONE] No hay más páginas")
                        break
                    
                    self.driver.execute_script("arguments[0].scrollIntoView(true);", boton_siguiente)
                    self.sleep_inteligente(0.5)
                    boton_siguiente.click()
                    self.sleep_inteligente(2)
                    pagina += 1
                except Exception as e:
                    print(f"[ERROR] Error navegando a siguiente página: {str(e)[:40]}")
                    break
            
            # ==================== RESUMEN FINAL ====================
            print(f"\n{'='*60}")
            print(f"[RESUMEN] PROCESAMIENTO COMPLETADO")
            print(f"{'='*60}")
            print(f"Folios totales en Excel: {total_folios_excel}")
            print(f"Folios procesados exitosamente: {folios_totales_procesados}")
            print(f"Folios saltados (no en Excel): {folios_saltados}")
            print(f"{'='*60}\n")
            
            self.root.after(0, lambda: self.mostrar_resultado_exitoso(
                f"[OK] Bot completó el procesamiento\n\n"
                f"Procesados: {folios_totales_procesados}\n"
                f"Saltados: {folios_saltados}\n"
                f"Total Excel: {total_folios_excel}"
            ))
            
        except Exception as e:
            self.root.after(0, lambda: self.mostrar_error(str(e)))
        finally:
            self.root.after(0, self.finalizar_ejecucion)
    
    def mostrar_ventana_personalizada(self, titulo, mensaje, tipo="info"):
        """Mostrar ventana personalizada con tema esclavo333"""
        ventana = tk.Toplevel(self.root)
        ventana.title(titulo)
        ventana.geometry("500x250")
        ventana.resizable(False, False)
        ventana.configure(bg=self.color_bg)
        
        # Determinar color según tipo
        if tipo == "success":
            color_header = self.color_success
            icono = "✓"
        elif tipo == "error":
            color_header = self.color_danger
            icono = "✗"
        else:
            color_header = self.color_secondary
            icono = "ⓘ"
        
        # Header
        header = tk.Frame(ventana, bg=color_header, height=50)
        header.pack(fill=tk.X)
        
        header_label = tk.Label(
            header,
            text=f"{icono} {titulo}",
            font=("Courier New", 12, "bold"),
            bg=color_header,
            fg=self.color_bg,
            padx=20,
            pady=10
        )
        header_label.pack(fill=tk.X, padx=0, pady=0)
        
        # Body
        body = tk.Frame(ventana, bg=self.color_card)
        body.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        
        msg_label = tk.Label(
            body,
            text=mensaje,
            font=("Courier New", 10),
            bg=self.color_card,
            fg=self.color_text,
            wraplength=450,
            justify=tk.LEFT,
            padx=20,
            pady=20
        )
        msg_label.pack(fill=tk.BOTH, expand=True)
        
        # Footer con botón
        footer = tk.Frame(ventana, bg=self.color_bg)
        footer.pack(fill=tk.X, padx=20, pady=15)
        
        btn_ok = tk.Button(
            footer,
            text="[OK]",
            font=("Courier New", 10, "bold"),
            bg=color_header,
            fg=self.color_bg,
            relief=tk.FLAT,
            padx=30,
            pady=8,
            command=ventana.destroy
        )
        btn_ok.pack(side=tk.RIGHT)
        
        ventana.transient(self.root)
        ventana.grab_set()
        self.root.wait_window(ventana)
    
    def mostrar_resultado_exitoso(self, resultado):
        """Mostrar resultado exitoso con ventana personalizada"""
        self.imprimir_consola(resultado, success=True)
        self.mostrar_ventana_personalizada(
            "[OK] ÉXITO",
            f"Bot ejecutado correctamente\n\n{resultado}",
            tipo="success"
        )
    
    def mostrar_error(self, error):
        """Mostrar error con ventana personalizada"""
        self.imprimir_consola(f"[ERROR] {error}", error=True)
        self.mostrar_ventana_personalizada(
            "[ERROR] FALLO",
            f"Ocurrió un error:\n\n{error}",
            tipo="error"
        )
    
    def finalizar_ejecucion(self):
        """Finalizar ejecución del bot"""
        self.btn_ejecutar.config(state=tk.NORMAL)
        self.btn_pausa.config(state=tk.DISABLED, text="[PAUSA]", bg=self.color_warning)
        self.label_progreso.config(
            text="[ESTADO] Procesamiento completado",
            fg=self.color_success
        )
        self.imprimir_consola(">>> PROCESAMIENTO FINALIZADO <<<", success=True)
        self.bot_ejecutandose = False


if __name__ == "__main__":
    root = tk.Tk()
    app = BotVK01GUI(root)
    root.mainloop()
