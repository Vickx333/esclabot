# 🤖 ANÁLISIS PARTE 3: LÓGICA DE AUTOMATIZACIÓN (Controller)

## 📋 INTRODUCCIÓN

Esta es la parte **CORE** del bot. Contiene toda la lógica de automatización de cambio de IEPS.

**Archivo**: `flujos/cambio_ieps/controller.py`  
**Líneas de código**: 535 líneas  
**Clase principal**: `CambioIepsController`  
**Métodos**: 6 públicos + helpers  

---

## 🏗️ ARQUITECTURA GENERAL

```
CambioIepsController
│
├─ Inicialización
│  ├─ __init__(driver, df, pausado_ref, callbacks)
│  └─ establecer_ventana_principal(id)
│
├─ Helpers
│  ├─ sleep_inteligente(segundos)
│  └─ (métodos privados)
│
├─ Extracción de datos
│  ├─ extraer_folios_pagina_actual()  ← XPath robusto
│  └─ buscar_folio_en_excel()         ← Búsqueda segura
│
├─ Procesamiento
│  └─ procesar_folio(folio, subtotal, ieps)  ← 200 líneas
│
└─ Orquestación
   └─ ejecutar()  ← Loop principal
```

---

## 📌 CLASE: CambioIepsController

### Inicialización (Línea 11-17)

```python
class CambioIepsController:
    def __init__(self, driver, df_datos, pausado_ref, callbacks):
        self.driver = driver                    # WebDriver de Selenium
        self.df_datos = df_datos                # DataFrame de pandas (Excel)
        self.pausado_ref = pausado_ref          # {'valor': bool} - referencia
        self.callbacks = callbacks              # Dict de funciones callback
        self.ventana_principal_id = None        # ID ventana a regresar
        self.cuenta_ieps = "209-02~IEPS..."    # Cuenta contable objetivo
```

### Parámetros

| Parámetro | Tipo | Descripción |
|-----------|------|-------------|
| `driver` | WebDriver | Navegador Selenium (Chrome) |
| `df_datos` | DataFrame | Excel con folios (FOLIO, SUBTOTAL, IEPS) |
| `pausado_ref` | dict | `{'valor': bool}` - Pausa/reanudación |
| `callbacks` | dict | Funciones callback para comunicación |

### Cuenta IEPS

```python
self.cuenta_ieps = "209-02~IEPS trasladado no cobrado"
```

Esta es la cuenta contable que se debe agregar a cada folio. Formato:
- Código: `209-02`
- Descripción: `IEPS trasladado no cobrado`

---

## 🛠️ MÉTODO 1: sleep_inteligente()

**Ubicación**: Línea 22-30  
**Propósito**: Sleep que respeta pausa/reanudación

### Código

```python
def sleep_inteligente(self, segundos):
    """Sleep que respeta la pausa"""
    tiempo_transcurrido = 0
    intervalo = 0.1
    
    while tiempo_transcurrido < segundos:
        # Mientras pausado, espera
        while self.pausado_ref['valor']:
            time.sleep(0.2)
        
        # Sleep pequeño
        time.sleep(intervalo)
        tiempo_transcurrido += intervalo
```

### Funcionamiento

```
sleep_inteligente(5)  ← Esperar 5 segundos

Simulación:
t=0.0s   pausado=False → sleep 0.1s ✓
t=0.1s   pausado=False → sleep 0.1s ✓
t=0.2s   pausado=False → sleep 0.1s ✓
...
t=2.0s   pausado=True  → Loop espera pausado
t=2.0s   pausado=True  → sleep 0.2s
t=2.2s   pausado=True  → sleep 0.2s
t=2.4s   pausado=False → Continúa
t=2.4s   pausado=False → sleep 0.1s ✓
...
t=5.0s   ✓ COMPLETO

Ventajas:
✅ Respeta pausa sin saltar tiempo
✅ No congelación en pausa
✅ Granularidad 0.1s (preciso)
```

### Ventaja sobre time.sleep()

```python
# ❌ INCORRECTO
time.sleep(5)
user.click_pausa()
# Espera 5 segundos COMPLETOS antes de pausar

# ✅ CORRECTO
self.sleep_inteligente(5)
user.click_pausa()
# Pausa INMEDIATAMENTE, respeta tiempo restante
```

---

## 🔍 MÉTODO 2: extraer_folios_pagina_actual()

