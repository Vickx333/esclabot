# 🔧 ANÁLISIS PARTE 2: WORKERS Y THREADING

## 📋 INTRODUCCIÓN

La arquitectura de threading es el **corazón** del bot. Utiliza **QThread + Signals/Slots** (patrón correcto PyQt5) para operaciones no-bloqueantes.

**Líneas de código**: ~450 líneas  
**Classes**: 3 workers + 1 main  
**Signals**: 12+  
**Slots**: 8+  

---

## 🏗️ ARQUITECTURA DE THREADING

### Problema a Resolver

```
❌ PROBLEMA CLÁSICO
┌────────────────────┐
│  Main Thread       │  ← Donde vive PyQt5
│  (UI Response)     │
│                    │
│  Operación lenta:  │  ← Bloqueada
│  • Descargar file  │     (UI congelada)
│  • Conectar web    │     (no responde)
│  • Procesar datos  │
└────────────────────┘

Usuario: "¿Está vivo?"
App: [nada]
```

### Solución Implementada

```
✅ SOLUCIÓN CON THREADS
┌─────────────────────────────────────────┐
│          MAIN THREAD (PyQt5)            │
│  • Renderiza UI                         │
│  • Responde a clicks                    │
│  • Ejecuta SLOTS (callbacks)            │
│  • NUNCA BLOQUEA                        │
└─────────────────────────────────────────┘
           ↑    ↑    ↑
           │    │    └─ WorkerThread
           │    │       (Automatización)
           │    │
           │    └─ CargarArchivoWorker
           │       (Excel)
           │
           └─ AuthWorker
              (Contalink)

Comunicación: SIGNALS → (Thread-safe)
```

---

## 📌 PATRÓN SIGNALS/SLOTS

### Concepto

```
Worker Thread          Main Thread
    │                      │
    ├─ Operación           │
    ├─ Operación           │
    └─ Emit Signal ────────→ Slot ejecuta
                            ↓
                         UI actualiza
```

### Ventajas

✅ **Thread-safe**: PyQt5 maneja sincronización  
✅ **Desacoplado**: Worker no conoce UI  
✅ **Asíncrono**: No espera respuesta  
✅ **Sencillo**: No need locks/mutexes  

---

## 🔌 CLASE 1: CargarArchivoWorker

**Ubicación**: Línea 35-51  
**Propósito**: Cargar Excel sin bloquear UI  
**Duración**: Segundos (rápido)

### Estructura

```python
class CargarArchivoWorker(QObject):  # ← Hereda de QObject (IMPORTANTE)
    
    # Signals (ANTES de __init__)
    completado_signal = pyqtSignal(object)  # Emite: DataFrame
    error_signal = pyqtSignal(str)          # Emite: Mensaje error
    
    def __init__(self, ruta):
        super().__init__()
        self.ruta = ruta  # Guardar parámetro
    
    def run(self):
        try:
            df = pd.read_excel(self.ruta)  # Operación lenta
            self.completado_signal.emit(df)  # ← Notificar éxito
        except Exception as e:
            self.error_signal.emit(str(e))   # ← Notificar error
```

### Signals Definidos

```python
completado_signal = pyqtSignal(object)
    ├─ Emitido cuando: Excel se carga exitosamente
    ├─ Parámetro: DataFrame de pandas
    └─ Conectado a: _archivo_cargado(df, progress)

error_signal = pyqtSignal(str)
    ├─ Emitido cuando: Error al leer archivo
    ├─ Parámetro: Mensaje de error (string)
    └─ Conectado a: _error_cargando(error, progress)
```

### Flujo de Ejecución

