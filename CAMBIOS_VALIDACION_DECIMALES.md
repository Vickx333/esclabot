# 🔧 CAMBIOS: Validación de Decimales con Tolerancia

## 📋 Problema Original

Cuando se validaba que **DEBE = HABER**, usaba comparación exacta de strings:

```python
if total_debe_texto == total_haber_texto:  # ❌ COMPARACIÓN EXACTA
    # Guardar
```

### Problemas

1. **Diferencias de centavos** (.01, .02): Rechazaba folios válidos
2. **Variaciones de redondeo**: Formatos diferentes (1000.00 vs 1,000.00)
3. **Errores de cálculo** en frontend: Hasta .03 de diferencia

### Ejemplos que fallaban

```
DEBE:  $1,160.01  ← Contalink rendondea a .01
HABER: $1,160.00  ← Frontend suma exacto

Resultado: ❌ NO CUADRA (pero debería)
```

---

## ✅ Solución Implementada

### Cambio Principal: Tolerancia de 5 Centavos

```python
# Extraer valores numéricos
debe_val = extraer_numero(total_debe_texto)      # 1160.01
haber_val = extraer_numero(total_haber_texto)    # 1160.00
diferencia = abs(debe_val - haber_val)           # 0.01

# Tolerancia: hasta 0.05 (5 centavos)
tolerancia = 0.05
cuadra = diferencia <= tolerancia                # ✅ 0.01 <= 0.05 = TRUE
```

### Flujo Mejorado

```
┌─────────────────────────────────────────┐
│ 1. Obtener totales                      │
│    DEBE:  $1,160.01                     │
│    HABER: $1,160.00                     │
└─────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────┐
│ 2. Extraer números float                │
│    debe_val = 1160.01                   │
│    haber_val = 1160.00                  │
└─────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────┐
│ 3. Calcular diferencia absoluta         │
│    diferencia = 0.01                    │
└─────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────┐
│ 4. Comparar con tolerancia              │
│    0.01 <= 0.05 ?                       │
│    ✅ SI → CUADRA Y GUARDA              │
└─────────────────────────────────────────┘
```

---

## 🎯 Cambios en el Código

### ANTES (línea 283-312)

```python
if total_debe_texto == total_haber_texto:  # ❌ Comparación exacta
    print(f"  [OK] Totales coinciden - Guardando...")
    # ... guardar
else:
    # Extraer números después
    debe_val = extraer_numero(...)
    # ... ajustar o fallar
```

**Problema**: Si `"1160.01" != "1160.00"` → Fallaba aunque debería pasar

---

### DESPUÉS (línea 283-350)

```python
# Extraer números PRIMERO
def extraer_numero(texto):
    numeros = re.findall(r'[\d,.]+', texto)
    if numeros:
        return float(numeros[0].replace(',', ''))
    return 0.0

debe_val = extraer_numero(total_debe_texto)
haber_val = extraer_numero(total_haber_texto)
diferencia = abs(debe_val - haber_val)

# Tolerancia: hasta 0.05 (5 centavos)
tolerancia = 0.05
cuadra = diferencia <= tolerancia

if cuadra:  # ✅ Comparación con tolerancia
    print(f"  [OK] Totales cuadran (diferencia: ${diferencia:.4f}) - Guardando...")
    # ... guardar
else:
    # Diferencia es demasiado grande
    # Ajustar montos
    if campo_haber_401 and abs(diferencia) > 0.0:
        nuevo_subtotal = subtotal + (debe_val - haber_val)
        # ... ajustar y reintentar
```

**Ventaja**: Usa comparación numérica con tolerancia

---

## 📊 Escenarios Cubiertos

### Escenario 1: Diferencia pequeña (✅ ACEPTA)

```
DEBE:  $1,000.01
HABER: $1,000.00
Diferencia: 0.01

0.01 <= 0.05 ?  ✅ SI
Resultado: GUARDA
```

### Escenario 2: Diferencia mediana (✅ ACEPTA)

```
DEBE:  $2,000.03
HABER: $2,000.00
Diferencia: 0.03

0.03 <= 0.05 ?  ✅ SI
Resultado: GUARDA
```

### Escenario 3: Diferencia grande (❌ RECHAZA e INTENTA AJUSTAR)

```
DEBE:  $3,000.10
HABER: $3,000.00
Diferencia: 0.10

0.10 <= 0.05 ?  ❌ NO
Resultado: AJUSTA subtotal + 0.10 y reintenta
```

### Escenario 4: Después del ajuste (✅ ACEPTA)

```
Ajuste: nuevo_subtotal = 1000 + 0.10 = 1000.10

DEBE:  $3,000.10
HABER: $3,000.10
Diferencia: 0.00

0.00 <= 0.05 ?  ✅ SI
Resultado: GUARDA
```

---

## 🔧 Parámetro Configurable

La tolerancia está configurada a **0.05 (5 centavos)**:

```python
tolerancia = 0.05  # ← Cambiar si es necesario
```

### Si necesitas cambiar:

- **Más estricto**: `tolerancia = 0.01` (solo 1 centavo)
- **Más laxo**: `tolerancia = 0.10` (hasta 10 centavos)

---

## 📝 Logs Mejorados

### Cuando cuadra (tolerancia OK)

```
[VERIFY] Verificando totales...
  Total DEBE: $1,160.01
  Total HABER: $1,160.00
  [OK] Totales cuadran (diferencia: $0.0100) - Guardando...
  [OK] Folio guardado
```

### Cuando NO cuadra (excede tolerancia)

```
[VERIFY] Verificando totales...
  Total DEBE: $3,000.10
  Total HABER: $3,000.00
  [WARN] Totales no coinciden (diferencia > tolerancia):
     DEBE: $3,000.10 ($3000.10)
     HABER: $3,000.00 ($3000.00)
     Diferencia: $0.1000 (tolerancia: $0.05)
  [FIX] Ajustando monto en 401-01 por $0.1000...
    [OK] Monto ajustado a $1000.10
  Nueva verificación:
    DEBE: $3,000.10 ($3000.10)
    HABER: $3,000.10 ($3000.10)
    Diferencia: $0.0000
  [OK] Totales ahora cuadran - Guardando...
```

---

## ✨ Beneficios

| Aspecto | Antes | Después |
|--------|-------|---------|
| Comparación | String exacto | Numérica con tolerancia |
| Diferencias pequeñas | ❌ Rechazaba | ✅ Acepta |
| Variaciones formato | ❌ Problemas | ✅ Normaliza |
| Ajuste automático | ❌ Si fallaba | ✅ Intenta ajustar |
| Precisión | .00 exacto | Hasta 0.05 |
| Tasa éxito | Baja | **MUCHO MÁS ALTA** |

---

## 🚀 Resultado Final

**Antes**: Rechazaba folios con diferencias legales de centavos  
**Después**: Acepta diferencias hasta 5 centavos, intenta ajustar si es mayor

**Impacto**: 
- 🔹 Muchos más folios se guardan automáticamente
- 🔹 Menos ajustes manuales necesarios
- 🔹 Mejor tasa de éxito de automatización

---

**Cambio realizado**: 15 enero 2026  
**Archivo modificado**: `esclavo333/flujos/cambio_ieps/controller.py`  
**Líneas**: 283-380 (aproximadamente)