**Ubicación**: Línea 32-79  
**Propósito**: Extraer folios de la tabla visible

### Problema

El HTML de Contalink puede variar según versión, navegador, etc.
Necesitamos estrategias múltiples para encontrar los folios.

### Estrategias XPath (línea 35-42)

```python
estrategias_xpath = [
    # 1. Original (esperado)
    ("//table[@id='invoices-grid-table']//tbody//tr//td[1]//a", 
     "XPath original"),
    
    # 2. Sin tbody (variación)
    ("//table[@id='invoices-grid-table']//tr//td[1]//a", 
     "Sin tbody"),
    
    # 3. Por clase específica
    ("//a[@class='invoice-details']", 
     "Links con clase invoice-details"),
    
    # 4. Todos los links en tabla
    ("//table[@id='invoices-grid-table']//a", 
     "Todos los links en tabla"),
    
    # 5. Por href
    ("//a[contains(@href, 'invoices')]", 
     "Links con href de invoices"),
    
    # 6. Fallback genérico
    ("//tr//td//a[not(contains(@class, 'btn'))]", 
     "Links en td sin clase btn"),
]
```

### Lógica de Fallback (línea 44-57)

```python
elementos_folio = []
estrategia_usada = None

# Probar cada estrategia
for xpath, descripcion in estrategias_xpath:
    try:
        print(f"[DEBUG] Intentando: {descripcion}")
        
        # Buscar elementos
        elementos_folio = self.driver.find_elements(By.XPATH, xpath)
        
        # ¿Encontró algo?
        if elementos_folio and len(elementos_folio) > 0:
            print(f"[DEBUG] ✓ Encontrado: {descripcion} ({len(elementos_folio)} elementos)")
            estrategia_usada = descripcion
            break  # ← Usar primera que funciona
    
    except Exception as e:
        print(f"[DEBUG] ✗ Error: {str(e)[:30]}")
        # Continuar a siguiente estrategia
```

### Validación y Extracción (línea 59-71)

```python
# Validar que encontramos algo
if estrategia_usada:
    print(f"[DEBUG] Usando: {estrategia_usada}")
else:
    print(f"[WARN] No encontró folios")
    return []

folios = []

# Extraer texto de cada elemento
for elemento in elementos_folio:
    try:
        folio_texto = elemento.text.strip()
        
        # Solo acepta números
        if folio_texto and folio_texto.isdigit():
            folios.append(folio_texto)
    except Exception as e:
        print(f"[DEBUG] Error extrayendo: {str(e)[:30]}")

print(f"[SCAN] Encontrados: {folios} (Total: {len(folios)})")
return folios
```

### Flujo Visual

```
┌─────────────────────────────────────────┐
│  HTML Tabla (Contalink)                 │
│  <table id="invoices-grid-table">       │
│    <tbody>                              │
│      <tr>                               │
│        <td><a>1234</a></td>             │
│        <td><a>5678</a></td>             │
│      </tr>                              │
│    </tbody>                             │
│  </table>                               │
└─────────────────────────────────────────┘
          ↓
    Estrategia 1
    //table[@id='invoices-grid-table']//tbody//tr//td[1]//a
          ↓
    ✓ Encontrado 2 elementos
    elementos = [<a>1234</a>, <a>5678</a>]
          ↓
    Extrae texto
    folios = ['1234', '5678']
          ↓
    Retorna lista
```

---

## 🔎 MÉTODO 3: buscar_folio_en_excel()

**Ubicación**: Línea 81-92  
**Propósito**: Buscar folio en DataFrame y retornar datos

### Código

```python
def buscar_folio_en_excel(self, folio_buscado):
    """Busca folio en Excel"""
    try:
        # Iterar cada fila
        for idx, row in self.df_datos.iterrows():
            # Convertir: "1234.0" → "1234"
            folio_excel = str(int(float(row['FOLIO'])))
            
            # Comparar strings
            if folio_excel == str(folio_buscado):
                return idx, row  # Retorna índice + fila completa
        
        # No encontrado
        return None, None
    except Exception as e:
        print(f"[WARN] Error: {str(e)[:50]}")
        return None, None
```

### Conversión de Folio

```
Conversión: float → int → string

Excel         Web       Comparación
1234.0  →     1234      str(int(float(1234.0))) == str(1234)
              "1234"    "1234" == "1234"
                        ✓ MATCH

Ventaja:
✅ Maneja decimales de Excel
✅ Normaliza formato
✅ Comparación segura (strings)
```