```
1. Usuario click [CARGAR ARCHIVO]
   ↓
2. cargar_archivo() en main.py (línea 622)
   ├─ Crear: CargarArchivoWorker(ruta)
   ├─ Crear: QThread()
   │
   ├─ Mover worker → thread
   │  worker.moveToThread(cargar_thread)
   │
   ├─ Conectar signals
   │  cargar_worker.completado_signal.connect(_archivo_cargado)
   │  cargar_worker.error_signal.connect(_error_cargando)
   │
   ├─ Conectar thread started
   │  cargar_thread.started.connect(cargar_worker.run)
   │
   └─ Iniciar thread
      cargar_thread.start()
           ↓
3. [WORKER THREAD] cargar_worker.run()
   ├─ pd.read_excel(ruta)  ← Operación lenta
   │   └─ Toma 1-5 segundos
   │
   └─ Signal: completado_signal.emit(df)
           ↓
4. [MAIN THREAD] Slot: _archivo_cargado(df, progress)
   ├─ Validar columnas
   ├─ self.df_datos = df
   ├─ Actualizar UI
   └─ mostrar_lista_folios()
```

### Uso en main.py

```python
def cargar_archivo(self):
    # Abrir selector archivo
    ruta, _ = QFileDialog.getOpenFileName(...)
    
    # Crear worker
    self.cargar_worker = CargarArchivoWorker(ruta)
    self.cargar_thread = QThread()
    
    # Mover a thread
    self.cargar_worker.moveToThread(self.cargar_thread)
    
    # Conectar signals
    self.cargar_worker.completado_signal.connect(
        lambda df: self._archivo_cargado(df, progress)
    )
    self.cargar_worker.error_signal.connect(
        lambda err: self._error_cargando(err, progress)
    )
    
    # Conectar inicio de thread
    self.cargar_thread.started.connect(self.cargar_worker.run)
    
    # Iniciar
    self.cargar_thread.start()
```

### Callbacks

**_archivo_cargado(df, progress)** (línea 662-689)

```python
def _archivo_cargado(self, df, progress):
    progress.close()  # Cerrar dialog cargando
    
    # Validar columnas requeridas
    requeridas = ['FOLIO', 'SUBTOTAL', 'IEPS']
    faltantes = [c for c in requeridas if c not in df.columns]
    
    if faltantes:
        self._mostrar_dialogo_error(...)  # Error columnas faltantes
        return
    
    # Guardar datos
    self.df_datos = df
    
    # Actualizar UI
    nombre_archivo = os.path.basename(self.cargar_worker.ruta)
    self.label_archivo.setText(f"✓ {nombre_archivo}")
    self.mostrar_lista_folios()  # Renderizar lista
    
    # Habilitar botón ejecutar
    self.btn_ejecutar.setEnabled(True)
    
    # Logs
    self.imprimir_consola(f"✓ Archivo cargado: {nombre_archivo}")
    
    # Mostrar éxito
    self._mostrar_dialogo_exito(...)
    
    # Limpiar thread
    self.cargar_thread.quit()
    self.cargar_thread.wait()
```

---

## 🔌 CLASE 2: AuthWorker

**Ubicación**: Línea 53-79  
**Propósito**: Autenticación con Contalink  
**Duración**: Minutos (usuario inicia sesión)

### Estructura

```python
class AuthWorker(QObject):
    
    # Signals
    mostrar_dialogo_signal = pyqtSignal()
    autenticacion_exitosa_signal = pyqtSignal(str)  # window handle
    error_signal = pyqtSignal(str)
    log_signal = pyqtSignal(str)
    
    def __init__(self, driver):
        super().__init__()
        self.driver = driver  # WebDriver ya creado
    
    def run(self):
        try:
            # Log
            self.log_signal.emit("🌐 Abriendo Contalink...")
            
            # Abrir sitio
            self.driver.get('https://app.contalink.com/login')
            
            # Logs
            self.log_signal.emit("⏳ Esperando autenticación...")
            self.log_signal.emit("Por favor inicia sesión...")
            
            # Pedir diálogo en thread principal
            self.mostrar_dialogo_signal.emit()
            
        except Exception as e:
            # Notificar error
            self.error_signal.emit(str(e))
```

### Signals Definidos

