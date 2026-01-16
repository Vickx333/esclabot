# 🎨 ANÁLISIS PARTE 1: UI/INTERFAZ PyQt5

## 📋 INTRODUCCIÓN

La interfaz gráfica de **ESCLABOT-333** está construida completamente en **PyQt5** con un diseño moderno, corporativo y totalmente responsive.

**Líneas de código**: ~650 líneas (de las 1099 totales)  
**Componentes**: 40+ widgets PyQt5  
**Tabs**: 3 (Inicio, Cambio IEPS, Pago Clientes)  
**Paleta de colores**: 10 colores corporativos

---

## 🏗️ ESTRUCTURA JERÁRQUICA

```
EsclaBot333 (QMainWindow)
│
├─ _init_ui()
│  │
│  ├─ header
│  │  └─ Logo "ESCLABOT-333"
│  │
│  ├─ QTabWidget (3 tabs)
│  │  ├─ Tab 0: INICIO (cards)
│  │  ├─ Tab 1: CAMBIO DE IEPS (funcional)
│  │  └─ Tab 2: PAGO CLIENTES (en desarrollo)
│  │
│  └─ footer
│     └─ Info + botón cerrar
│
└─ Métodos de estilo
   ├─ _get_estilo_boton()
   ├─ _get_estilo_tabs()
   ├─ _get_estilo_group()
   └─ _ajustar_color()
```

---

## 🎯 COMPONENTES PRINCIPALES

### 1️⃣ HEADER CORPORATIVO