### DataFrame Esperado

```
FOLIO    SUBTOTAL  IEPS
1234.0   1000.00   160.00
5678.0   2000.00   320.00
9012.0   3000.00   480.00

row = {
    'FOLIO': 1234.0,
    'SUBTOTAL': 1000.00,
    'IEPS': 160.00
}
```

### Retorno

```python
idx, row = buscar_folio_en_excel("1234")

# idx = 0 (índice fila)
# row = Series con FOLIO, SUBTOTAL, IEPS

if idx is None:
    # No encontrado
    folio_saltado += 1
else:
    # Extraer montos
    subtotal = float(row['SUBTOTAL'])
    ieps = float(row['IEPS'])
```

---

## 🎯 MÉTODO 4: procesar_folio()

**Ubicación**: Línea 94-418  
**Propósito**: Procesar UN folio completo  
**Duración**: 30-60 segundos por folio  
**Líneas**: ~325 líneas (método MÁS complejo)

### Fases Principales

```
procesar_folio(folio, subtotal, ieps)
│
├─ FASE 1: Abrir folio (línea 98-114)
│  ├─ Buscar elemento folio clickeable
│  ├─ Scroll a vista
│  ├─ Click
│  └─ Cambiar a nueva pestaña
│
├─ FASE 2: Cargar tabla pólizas (línea 116-130)
│  ├─ Buscar botón toggle
│  ├─ Click toggle 2x
│  └─ Esperar tabla cargue
│
├─ FASE 3: Marcar tabla (línea 132-148)
│  ├─ Buscar elemento accordion
│  ├─ Aplicar CSS border rojo
│  └─ Destaca para debugging
│
├─ FASE 4: Verificar cuenta IEPS (línea 150-178)
│  ├─ Buscar contenido accordion
│  ├─ ¿Existe 209-02?
│  ├─ SI → Saltar (ya procesado)
│  └─ NO → Proceder a agregar
│
├─ FASE 5: Activar edición (línea 180-192)
│  ├─ Buscar botón editar
│  ├─ Click
│  └─ Esperar formulario
│
├─ FASE 6: Agregar asiento (línea 194-204)
│  ├─ Buscar botón "Agregar asiento"
│  ├─ Click
│  └─ Nueva fila aparece
│
├─ FASE 7: Llenar cuenta (línea 206-227)
│  ├─ Buscar input cuenta autocomplete
│  ├─ Escribir "209-02"
│  ├─ Seleccionar opción dropdown
│  └─ Enter
│
├─ FASE 8: Llenar montos (línea 229-267)
│  ├─ Buscar input subtotal (401-01)
│  ├─ Llenar con $subtotal
│  ├─ Buscar input IEPS
│  ├─ Llenar con $ieps
│  └─ Tab (validar)
│
├─ FASE 9: Verificar balanceo (línea 269-418)
│  ├─ Obtener total DEBE
│  ├─ Obtener total HABER
│  ├─ ¿DEBE = HABER?
│  ├─ SI → Guardar
│  └─ NO → Ajustar + Guardar
│
└─ RETORNO
   ├─ True si éxito
   └─ False si error
```

### FASE 1: Abrir Folio (línea 98-114)

```python
print(f"🔗 Abriendo folio {folio}...")

try:
    # Esperar hasta clickeable (5s timeout)
    elemento = WebDriverWait(self.driver, 5).until(
        EC.element_to_be_clickable((
            By.XPATH, 
            f"//table[@id='invoices-grid-table']//a[text()='{folio}']"
        ))
    )
except:
    print(f"  [WARN] No se encontró el folio")
    return False

# Scroll a vista
self.driver.execute_script(
    "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
    elemento
)
self.sleep_inteligente(1)

# Click
elemento.click()
print(f"  [OK] Folio abierto")

# Cambiar a nueva pestaña
self.sleep_inteligente(3)  ← Esperar que abra
ventanas = self.driver.window_handles

if len(ventanas) > 1:
    self.driver.switch_to.window(ventanas[-1])  # Última pestaña
    self.sleep_inteligente(2)
    print(f"  [OK] Cambio a nueva pestaña")
```

**XPath usado**:
```xpath
//table[@id='invoices-grid-table']//a[text()='1234']
```

Encuentra link `<a>` con texto exacto "1234" dentro tabla.

### FASE 2: Cargar Tabla Pólizas (línea 116-130)