```python
log_signal = pyqtSignal(str)
    ├─ Emitido cuando: Evento importante
    ├─ Parámetro: Mensaje
    └─ Conectado a: imprimir_consola()

mostrar_dialogo_signal = pyqtSignal()
    ├─ Emitido cuando: Sitio cargado, espera usuario
    ├─ Parámetro: Ninguno
    └─ Conectado a: _mostrar_dialogo_autenticacion()

error_signal = pyqtSignal(str)
    ├─ Emitido cuando: Error en Selenium
    ├─ Parámetro: Mensaje error
    └─ Conectado a: _autenticacion_error()

autenticacion_exitosa_signal = pyqtSignal(str)
    ├─ Emitido cuando: Usuario hace click OK
    ├─ Parámetro: Window handle
    └─ No usado directamente en AuthWorker
```

### Flujo de Ejecución

```
1. Usuario click [INICIAR SESIÓN]
   ↓
2. iniciar_sesion() (línea 774)
   ├─ Crear Chrome options
   │  ├─ --disable-blink-features=AutomationControlled
   │  ├─ --start-maximized
   │  ├─ --no-sandbox
   │  └─ --disable-dev-shm-usage
   │
   ├─ Crear WebDriver
   │  ├─ Descargar ChromeDriver
   │  └─ Crear instancia Chrome
   │
   ├─ Crear AuthWorker(driver)
   ├─ Crear QThread()
   │
   ├─ Mover worker → thread
   ├─ Conectar signals
   ├─ Conectar thread.started
   │
   └─ thread.start()
           ↓
3. [WORKER THREAD] AuthWorker.run()
   ├─ log_signal.emit("🌐 Abriendo Contalink...")
   │   └─ [MAIN THREAD] imprimir_consola()
   │
   ├─ driver.get('https://app.contalink.com/login')
   │   └─ Abre Chrome, navega a sitio
   │
   ├─ log_signal.emit("⏳ Esperando autenticación...")
   │   └─ [MAIN THREAD] imprimir_consola()
   │
   └─ mostrar_dialogo_signal.emit()
           ↓
4. [MAIN THREAD] _mostrar_dialogo_autenticacion()
   ├─ Mostrar QMessageBox
   │  └─ "Inicia sesión en el navegador"
   │
   ├─ Usuario inicia sesión en Chrome
   │  ├─ Entra usuario/contraseña
   │  ├─ 2FA si aplica
   │  └─ Navega a lista de facturas
   │
   ├─ Usuario click [OK]
   │   └─ Dialog.exec_() retorna
   │
   └─ _autenticacion_exitosa(window_handle)
           ↓
5. [MAIN THREAD] _autenticacion_exitosa()
   ├─ self.sesion_iniciada = True
   ├─ self.ventana_principal_id = window_handle
   ├─ Actualizar UI
   │  ├─ btn_login.setText("✓ CONECTADO")
   │  ├─ btn_login.setStyleSheet(success_color)
   │  └─ btn_cargar.setEnabled(True)
   │
   ├─ imprimir_consola("✓ Sesión iniciada")
   ├─ _mostrar_dialogo_exito()
   │
   └─ auth_thread.quit()
```

### Métodos Callbacks

**_mostrar_dialogo_autenticacion()** (línea 909-944)

```python
def _mostrar_dialogo_autenticacion(self):
    """Mostrada en MAIN THREAD (seguro)"""
    dialog = QMessageBox(self)
    dialog.setWindowTitle("Autenticación - ESCLABOT-333")
    dialog.setText("""
    🔐 Inicia sesión en Contalink
    
    1. Inicia sesión con credenciales
    2. Navega a lista de facturas
    3. Click OK cuando esté listo
    """)
    
    # Estilo personalizado
    dialog.setStyleSheet(...)
    
    # Mostrar MODAL
    resultado = dialog.exec_()  # Bloquea hasta click OK
    
    if resultado == QMessageBox.Ok:
        self._autenticacion_exitosa(self.driver.current_window_handle)
```

**_autenticacion_exitosa(window_handle)** (línea 946-968)

