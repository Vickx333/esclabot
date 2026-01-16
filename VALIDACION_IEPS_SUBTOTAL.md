# ✅ VALIDACIÓN: IEPS vs SUBTOTAL

## 📋 Funcionalidad Agregada

Al cargar un archivo Excel con folios, subtotal e IEPS, el bot **automáticamente valida** que:

```
IEPS ≤ SUBTOTAL  (siempre)
```

---

## 🎯 Comportamiento

### Caso 1: Archivo CORRECTO ✅

```
Folio 1234: SUBTOTAL $1,000.00 | IEPS $160.00
            ✓ 160.00 ≤ 1000.00 → OK

Folio 5678: SUBTOTAL $2,000.00 | IEPS $320.00
            ✓ 320.00 ≤ 2000.00 → OK

Resultado: Archivo aceptado ✅
```

### Caso 2: Archivo CON ERROR ❌

```
Folio 1234: SUBTOTAL $1,000.00 | IEPS $160.00
            ✓ 160.00 ≤ 1000.00 → OK

Folio 5678: SUBTOTAL $500.00  | IEPS $800.00
            ❌ 800.00 > 500.00 → ERROR

Folio 9012: SUBTOTAL $200.00  | IEPS $250.00
            ❌ 250.00 > 200.00 → ERROR

Resultado: Alerta VIBRADORA ⚠️
Mensaje:   "ERROR: IEPS NO PUEDE SER MAYOR A SUBTOTAL"
Acción:    Usuario debe corregir y recargar
```

---

## 🔔 Alerta Vibradora

Cuando se detectan errores:

### Visual
- Diálogo con **borde rojo grueso** (3px)
- Icono de advertencia ⚠️
- Botón rojo grande
- Texto en **negrita**

### Efecto de Vibración
- Diálogo **se mueve horizontalmente** 6 veces
- 10px a la izquierda/derecha
- Duración: ~0.3 segundos
- Atrae la atención del usuario

### Mensaje Detallado
```
❌ ERROR EN ARCHIVO

IEPS NO PUEDE SER MAYOR QUE SUBTOTAL

Folios con error:
  • Folio 5678: IEPS $800.00 > SUBTOTAL $500.00 (Fila 3)
  • Folio 9012: IEPS $250.00 > SUBTOTAL $200.00 (Fila 4)

📝 Por favor corrige los valores y carga el archivo de nuevo
```

---

## 💻 Código Implementado

### 1. Validación en callback (_archivo_cargado)

```python
# VALIDAR QUE IEPS NO SEA MAYOR QUE SUBTOTAL
folios_invalidos = []
for idx, row in df.iterrows():
    try:
        folio = int(row['FOLIO'])
        subtotal = float(row['SUBTOTAL'])
        ieps = float(row['IEPS'])
        
        if ieps > subtotal:  # ← Validación
            folios_invalidos.append({
                'folio': folio,
                'subtotal': subtotal,
                'ieps': ieps,
                'fila': idx + 2
            })
    except:
        pass

# Si hay folios inválidos → Error
if folios_invalidos:
    # Construir mensaje detallado
    mensaje = "❌ ERROR EN ARCHIVO\n\n"
    mensaje += "IEPS NO PUEDE SER MAYOR QUE SUBTOTAL\n\n"
    mensaje += "Folios con error:\n"
    
    for item in folios_invalidos[:5]:
        mensaje += f"  • Folio {item['folio']}: IEPS ${item['ieps']:.2f} > SUBTOTAL ${item['subtotal']:.2f} (Fila {item['fila']})\n"
    
    if len(folios_invalidos) > 5:
        mensaje += f"  ... y {len(folios_invalidos) - 5} más\n"
    
    # Mostrar alerta vibradora
    self._mostrar_dialogo_error_vibrador(
        "Error de Validación",
        mensaje
    )
    return  # ← No cargar el archivo
```

### 2. Alerta Vibradora (_mostrar_dialogo_error_vibrador)