```python
print(f"[LOAD] Cargando tabla de pólizas...")

try:
    # Buscar botón toggle
    boton_toggle = WebDriverWait(self.driver, 10).until(
        EC.element_to_be_clickable((By.ID, "poliza-provision-toggle"))
    )
    
    # Scroll y scroll
    self.driver.execute_script(..., boton_toggle)
    self.sleep_inteligente(1)
    
    # Click toggle TWICE
    for i in range(2):
        boton_toggle.click()
        self.sleep_inteligente(2)  # Esperar animación
    
    print(f"  [OK] Tabla cargada")
except Exception as e:
    print(f"  [WARN] Error: {str(e)[:40]}")
```

¿Por qué 2 clicks?
- Click 1: Expande sección
- Click 2: Asegura cargue (toggle puede ser accidental)

### FASE 3: Marcar Tabla (línea 132-148)

```python
print(f"[MARK] Marcando tabla...")

try:
    # Buscar accordion
    accordion = WebDriverWait(self.driver, 10).until(
        EC.presence_of_element_located((By.ID, "accordion1"))
    )
    
    # Buscar tabla dentro
    tabla_polizas = accordion.find_element(
        By.XPATH, 
        ".//table[@class='table table-condensed table-striped']"
    )
    
    # Scroll
    self.driver.execute_script(..., tabla_polizas)
    time.sleep(1)
    
    # Aplicar CSS rojo
    self.driver.execute_script("""
        arguments[0].style.border = '4px solid red !important';
        arguments[0].style.boxShadow = '0 0 20px rgba(255, 0, 0, 1) !important';
    """, tabla_polizas)
    
    print(f"  [OK] Tabla marcada")
except Exception as e:
    print(f"  [WARN] Error: {str(e)[:40]}")
```

**Propósito**: Visual feedback para debugging.
La tabla se pone roja en la pantalla.

### FASE 4: Verificar Cuenta IEPS (línea 150-178)

```python
print(f"[CHECK] Verificando cuenta IEPS...")

try:
    # Buscar accordion body
    accordion_body = WebDriverWait(self.driver, 10).until(
        EC.presence_of_element_located((By.ID, "collapseOne"))
    )
    
    # Obtener contenido texto
    contenido = accordion_body.text
    
    # ¿Existe cuenta?
    cuenta_existe = (
        cuenta_ieps in contenido or 
        "209-02" in contenido
    )
    
    if cuenta_existe:
        print(f"  [OK] Cuenta ya existe")
        
        # Cerrar pestaña
        self.driver.close()
        
        # Volver a ventana principal
        self.driver.switch_to.window(self.ventana_principal_id)
        time.sleep(2)
        
        print(f"  [OK] Folio {folio} ya procesado - Saltado")
        return True  # ← Éxito (no necesita procesamiento)
    
    # No existe → agregar
    print(f"  [ERROR] No existe - Agregando...")
    # ... continúa FASE 5
    
except Exception as e:
    print(f"  [WARN] Error: {str(e)[:40]}")
    return False
```

**Lógica**:
- Si cuenta existe: Folio ya fue procesado antes → Saltar
- Si no existe: Proceder a agregar

### FASE 5-8: Editar, Agregar, Llenar (línea 180-267)

```python
# FASE 5: Activar edición
boton_editar = WebDriverWait(...).until(...)
boton_editar.click()
time.sleep(3)  # Esperar formulario

# FASE 6: Agregar asiento
boton_agregar = WebDriverWait(...).until(...)
boton_agregar.click()
time.sleep(2)  # Esperar fila nueva

# FASE 7: Llenar cuenta
campos_cuenta = self.driver.find_elements(
    By.XPATH, 
    "//input[@class='autocomplete cuenta_contables_id...']"
)
campo_cuenta = campos_cuenta[-1]  # Último elemento (nuevo asiento)

# Escribir código
for caracter in "209-02":
    campo_cuenta.send_keys(caracter)
    self.sleep_inteligente(0.1)

# Seleccionar opción
campo_cuenta.send_keys(Keys.DOWN)
campo_cuenta.send_keys(Keys.RETURN)

# FASE 8: Llenar montos
# Buscar input subtotal
campo_401 = WebDriverWait(...).until(
    EC.presence_of_element_located(
        (By.ID, "factura_polizas_attributes_2_haber")
    )
)
campo_401.clear()
campo_401.send_keys(f"{subtotal:.2f}")
campo_401.send_keys("\t")

# Buscar input IEPS
todos_inputs = self.driver.find_elements(
    By.XPATH, 
    "//input[@class='haber poliza_manual_input_number']"
)
campo_ieps = todos_inputs[-1]  # Último
campo_ieps.clear()
campo_ieps.send_keys(f"{ieps:.2f}")
campo_ieps.send_keys("\t")
```