```python
def _autenticacion_exitosa(self, window_handle):
    """Ejecutado después OK"""
    # Guardar estado
    self.sesion_iniciada = True
    self.ventana_principal_id = window_handle
    
    # Logs
    self.imprimir_consola("✓ Sesión iniciada correctamente")
    
    # Actualizar botones
    self.btn_login.setEnabled(True)
    self.btn_login.setText("✓ CONECTADO")
    self.btn_login.setStyleSheet(self._get_estilo_boton(success_color))
    self.btn_cargar.setEnabled(True)  # Habilitar cargar
    
    # Mostrar éxito
    self._mostrar_dialogo_exito(
        "Conectado",
        "✓ Sesión iniciada correctamente..."
    )
    
    # Terminar thread
    if self.auth_thread:
        self.auth_thread.quit()
```

**_autenticacion_error(mensaje_error)** (línea 970-989)

```python
def _autenticacion_error(self, mensaje_error):
    """Maneja error de autenticación"""
    # Logs
    self.imprimir_consola(f"✗ Error: {mensaje_error}")
    
    # Habilitar botón para reintentar
    self.btn_login.setEnabled(True)
    
    # Cerrar Chrome
    try:
        if self.driver:
            self.driver.quit()
            self.driver = None
    except:
        pass
    
    # Terminar thread
    if self.auth_thread:
        self.auth_thread.quit()
    
    # Mostrar error
    self._mostrar_dialogo_error(
        "Error de conexión",
        f"❌ No se pudo conectar a Contalink\n\n{mensaje_error}"
    )
```

---

## 🔌 CLASE 3: WorkerThread

**Ubicación**: Línea 81-130  
**Propósito**: Ejecutar automatización (procesar folios)  
**Duración**: Minutos-Horas (depende cantidad folios)

### Estructura

```python
class WorkerThread(QObject):
    
    # Signals (5 tipos)
    log_signal = pyqtSignal(str)                    # Logs
    progreso_signal = pyqtSignal(int, int, int)    # Progreso
    folio_signal = pyqtSignal(int, str, bool)      # Estado folio
    completado_signal = pyqtSignal()               # Fin
    error_signal = pyqtSignal(str)                 # Error
    
    def __init__(self, driver, df_datos, pausado_ref, ventana_principal_id):
        super().__init__()
        self.driver = driver
        self.df_datos = df_datos              # DataFrame Excel
        self.pausado_ref = pausado_ref        # {'valor': bool} - ref mutable
        self.ventana_principal_id = ventana_principal_id
        self.ejecutandose = True
    
    def run(self):
        """MAIN: Ejecuta automatización"""
        try:
            # Callbacks para controller
            callbacks = {
                'imprimir': self.log,
                'actualizar_progreso': self.actualizar_progreso,
                'actualizar_folio': self.actualizar_folio,
                'sleep_inteligente': sleep_inteligente
            }
            
            # Log
            self.log("✓ Iniciando automatización")
            
            # Crear controller
            controller = CambioIepsController(
                self.driver,
                self.df_datos,
                self.pausado_ref,  # ← Se pasa por referencia
                callbacks
            )
            
            # Guardar ventana principal
            controller.establecer_ventana_principal(self.ventana_principal_id)
            
            # EJECUTAR (LÓGICA CORE)
            controller.ejecutar()  # ← Aquí ocurre toda la magia
            
            # Log
            self.log("✓ Automatización completada")
            
            # Señal de finalización
            self.completado_signal.emit()
            
        except Exception as e:
            self.log(f"✗ Error: {str(e)}")
            self.error_signal.emit(str(e))
```

### Métodos Callbacks

**log(mensaje)** (línea 104-106)

```python
def log(self, mensaje, success=False, error=False, warning=False):
    """Wrapper para logging"""
    self.log_signal.emit(mensaje)
    # Parámetros success, error, warning son ignorados (compatibilidad)
```

**actualizar_progreso(porcentaje, num_folio, total_folios)** (línea 108-110)