```python
def _mostrar_dialogo_error_vibrador(self, titulo, mensaje):
    """Mostrar diálogo de error CON VIBRACIÓN"""
    dialog = QMessageBox(self)
    dialog.setWindowTitle(titulo)
    dialog.setText(mensaje)
    dialog.setIcon(QMessageBox.Warning)  # ⚠️ Icon
    
    # Estilo: borde rojo grueso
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
            padding: 8px 20px;
            font-weight: bold;
            font-size: 11px;
        }}
    """)
    
    # Efecto de vibración
    x, y = self.geometry().x(), self.geometry().y()
    for i in range(6):  # 6 vibraciones
        if i % 2 == 0:
            dialog.move(x + 10, y)  # Derecha
        else:
            dialog.move(x - 10, y)  # Izquierda
        QApplication.processEvents()
        time.sleep(0.05)  # Pausa 50ms
    
    dialog.move(x, y)  # Volver a posición original
    dialog.exec_()
```

### 3. Éxito: Archivo Validado ✅

```python
# Si validación es exitosa
self.imprimir_consola(f"✓ Validación: Todos los IEPS ≤ SUBTOTAL")

self._mostrar_dialogo_exito(
    "Archivo cargado",
    f"✓ Archivo cargado correctamente\n\nTotal de folios: {len(df)}\n✓ Validación de IEPS completada\n\nAhora puedes ejecutar la automatización"
)
```

---

## 🔄 Flujo Completo

```
1. Usuario hace clic en CARGAR ARCHIVO
   ↓
2. Selecciona archivo Excel
   ↓
3. Se carga en thread separado (sin congelar UI)
   ↓
4. Se validan columnas requeridas (FOLIO, SUBTOTAL, IEPS)
   ↓
5. ⚠️ SE VALIDA: IEPS ≤ SUBTOTAL
   │
   ├─ SI HAY ERROR
   │  ├─ Construir mensaje detallado
   │  ├─ Mostrar alerta VIBRADORA
   │  ├─ Botón "OK"
   │  └─ Volver a estado inicial (sin cargar)
   │
   └─ SI ES CORRECTO
      ├─ Cargar DataFrame
      ├─ Mostrar lista de folios
      ├─ Habilitar botón EJECUTAR
      ├─ Mensaje de éxito
      └─ Listo para automatización
```

---

## 📊 Ejemplos

### Ejemplo 1: Archivo correcto

**Excel:**
```
FOLIO    SUBTOTAL   IEPS
1234     1000.00    160.00
5678     2000.00    320.00
9012     3000.00    480.00
```

**Resultado**: ✅ Aceptado
```
✓ Validación: Todos los IEPS ≤ SUBTOTAL
✓ Archivo cargado correctamente
```

---

### Ejemplo 2: Archivo con errores

**Excel:**
```
FOLIO    SUBTOTAL   IEPS
1234     1000.00    160.00  ✓
5678     500.00     800.00  ❌
9012     3000.00    4000.00 ❌
```

**Resultado**: ❌ Rechazado con alerta vibradora

```
❌ ERROR EN ARCHIVO

IEPS NO PUEDE SER MAYOR QUE SUBTOTAL

Folios con error:
  • Folio 5678: IEPS $800.00 > SUBTOTAL $500.00 (Fila 3)
  • Folio 9012: IEPS $4000.00 > SUBTOTAL $3000.00 (Fila 4)

📝 Por favor corrige los valores y carga el archivo de nuevo
```

---

## 🎯 Características

| Aspecto | Descripción |
|--------|-------------|
| **Validación** | Automática al cargar archivo |
| **Criterio** | IEPS ≤ SUBTOTAL (siempre) |
| **Alcance** | Todos los folios del archivo |
| **Error** | Mostrado con alerta vibradora |
| **Detalles** | Folio, IEPS, SUBTOTAL, Fila |
| **Máximo** | Muestra 5 errores + cuenta de resto |
| **Recuperación** | Usuario corrige y recarga |
| **UI** | No se congela durante validación |

---

## 🚀 Beneficios

✅ **Prevención de errores**: Evita procesamiento de datos inválidos  
✅ **Alerta vibradora**: Captura la atención del usuario  
✅ **Detalle**: Menciona folio, valores y número de fila  
✅ **Recuperable**: Usuario puede corregir fácilmente  
✅ **Automático**: No requiere acción del usuario (solo cargar)  
✅ **Performance**: No afecta velocidad del bot  

---

**Cambio realizado**: 15 enero 2026  
**Archivo modificado**: `esclavo333/main.py`  
**Líneas agregadas**: ~60 líneas  
**Métodos añadidos**: 1 (_mostrar_dialogo_error_vibrador)