### FASE 9: Verificar y Guardar (línea 269-418)

```python
print(f"[VERIFY] Verificando totales...")

# Obtener elementos
total_debe_elem = WebDriverWait(...).until(
    EC.presence_of_element_located((By.ID, "total_debe"))
)
total_haber_elem = self.driver.find_element(By.ID, "total_haber")

# Extraer texto
total_debe_texto = total_debe_elem.text.strip()    # "1,160.00"
total_haber_texto = total_haber_elem.text.strip()  # "1,160.00"

print(f"  Total DEBE:  {total_debe_texto}")
print(f"  Total HABER: {total_haber_texto}")

# Comparación simple
if total_debe_texto == total_haber_texto:
    print(f"  [OK] Coinciden - Guardando...")
    
    # Click guardar
    boton_guardar = WebDriverWait(...).until(
        EC.element_to_be_clickable((By.ID, "submit"))
    )
    boton_guardar.click()
    print(f"  [OK] Folio guardado")
    
    # Esperar confirmación
    alert_div = WebDriverWait(...).until(
        EC.presence_of_element_located((By.ID, "alert"))
    )
    
    # Cerrar pestaña
    self.driver.close()
    
    # Volver a lista
    self.driver.switch_to.window(self.ventana_principal_id)
    self.sleep_inteligente(2)
    
    return True  # ← ÉXITO

else:
    # Totales NO coinciden
    print(f"  [WARN] No coinciden")
    
    # Extraer números
    def extraer_numero(texto):
        numeros = re.findall(r'[\d,.]+', texto)
        if numeros:
            return float(numeros[0].replace(',', ''))
        return 0.0
    
    debe_val = extraer_numero(total_debe_texto)    # 1160.00
    haber_val = extraer_numero(total_haber_texto)  # 1000.00
    diferencia = debe_val - haber_val              # 160.00
    
    print(f"  Diferencia: ${abs(diferencia):.2f}")
    
    # Ajustar subtotal
    if diferencia != 0:
        print(f"  [FIX] Ajustando subtotal...")
        nuevo_subtotal = subtotal + diferencia
        
        campo_401.clear()
        campo_401.send_keys(f"{nuevo_subtotal:.2f}")
        campo_401.send_keys("\t")
        
        time.sleep(2)
        
        # Verificar nuevamente
        total_debe_elem = self.driver.find_element(By.ID, "total_debe")
        total_haber_elem = self.driver.find_element(By.ID, "total_haber")
        
        if total_debe_elem.text.strip() == total_haber_elem.text.strip():
            # Ahora sí coinciden
            boton_guardar = WebDriverWait(...).until(...)
            boton_guardar.click()
            # ... guardar como antes
            return True
    
    return False  # ← ERROR
```

### Diagrama FASE 9

```
┌─────────────────────────────────┐
│ Total DEBE:  1,160.00           │
│ Total HABER: 1,160.00           │  ✓ MATCH
└─────────────────────────────────┘
         ↓
    GUARDAR Y RETORNAR True

Escenario 2:
┌─────────────────────────────────┐
│ Total DEBE:  1,160.00           │
│ Total HABER: 1,000.00           │  ❌ NO MATCH
│ Diferencia:  160.00             │
└─────────────────────────────────┘
         ↓
    AJUSTAR SUBTOTAL
    1,000.00 + 160.00 = 1,160.00
         ↓
    VERIFICAR NUEVAMENTE
         ↓
    GUARDAR
```

---

## 🔄 MÉTODO 5: ejecutar()

**Ubicación**: Línea 420-535  
**Propósito**: Orquestación principal (LOOP)  
**Duración**: Minutos a Horas (depende folios)

### Estructura