```python
def actualizar_progreso(self, porcentaje, num_folio, total_folios):
    """Emite progreso"""
    self.progreso_signal.emit(porcentaje, num_folio, total_folios)
    
    # Conectado a: actualizar_progreso(porcentaje, num_folio, total)
    # Actualiza: label_contador con "Folios: X | Completados: Y"
```

**actualizar_folio(folio, estado, error)** (línea 112-114)

```python
def actualizar_folio(self, folio, estado='procesado', error=False):
    """Emite estado de folio"""
    self.folio_signal.emit(folio, estado, error)
    
    # Conectado a: actualizar_folio_en_lista(folio, estado, error)
    # Actualiza: item en lista con color según estado
```

### Signals Definidos

```python
log_signal = pyqtSignal(str)
    ├─ Emitido: En cada paso importante
    ├─ Parámetro: Mensaje string
    └─ Conectado a: imprimir_consola_slot()

progreso_signal = pyqtSignal(int, int, int)
    ├─ Emitido: Cada folio completado
    ├─ Parámetros: (porcentaje, num_completado, total)
    └─ Conectado a: actualizar_progreso()

folio_signal = pyqtSignal(int, str, bool)
    ├─ Emitido: Estado de folio cambia
    ├─ Parámetros: (folio, 'procesado', error_bool)
    └─ Conectado a: actualizar_folio_en_lista()

completado_signal = pyqtSignal()
    ├─ Emitido: Cuando termina TODO
    ├─ Parámetro: Ninguno
    └─ Conectado a: _automatizacion_completa()

error_signal = pyqtSignal(str)
    ├─ Emitido: Si hay excepción no capturada
    ├─ Parámetro: Mensaje error
    └─ Conectado a: _automatizacion_error()
```

### Flujo de Ejecución

```
1. Usuario click [EJECUTAR]
   ↓
2. ejecutar_cambio_ieps() (línea 1016)
   ├─ Validar: sesion_iniciada
   ├─ Validar: df_datos cargado
   ├─ Validar: no está ejecutándose
   │
   ├─ self.bot_ejecutandose = True
   ├─ Deshabilitar btn_ejecutar
   ├─ Habilitar btn_pausa
   │
   ├─ Crear: WorkerThread(driver, df, pausado_ref, ventana_id)
   ├─ Crear: QThread()
   │
   ├─ Mover worker → thread
   │  worker.moveToThread(worker_thread)
   │
   ├─ Conectar signals
   │  worker.log_signal.connect(imprimir_consola_slot)
   │  worker.progreso_signal.connect(actualizar_progreso)
   │  worker.folio_signal.connect(actualizar_folio_en_lista)
   │  worker.completado_signal.connect(_automatizacion_completa)
   │  worker.error_signal.connect(_automatizacion_error)
   │
   ├─ Conectar thread.started
   │  worker_thread.started.connect(worker.run)
   │
   └─ worker_thread.start()
           ↓
3. [WORKER THREAD] WorkerThread.run()
   │
   ├─ Crear callbacks dict
   │  {
   │      'imprimir': self.log,
   │      'actualizar_progreso': self.actualizar_progreso,
   │      'actualizar_folio': self.actualizar_folio,
   │      'sleep_inteligente': sleep_inteligente
   │  }
   │
   ├─ Crear: CambioIepsController(...)
   │
   ├─ controller.ejecutar()
   │  └─ LOOP: Procesar cada folio
   │     ├─ Extrae folios tabla
   │     ├─ Para cada folio:
   │     │   ├─ Busca en Excel
   │     │   ├─ Procesa folio
   │     │   ├─ Actualiza estado
   │     │   ├─ Emite signals (log, progreso, folio)
   │     │   │   ↓
   │     │   │   [MAIN THREAD] Actualiza UI
   │     │   │
   │     │   └─ sleep_inteligente(1)
   │     │
   │     ├─ Click botón siguiente
   │     └─ Siguiente página
   │
   ├─ log_signal.emit("✓ Automatización completada")
   │   └─ [MAIN THREAD] imprimir_consola()
   │
   └─ completado_signal.emit()
           ↓
4. [MAIN THREAD] _automatizacion_completa()
   ├─ self.bot_ejecutandose = False
   ├─ Habilitar btn_ejecutar
   ├─ Deshabilitar btn_pausa
   │
   ├─ Mostrar resumen
   │  └─ Folios procesados, tiempo, etc.
   │
   ├─ _mostrar_dialogo_exito("Completado", "...")
   │
   ├─ worker_thread.quit()
   ├─ worker_thread.wait()
   │
   └─ Listo para siguiente ejecución
```