**Ubicación**: Línea 199-232  
**Tamaño**: 90px de alto  
**Colores**: Primary (#c41e3a - rojo corporativo)

```python
header = QWidget()
header.setStyleSheet(f"""
    QWidget {{
        background-color: {self.colores['primary']};  # Rojo
    }}
""")
header.setFixedHeight(90)

# Contenido
├─ ESCLABOT     [Helvetica 28, Bold, WHITE]
├─ -333         [Helvetica 20, Light]
└─ Subtitle     [Helvetica 9, Light]
```

**Características**:
- ✅ Logo prominente
- ✅ Subtítulo descriptivo
- ✅ Diseño horizontal con stretch
- ✅ Espaciado profesional

---

### 2️⃣ TAB WIDGET (Sistema de tabs)

**Ubicación**: Línea 195-197  
**Cantidad**: 3 pestañas

#### **Tab 0: INICIO** 📋
**Ubicación**: Línea 234-297  
**Propósito**: Dashboard de bienvenida con cards de opciones

**Layout**:
```
┌─────────────────────────────────┐
│  BIENVENIDO A ESCLABOT-333      │  [Título 28pt]
│  Selecciona un módulo...         │  [Subtítulo]
│                                  │
│  ┌──────────────┐  ┌──────────────┐
│  │CAMBIO IEPS   │  │PAGO CLIENTES │
│  │Descripción...|  │Descripción...│
│  │✓ Features   │  │✓ Features   │
│  │[SELECCIONAR]│  │[SELECCIONAR]│
│  └──────────────┘  └──────────────┘
└─────────────────────────────────┘
```

**Cards**:
- **Card 1: Cambio IEPS**
  - Título: "CAMBIO DE IEPS"
  - Descripción: "Procesamiento automático de cambios"
  - Features: Validación, cambio cuentas, balance, guardado
  - Botón: "SELECCIONAR" → Tab index 1

- **Card 2: Pago Clientes**
  - Título: "PAGO DE CLIENTES"
  - Descripción: "Gestión automática de pagos"
  - Features: Procesamiento, validación, reportes, auditoría
  - Botón: "SELECCIONAR" → Tab index 2

**Implementación de Card** (línea 299-365):
```python
def _crear_card(self, titulo, descripcion, features, color, tab_index):
    frame = QFrame()
    
    # Estructura: Header + Content
    ├─ Header (QWidget)
    │  └─ Color de fondo: color param
    │     Altura fija: 70px
    │     Título: Bold 14pt
    │
    └─ Content (QWidget)
       ├─ Descripción: 10pt
       ├─ Features: 9pt (lista)
       └─ Botón SELECCIONAR
          └─ Click → tabs.setCurrentIndex(tab_index + 1)
```

---

#### **Tab 1: CAMBIO DE IEPS** ⚙️
**Ubicación**: Línea 367-449  
**Propósito**: Interfaz principal de automatización

**Layout**: 2 columnas (Left + Right)

```
┌──────────────────┬────────────────────────────┐
│ LEFT PANEL       │  RIGHT PANEL               │
│                  │                            │
│ PASO 1           │  ┌──────────────────────┐ │
│ AUTENTICACIÓN    │  │ REGISTRO DE FOLIOS   │ │
│ [INICIAR SESIÓN] │  │ Folios: 100 | 0      │ │
│                  │  │ [List de folios...]  │ │
│ PASO 2           │  │                      │ │
│ CARGAR DATOS     │  └──────────────────────┘ │
│ [CARGAR] ✓ Arc  │  ┌──────────────────────┐ │
│                  │  │ TERMINAL DE EVENTOS  │ │
│ PASO 3           │  │ [Logs en tiempo real]│ │
│ EJECUTAR         │  │                      │ │
│ [EJECUTAR] [⏸]  │  │                      │ │
│                  │  └──────────────────────┘ │
└──────────────────┴────────────────────────────┘
```

**Elementos LEFT PANEL**:

1. **PASO 1: AUTENTICACIÓN** (línea 373-379)
   ```python
   self.btn_login = QPushButton("▶ INICIAR SESIÓN")
   - Color: PRIMARY (#c41e3a)
   - Altura: 40px
   - Font: Helvetica 9, Bold
   - Connected: self.iniciar_sesion()
   ```

2. **PASO 2: CARGAR DATOS** (línea 381-391)
   ```python
   self.btn_cargar = QPushButton("📁 CARGAR ARCHIVO")
   self.label_archivo = QLabel("[SIN ARCHIVO]")
   - Botón: PRIMARY color
   - Label: Actualiza con ruta archivo
   - Connected: self.cargar_archivo()
   ```

3. **PASO 3: EJECUTAR** (línea 393-407)
   ```python
   self.btn_ejecutar = QPushButton("▶ EJECUTAR")
   self.btn_pausa = QPushButton("⏸ PAUSA")
   - Ejecutar: SUCCESS color (#059669)
   - Pausa: WARNING color
   - Ambos deshabilitados hasta cargar archivo
   - Connected: ejecutar_cambio_ieps(), pausar_bot()
   ```

**Elementos RIGHT PANEL**:

1. **REGISTRO DE FOLIOS** (línea 410-427)
   ```python
   self.label_contador = QLabel("Folios: 0 | Completados: 0")
   self.lista_folios = QListWidget()
   
   - Estructura: Dict {folio: QListWidgetItem}
   - Colores de estado:
     ├─ Normal: text_light (gris)
     ├─ Procesado: success (verde) [✓]
     ├─ En progreso: warning (amarillo) [⟳]
     └─ Error: danger (rojo) [✗]
   
   - Altura máxima: 150px
   - Font: Helvetica 8
   ```

2. **TERMINAL DE EVENTOS** (línea 429-445)
   ```python
   self.texto_consola = QTextEdit()
   
   - ReadOnly: True
   - Font: Courier 8 (monoespaciado)
   - Fondo: bg color (#f8f9fa)
   - Texto: text color (#111827)
   
   - Método: imprimir_consola(mensaje)
     └─ Agrega timestamp + prefijo
     └─ Auto-scroll al final
   ```

---

#### **Tab 2: PAGO CLIENTES** 💳
**Ubicación**: Línea 451-478  
**Propósito**: Módulo futuro (en desarrollo)

**Contenido**:
- Título: "PAGO DE CLIENTES"
- Estado: "MÓDULO EN DESARROLLO"
- Descripción: Características planeadas
- Features listadas: Procesamiento, validación, reportes, etc.

---

### 3️⃣ FOOTER CORPORATIVO

**Ubicación**: Línea 530-552  
**Tamaño**: 50px de alto  
**Colores**: Secondary (#374151 - gris oscuro)

```python
footer = QWidget()
footer.setStyleSheet(f"background-color: {self.colores['secondary']};")

- Contenido izquierdo:
  └─ "ESCLABOT-333 v5.0 • Plataforma de Automatización • © 2026"
     Font: Helvetica 8, WHITE

- Contenido derecho:
  └─ Botón "✕ CERRAR"
     Color: DANGER (#dc2626)
     Connected: self.close()
```

---

## 🎨 SISTEMA DE COLORES

**Ubicación**: `config/colores.py`  
**Uso**: CSS-like QSS (Qt Style Sheets)

```python
COLORES = {
    'primary':      '#c41e3a',  # Rojo corporativo (botones principales)
    'secondary':    '#374151',  # Gris oscuro (footer, secondary)
    'bg':           '#f8f9fa',  # Gris claro (fondo principal)
    'card':         '#ffffff',  # Blanco (cards, panels)
    'text':         '#111827',  # Casi negro (texto principal)
    'text_light':   '#6b7280',  # Gris medio (texto secundario)
    'success':      '#059669',  # Verde (estados exitosos)
    'danger':       '#dc2626',  # Rojo (errores)
    'warning':      '#f59e0b',  # Amarillo (advertencias)
    'border':       '#e5e7eb',  # Gris borde
    'accent':       '#06b6d4',  # Cyan (alternativo)
}
```

**Aplicación en QSS**:
```python
QWidget {
    background-color: #c41e3a;  /* color['primary'] */
    color: white;               /* texto */
    border: 1px solid #e5e7eb;  /* border */
    border-radius: 4px;         /* esquinas redondeadas */
}
```

---

## 🎯 MÉTODOS DE ESTILO

### _get_estilo_boton(color) - Línea 554-572

Genera QSS dinámico para botones:

```python
def _get_estilo_boton(self, color):
    return f"""
        QPushButton {{
            background-color: {color};         # Color base
            color: white;
            border: none;
            border-radius: 4px;
            padding: 8px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background-color: {self._ajustar_color(color, -25)};  # Más oscuro
        }}
        QPushButton:pressed {{
            background-color: {self._ajustar_color(color, -50)};  # Mucho más oscuro
        }}
        QPushButton:disabled {{
            background-color: #d1d5db;        # Gris deshabilitado
            color: #9ca3af;
        }}
    """
```

**Estados de botón**:
- Normal: Color base
- Hover: -25 luminosidad (hover effect)
- Pressed: -50 luminosidad (click effect)
- Disabled: Gris (#d1d5db)

### _get_estilo_group() - Línea 574-588

Para QGroupBox:

```python
QGroupBox {
    color: {text};                              # Título
    border: 2px solid {primary};               # Borde rojo
    border-radius: 6px;
    margin-top: 8px;
    padding-top: 10px;
    font-weight: bold;
    font-size: 10px;
}
```

### _get_estilo_tabs() - Línea 590-610

Para QTabWidget:

```python
QTabBar::tab {
    background-color: {bg};                     # Gris claro
    color: {text};
    padding: 8px 20px;
    font-weight: bold;
}

QTabBar::tab:selected {
    background-color: {card};                   # Blanco
    color: {primary};                           # Rojo
    border-bottom: 3px solid {primary};        # Línea roja abajo
}
```

### _ajustar_color(color, ajuste) - Línea 612-620

Ajusta luminosidad de color hex:

```python
def _ajustar_color(self, color, ajuste):
    """
    Convierte #c41e3a a RGB
    Suma/resta ajuste a cada componente
    Convierte de vuelta a hex
    
    Ejemplo:
    color = '#c41e3a' (rojo)
    ajuste = -25
    resultado = '#aa1b2f' (rojo más oscuro)
    """
    hex_color = color.lstrip('#')
    r = int(hex_color[0:2], 16)  # c4 → 196
    g = int(hex_color[2:4], 16)  # 1e → 30
    b = int(hex_color[4:6], 16)  # 3a → 58
    
    r = max(0, min(255, r + ajuste))  # Clamp 0-255
    g = max(0, min(255, g + ajuste))
    b = max(0, min(255, b + ajuste))
    
    return f'#{r:02x}{g:02x}{b:02x}'  # Formato hex
```

---

## 📊 MÉTODOS DE CARGA DE DATOS

### cargar_archivo() - Línea 622-660

Carga archivo Excel de forma **NO BLOQUEANTE**:

```
Usuario → Click [CARGAR ARCHIVO]
    ↓
cargar_archivo()
    ├─ Validar: ¿sesión iniciada?
    │   └─ Si no: Mostrar error
    │
    ├─ QFileDialog.getOpenFileName()
    │   └─ Mostrar selector de archivos
    │
    ├─ Crear QProgressDialog
    │   └─ "Cargando archivo..."
    │
    ├─ Crear CargarArchivoWorker
    │   ├─ Pasar ruta archivo
    │   └─ Conectar signals
    │
    ├─ Crear QThread
    │   ├─ Mover worker → thread
    │   ├─ thread.started → worker.run()
    │   └─ worker.completado_signal → _archivo_cargado()
    │   └─ worker.error_signal → _error_cargando()
    │
    └─ thread.start()
       └─ Ejecuta en thread separado (NO BLOQUEA UI)
```

**Características**:
- ✅ No bloquea interfaz
- ✅ Muestra progreso
- ✅ Manejo de errores
- ✅ Validación de columnas

### _archivo_cargado(df, progress) - Línea 662-689

Callback cuando se carga exitosamente:

```python
def _archivo_cargado(self, df, progress):
    progress.close()
    
    # Validar columnas requeridas
    requeridas = ['FOLIO', 'SUBTOTAL', 'IEPS']
    
    # Si faltan columnas → Mostrar error
    
    # Si OK → 
    self.df_datos = df  # Guardar DataFrame
    self.label_archivo.setText("✓ nombre_archivo.xlsx")
    self.mostrar_lista_folios()  # Actualizar UI
    self.btn_ejecutar.setEnabled(True)  # Habilitar botón
    
    self._mostrar_dialogo_exito("Cargado", "...")
```

### mostrar_lista_folios() - Línea 740-757

Renderiza lista de folios:

```python
def mostrar_lista_folios(self):
    self.lista_folios.clear()
    
    for idx, row in self.df_datos.iterrows():
        folio = int(row['FOLIO'])
        
        item = QListWidgetItem(f"  ◾ [{idx+1:2d}] {folio}")
        item.setFont(QFont("Helvetica", 8))
        item.setForeground(QColor(self.colores['text_light']))  # Gris
        
        self.lista_folios.addItem(item)
        self.lista_folios_items[folio] = item  # Guardar referencia
```

**Dict de folios**:
```python
self.lista_folios_items = {
    1234: <QListWidgetItem>,
    1235: <QListWidgetItem>,
    1236: <QListWidgetItem>,
    ...
}
```

Permite actualizar después: `self.lista_folios_items[1234].setText("...")`

### actualizar_folio_en_lista(folio, estado, error) - Línea 759-772

Actualiza estado visual de folio:

```python
def actualizar_folio_en_lista(self, folio, estado='procesado', error=False):
    item = self.lista_folios_items[folio]  # Obtener item
    
    if error:
        item.setText(f"  ✗ {folio} [ERROR]")
        item.setForeground(QColor(self.colores['danger']))  # Rojo
    
    elif estado == 'procesado':
        item.setText(f"  ✓ {folio} [OK]")
        item.setForeground(QColor(self.colores['success']))  # Verde
    
    else:  # en_progreso
        item.setText(f"  ⟳ {folio} [...]")
        item.setForeground(QColor(self.colores['warning']))  # Amarillo
```

**Estados visuales**:
- ◾ text_light: Sin procesar
- ⟳ warning: En progreso
- ✓ success: Procesado OK
- ✗ danger: Error

---

## 💬 DIÁLOGOS PERSONALIZADOS

### _mostrar_dialogo_exito() - Línea 713-738

QMessageBox elegante para éxito:

```python
dialog = QMessageBox(self)
dialog.setWindowTitle(titulo)
dialog.setText(mensaje)
dialog.setIcon(QMessageBox.Information)  # Ícono info

dialog.setStyleSheet(f"""
    QMessageBox {{
        background-color: {self.colores['card']};  # Blanco
    }}
    QPushButton {{
        background-color: {self.colores['success']};  # Verde
        color: white;
        border-radius: 4px;
        padding: 6px 20px;
        font-weight: bold;
        min-width: 60px;
    }}
""")

dialog.exec_()  # Mostrar modal
```

**Características**:
- ✅ Fondo blanco corporativo
- ✅ Botón verde para OK
- ✅ Hover effect
- ✅ Font personalizado

### _mostrar_dialogo_error() - Línea 690-712

Similar a éxito pero:
- Color: DANGER (rojo)
- Ícono: QMessageBox.Critical
- Botón: Rojo

---

## 📱 LAYOUT MANAGEMENT

### Jerarquía de Layouts

```
QMainWindow (self)
    ↓
central = QWidget()
    ↓
main_layout = QVBoxLayout()
    ├─ header (QWidget)
    ├─ tabs = QTabWidget()
    │   ├─ tab_inicio (QWidget)
    │   │   ├─ QVBoxLayout
    │   │   │   ├─ Título
    │   │   │   ├─ Subtítulo
    │   │   │   ├─ cards_layout (QHBoxLayout)
    │   │   │   │   ├─ card1 (QFrame)
    │   │   │   │   └─ card2 (QFrame)
    │   │   │   └─ Stretch
    │   │
    │   ├─ tab_cambio_ieps (QWidget)
    │   │   └─ layout = QGridLayout(2 cols)
    │   │       ├─ col 0: left_layout (pasos)
    │   │       │   ├─ paso1_group (QGroupBox)
    │   │       │   ├─ paso2_group (QGroupBox)
    │   │       │   └─ paso3_group (QGroupBox)
    │   │       │
    │   │       └─ col 1: right_layout (folios + consola)
    │   │           ├─ folios_group (QGroupBox)
    │   │           └─ console_group (QGroupBox)
    │   │
    │   └─ tab_pago_clientes (QWidget)
    │
    └─ footer (QWidget)
```

### Propiedades de Layout

```python
layout.setContentsMargins(left, top, right, bottom)  # Espacios internos
layout.setSpacing(px)                               # Espacio entre items
layout.addStretch()                                 # Espacio flexible
layout.addWidget(widget, stretch)                   # Agregar widget
layout.addLayout(sublayout)                         # Agregar sublayout
```

---

## 🔌 CONEXIONES DE SEÑALES

### Signals conectados en __init__:

```python
self.btn_login.clicked.connect(self.iniciar_sesion)
self.btn_cargar.clicked.connect(self.cargar_archivo)
self.btn_ejecutar.clicked.connect(self.ejecutar_cambio_ieps)
self.btn_pausa.clicked.connect(self.pausar_bot)
btn_cerrar.clicked.connect(self.close)
btn_seleccionar.clicked.connect(lambda: tabs.setCurrentIndex(index))
```

### Signals de Workers:

```python
self.cargar_worker.completado_signal.connect(self._archivo_cargado)
self.cargar_worker.error_signal.connect(self._error_cargando)
```

---

## 📏 DIMENSIONES Y GEOMETRÍA

```python
Ventana:
├─ Tamaño: 1600 x 900 px
├─ Mínimo: 1400 x 800 px
├─ Centrada automáticamente

Header:
├─ Alto fijo: 90 px
├─ Márgenes: 30px (left/right), 15px (top/bottom)
├─ Espaciado: 20px

Tabs:
├─ Altura: 100% - 90px (header) - 50px (footer)
├─ Ancho: 100%

Footer:
├─ Alto fijo: 50px
├─ Márgenes: 30px (left/right)
└─ Alineación: Horizontal (izquierda + stretch + derecha)

Cards:
├─ Header: 70px alto
├─ Contenido: Variable
└─ Botón: 40px alto (mínimo)

Grupos (QGroupBox):
├─ Márgenes: 15px interiores
├─ Borde: 2px sólido rojo
├─ Border-radius: 6px
└─ Padding top: 10px

Lista folios:
├─ Alto máximo: 150px
├─ Font: Helvetica 8

Consola:
├─ Alto: 2x (respecto a lista)
├─ Font: Courier 8 (monoespaciado)
└─ ReadOnly: True
```

---

## 🎯 PUNTOS CLAVE DE LA UI

✅ **Responsive**: Se adapta a diferentes tamaños  
✅ **Corporativo**: Paleta de colores profesional  
✅ **Intuitivo**: 3 pasos claramente marcados  
✅ **Feedback inmediato**: Estados visuales claros  
✅ **No bloqueante**: Usa workers para operaciones lentas  
✅ **Accesible**: Contraste suficiente, fuentes legibles  
✅ **Consistente**: Mismo estilo en toda la app  
✅ **Modular**: Fácil agregar nuevos tabs/componentes  

---

## 📊 ESTADÍSTICAS DE LA UI

| Métrica | Valor |
|---------|-------|
| Líneas de código | ~650 |
| Métodos | 20+ |
| QWidgets | 40+ |
| QLayouts | 15+ |
| Colors | 10 |
| Font sizes | 6 |
| Hover effects | 5+ |
| Custom stylesheets | 4 |
| Dialogs | 2 |

---

## 🚀 FLUJO DE USUARIO

```
1. INICIO
   ├─ Mostrar ventana (1600x900)
   ├─ Cargar header
   ├─ Cargar 3 tabs
   └─ Mostrar tab INICIO

2. USUARIO SELECCIONA "CAMBIO IEPS"
   ├─ Click "SELECCIONAR" en card
   ├─ Switch a tab CAMBIO IEPS
   └─ Ver 3 pasos

3. USUARIO HACE CLICK "INICIAR SESIÓN"
   ├─ AuthWorker se inicia
   ├─ Chrome se abre
   ├─ Dialog pide usuario/contraseña
   └─ Button se activa (verde)

4. USUARIO CARGA ARCHIVO
   ├─ Click "CARGAR ARCHIVO"
   ├─ QFileDialog
   ├─ CargarArchivoWorker procesa
   ├─ Lista de folios se rellena
   ├─ Button EJECUTAR se habilita
   └─ Dialog de éxito

5. USUARIO HACE CLICK "EJECUTAR"
   ├─ WorkerThread inicia
   ├─ Comienza procesamiento
   ├─ Consola muestra logs
   ├─ Folios cambian color según estado
   ├─ Barra de progreso avanza
   └─ Al finalizar: Dialog de resumen

6. USUARIO CIERRA
   ├─ Click botón "✕ CERRAR"
   ├─ Cierra Chrome
   ├─ Finaliza threads
   └─ Cierra aplicación
```

---

## ✨ CONCLUSIÓN PARTE 1

La interfaz PyQt5 es:
- **Profesional**: Diseño corporativo consistente
- **Funcional**: Flujo intuitivo de 3 pasos
- **Performante**: No bloquea UI con workers
- **Extensible**: Fácil agregar más tabs/features
- **Responsiva**: Adapta a diferentes resoluciones

**PARTE 1 COMPLETADA ✅**

Cuando estés listo, avisa para continuar con **PARTE 2: Workers y Threading**

---

**Última actualización**: 15 enero 2026  
**Versión análisis**: 1.0