```python
def ejecutar(self):
    """MAIN: Procesa todas las páginas y folios"""
    try:
        total_folios_excel = len(self.df_datos)
        
        # Logs iniciales
        self.callbacks['imprimir'](
            f"TOTAL FOLIOS EN EXCEL: {total_folios_excel}",
            warning=True
        )
        
        folios_totales_procesados = 0
        folios_saltados = 0
        pagina = 1
        
        # ========== LOOP PRINCIPAL: Por cada página ==========
        while True:
            # 1. Extraer folios página actual
            folios_en_pagina = self.extraer_folios_pagina_actual()
            
            if not folios_en_pagina:
                print(f"[DONE] No hay más folios")
                break  # Salir del loop
            
            # 2. Procesar cada folio
            for folio_str in folios_en_pagina:
                # Respetar pausa
                while self.pausado_ref['valor']:
                    self.sleep_inteligente(0.5)
                
                # Buscar en Excel
                idx, fila = self.buscar_folio_en_excel(folio_str)
                
                if idx is None:
                    print(f"[SKIP] Folio no encontrado en Excel")
                    folios_saltados += 1
                    continue  # Siguiente folio
                
                # Extraer montos
                subtotal = float(fila['SUBTOTAL'])
                ieps = float(fila['IEPS'])
                
                # Log
                self.callbacks['imprimir'](
                    f"[PROC] Folio {folio_str} (${subtotal:.2f} + ${ieps:.2f})"
                )
                self.callbacks['actualizar_folio'](int(folio_str), 'en_progreso')
                
                # PROCESAR
                resultado = self.procesar_folio(folio_str, subtotal, ieps)
                
                # Actualizar estado
                if resultado:
                    folios_totales_procesados += 1
                    self.callbacks['actualizar_folio'](
                        int(folio_str), 
                        'procesado'
                    )
                    self.callbacks['imprimir'](
                        f"[OK] Folio {folio_str} completado",
                        success=True
                    )
                else:
                    self.callbacks['actualizar_folio'](
                        int(folio_str), 
                        'procesado', 
                        error=True
                    )
                    self.callbacks['imprimir'](
                        f"[ERROR] Folio {folio_str}",
                        error=True
                    )
                
                # Actualizar barra progreso
                porcentaje = int(
                    (folios_totales_procesados / total_folios_excel) * 100
                )
                self.callbacks['actualizar_progreso'](
                    porcentaje, 
                    folios_totales_procesados, 
                    total_folios_excel
                )
                
                self.sleep_inteligente(1)  # Pausa entre folios
            
            # 3. Navegar siguiente página
            try:
                print(f"[NEXT] Navegando página siguiente...")
                
                # Intentar múltiples selectores
                boton_siguiente = None
                selectores = [
                    (By.ID, "invoices-grid-table_next"),
                    (By.XPATH, "//a[@class='paginate_button next']"),
                    (By.XPATH, "//a[@id='invoices-grid-table_next']"),
                    (By.XPATH, "//a[@rel='next']"),
                ]
                
                for selector_type, selector_value in selectores:
                    try:
                        elementos = self.driver.find_elements(
                            selector_type, 
                            selector_value
                        )
                        if elementos:
                            boton = elementos[0]
                            
                            # Verificar no deshabilitado
                            clase = boton.get_attribute('class') or ''
                            if 'disabled' not in clase:
                                boton_siguiente = boton
                                print(f"  [OK] Botón encontrado")
                                break
                    except:
                        continue
                
                if boton_siguiente:
                    # Click siguiente
                    self.driver.execute_script(..., boton_siguiente)
                    self.sleep_inteligente(1)
                    boton_siguiente.click()
                    pagina += 1
                    self.sleep_inteligente(3)  # Esperar cargue
                else:
                    print(f"[DONE] No hay botón siguiente")
                    break  # Salir del loop
            
            except Exception as e:
                print(f"[DONE] Error navegando: {str(e)[:50]}")
                break
        
        # 4. Resumen final
        print(f"\n{'='*60}")
        print(f"[RESUMEN] CAMBIO DE IEPS FINALIZADO")
        print(f"  Folios: {folios_totales_procesados}/{total_folios_excel}")
        print(f"  Saltados: {folios_saltados}")
        print(f"  Porcentaje: {int((folios_totales_procesados/total_folios_excel)*100)}%")
        print(f"{'='*60}\n")
        
        self.callbacks['imprimir'](
            f"[FINALIZADO] {folios_totales_procesados}/{total_folios_excel}",
            success=True
        )
    
    except Exception as e:
        print(f"[FATAL] Error: {str(e)}")
        self.callbacks['imprimir'](f"[ERROR FATAL] {str(e)}", error=True)
```

### Flujo Loop