### Pausa/Reanudación

**pausar_bot()** (línea 991-999)

```python
def pausar_bot(self):
    """Toggle pausa"""
    self.pausado_ref['valor'] = not self.pausado_ref['valor']
    #                            ↑
    # REFERENCIA MUTABLE - se modifica
    # Sin crear variable nueva
    
    if self.pausado_ref['valor']:
        self.btn_pausa.setText("⏯ REANUDAR")
        self.imprimir_consola("● PAUSADO")
    else:
        self.btn_pausa.setText("⏸ PAUSA")
        self.imprimir_consola("● REANUDADO")
```

**En controller.py**:

```python
# En CambioIepsController.ejecutar()
while self.pausado_ref['valor']:
    time.sleep(0.2)  # Espera mientras pausado
```

La **referencia de dict** permite que worker thread vea cambios:
- Main thread: `self.pausado_ref['valor'] = True`
- Worker thread ve el cambio inmediatamente
- Loop pausa sin problemas

---

## 🎯 SLOTS (Métodos Callback)

### imprimir_consola(mensaje) - Línea 1045-1052

```python
def imprimir_consola(self, mensaje):
    """Imprime en terminal con timestamp"""
    ts = datetime.now().strftime("%H:%M:%S")
    texto = f"[{ts}] {mensaje}"
    
    self.texto_consola.append(texto)  # Agregar línea
    
    # Auto-scroll al final
    scrollbar = self.texto_consola.verticalScrollBar()
    scrollbar.setValue(scrollbar.maximum())
```

### imprimir_consola_slot(mensaje) - Línea 1054-1056

```python
def imprimir_consola_slot(self, mensaje):
    """Wrapper para slot"""
    self.imprimir_consola(mensaje)
    # Necesario porque log() emite signal
    # que llama a este slot
```

### actualizar_progreso(porcentaje, num, total) - Línea 1058-1060

```python
def actualizar_progreso(self, porcentaje, num_folio, total_folios):
    """Actualiza label de progreso"""
    self.label_contador.setText(
        f"Folios: {total_folios} | Completados: {num_folio}"
    )
    # Actualiza texto en tiempo real
    # Ejemplo: "Folios: 150 | Completados: 45"
```

### _automatizacion_completa() - Línea 1062-1068

```python
def _automatizacion_completa(self):
    """Ejecutado cuando completado_signal emitido"""
    self.bot_ejecutandose = False
    self.btn_ejecutar.setEnabled(True)  # Habilitar para reejecutar
    self.btn_pausa.setEnabled(False)    # Deshabilitar pausa
    # + mostrar resumen
```

---

## 📊 DIAGRAMA DE SIGNALS