```
PÁGINA 1
├─ Extraer folios: [1234, 5678, 9012]
│
├─ Procesar 1234
│  └─ procesar_folio("1234", 1000, 160)
│     └─ ¿Éxito? SI → folios_procesados += 1
│
├─ Procesar 5678
│  └─ procesar_folio("5678", 2000, 320)
│     └─ ¿Éxito? SI → folios_procesados += 1
│
├─ Procesar 9012
│  └─ procesar_folio("9012", 3000, 480)
│     └─ ¿Éxito? NO → error
│
├─ Click botón siguiente
│
└─ pagina = 2

PÁGINA 2
├─ Extraer folios: [3456, 7890]
│
├─ Procesar 3456
├─ Procesar 7890
│
├─ Click botón siguiente
│
└─ pagina = 3

...

PÁGINA N
├─ Extraer folios: []
│
└─ NO hay folios → BREAK

RESUMEN
├─ Procesados: 98/100
├─ Saltados: 2
└─ Porcentaje: 98%
```

---

## 📊 DIAGRAMA GENERAL

```
ejecutar()
│
├─ LOOP PÁGINAS
│  │
│  ├─ extraer_folios_pagina_actual()
│  │  └─ 6 XPath strategies
│  │
│  ├─ LOOP FOLIOS
│  │  │
│  │  ├─ buscar_folio_en_excel()
│  │  │
│  │  ├─ procesar_folio()
│  │  │  ├─ Abrir folio
│  │  │  ├─ Cargar tabla
│  │  │  ├─ Verificar cuenta
│  │  │  ├─ Editar/Agregar
│  │  │  ├─ Llenar montos
│  │  │  └─ Verificar/Guardar
│  │  │
│  │  ├─ Actualizar UI
│  │  │  ├─ actualizar_folio()
│  │  │  ├─ imprimir()
│  │  │  └─ actualizar_progreso()
│  │  │
│  │  └─ sleep_inteligente(1)
│  │
│  └─ Navegar siguiente página
│
└─ Resumen final
```

---

## 🎯 CALLBACK SYSTEM

Controller se comunica con UI a través de callbacks:

```python
self.callbacks = {
    'imprimir': self.log,              # Enviar log
    'actualizar_progreso': self.actualizar_progreso,
    'actualizar_folio': self.actualizar_folio,
    'sleep_inteligente': sleep_inteligente
}
```

### Uso

```python
# Enviar log
self.callbacks['imprimir'](
    f"[PROC] Folio 1234 (${1000:.2f} + ${160:.2f})"
)

# Actualizar progreso
self.callbacks['actualizar_progreso'](50, 50, 100)  # 50%, 50/100

# Actualizar estado folio
self.callbacks['actualizar_folio'](1234, 'procesado')

# Sleep que respeta pausa
self.callbacks['sleep_inteligente'](1)
```

Cada callback es un **signal** que comunica con main thread.

---

## ⏱️ TIEMPOS APROXIMADOS

| Operación | Tiempo |
|-----------|--------|
| Abrir folio + cambiar pestaña | 5s |
| Cargar tabla pólizas | 4s |
| Editar + agregar asiento | 6s |
| Llenar datos | 3s |
| Verificar + guardar | 5s |
| **Total por folio** | **~30-50s** |

### Ejemplo con 100 folios

```
100 folios × 40s = 4000s = 66 minutos ≈ 1 hora
(varía según velocidad red)
```

---

## ✨ CONCLUSIÓN PARTE 3

El **Controller** es:
- **Robusto**: 6 estrategias XPath, múltiples fallbacks
- **Inteligente**: Detección automática cuenta IEPS
- **Preciso**: Validación contable DEBE=HABER
- **Resiliente**: Ajuste automático de montos
- **Comunicativo**: Callbacks para UI updates
- **Pausable**: Respeta pausa/reanudación

**Lógica de producción** ✅

---

**PARTE 3 COMPLETADA ✅**

---

**Última actualización**: 15 enero 2026  
**Versión análisis**: 3.0

## 🎉 ANÁLISIS COMPLETO TERMINADO

Se completó el análisis de las 3 partes:
1. ✅ **PARTE 1**: UI/Interfaz PyQt5 (650 líneas)
2. ✅ **PARTE 2**: Workers y Threading (450 líneas)
3. ✅ **PARTE 3**: Lógica de Automatización (535 líneas)

**Total**: ~1,635 líneas de código profesional.