```
┌─────────────────────────────────────────────────────┐
│         WORKER THREADS → MAIN THREAD                │
└─────────────────────────────────────────────────────┘

CargarArchivoWorker
├─ completado_signal(df)
│  └─→ _archivo_cargado(df, progress)
│      └─ self.df_datos = df
│      └─ mostrar_lista_folios()
│      └─ btn_ejecutar.setEnabled(True)
│
└─ error_signal(error)
   └─→ _error_cargando(error, progress)
       └─ _mostrar_dialogo_error()

AuthWorker
├─ mostrar_dialogo_signal()
│  └─→ _mostrar_dialogo_autenticacion()
│      └─ Dialog modal
│      └─ Usuario inicia sesión
│
├─ error_signal(error)
│  └─→ _autenticacion_error(error)
│      └─ driver.quit()
│      └─ _mostrar_dialogo_error()
│
└─ log_signal(msg)
   └─→ imprimir_consola(msg)
       └─ self.texto_consola.append()

WorkerThread
├─ log_signal(msg)
│  └─→ imprimir_consola_slot(msg)
│      └─ self.texto_consola.append()
│
├─ progreso_signal(porcentaje, num, total)
│  └─→ actualizar_progreso(porcentaje, num, total)
│      └─ label_contador.setText()
│
├─ folio_signal(folio, estado, error)
│  └─→ actualizar_folio_en_lista(folio, estado, error)
│      └─ item.setText()
│      └─ item.setForeground(color)
│
├─ completado_signal()
│  └─→ _automatizacion_completa()
│      └─ btn_ejecutar.setEnabled(True)
│      └─ mostrar resumen
│
└─ error_signal(error)
   └─→ _automatizacion_error(error)
       └─ _mostrar_dialogo_error(error)
```

---

## 🔐 THREAD SAFETY

### Problemas Evitados

```
❌ INCORRECTO (causa crashes)
def run(self):
    self.label.setText("Hola")  # ← Modifica UI desde worker
    # RuntimeError: cannot access widget from another thread

✅ CORRECTO (seguro)
def run(self):
    self.log_signal.emit("Hola")  # ← Signal (thread-safe)
    
# En main thread:
self.log_signal.connect(self.imprimir_consola)
```

### Referencia Mutable para Pausa

```python
# Inicialización
self.pausado_ref = {'valor': False}

# Pasar a worker
worker = WorkerThread(..., pausado_ref=self.pausado_ref)

# Main thread modifica
self.pausado_ref['valor'] = True

# Worker thread ve cambio
while self.pausado_ref['valor']:
    time.sleep(0.2)  # Pausa

# ¿Por qué funciona?
# Dict es mutable, la referencia es compartida
# No hay copia - acceso al MISMO objeto en memoria
```

---

## 📋 CICLO DE VIDA DE UN THREAD

### CargarArchivoWorker (rápido)

```
1. Crear        [instant]
2. moveToThread [instant]
3. Conectar     [instant]
4. start()      [instant]
5. run()        [1-5s] ← Duración
6. Signal emit  [instant]
7. quit()       [instant]
8. wait()       [instant]
Total: 1-5 segundos
```

### AuthWorker (usuario controla)

```
1. Crear           [instant]
2. moveToThread    [instant]
3. Conectar        [instant]
4. start()         [instant]
5. run()           [0-2min]
   - Abre Chrome
   - driver.get()
   - Signal dialogo
6. Dialogo modal   [indeterminado] ← Usuario inicia sesión
7. Signal éxito    [instant]
8. quit()          [instant]
Total: Minutos (depende usuario)
```

### WorkerThread (duración variable)

```
1. Crear           [instant]
2. moveToThread    [instant]
3. Conectar        [instant]
4. start()         [instant]
5. run()           [minutos-horas] ← Duración
   - Loop por páginas
   - Loop por folios
   - Procesar cada folio
   - Emitir signals
   - sleep_inteligente()
6. completado_signal [instant]
7. quit()          [instant]
Total: Depende cantidad folios
```

---

## ✨ CONCLUSIÓN PARTE 2

Los **Workers y Threading** son:
- **Correctos**: Usan QThread + Signals/Slots (patrón oficial PyQt5)
- **Seguros**: No hay race conditions, thread-safe
- **Eficientes**: UI siempre responde
- **Flexibles**: Fácil agregar más workers
- **Mantenibles**: Código claro y modular

**Arquitectura profesional** ✅

---

**PARTE 2 COMPLETADA ✅**

Cuando estés listo, avisa para continuar con **PARTE 3: Lógica de Automatización**

---

**Última actualización**: 15 enero 2026  
**Versión análisis**: 2.0
