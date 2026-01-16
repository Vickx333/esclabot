"""
Test de la lógica de VERIFICACIÓN DEBE vs HABER
Simula los casos principales de suma y resta
"""

import re

def extraer_numero(texto):
    """Extrae número de texto con formato moneda (igual al código principal)"""
    numeros = re.findall(r'[\d,.]+', texto)
    if numeros:
        return float(numeros[0].replace(',', ''))
    return 0.0


def test_caso(nombre, total_debe, total_haber, subtotal_actual, ieps_actual):
    """
    Simula un caso de verificación
    """
    print(f"\n{'='*70}")
    print(f"TEST: {nombre}")
    print(f"{'='*70}")
    
    # Valores iniciales
    print(f"\n📊 VALORES INICIALES:")
    print(f"  DEBE: ${total_debe:.2f}")
    print(f"  HABER: ${total_haber:.2f}")
    print(f"  SUBTOTAL input: ${subtotal_actual:.2f}")
    print(f"  IEPS input: ${ieps_actual:.2f}")
    
    # Calcular diferencia
    diferencia = total_debe - total_haber
    print(f"\n🔍 CÁLCULO:")
    print(f"  Diferencia = DEBE - HABER = ${total_debe:.2f} - ${total_haber:.2f} = ${diferencia:.2f}")
    
    # Verificar si cuadran
    if abs(diferencia) < 0.001:
        print(f"\n✅ RESULTADO: TOTALES CUADRAN PERFECTAMENTE")
        print(f"   → GUARDAR directamente (sin ajuste)")
        return True
    
    # Hay diferencia - Aplicar lógica de ajuste
    print(f"\n⚠️  HAY DIFERENCIA DE: ${abs(diferencia):.2f}")
    
    # INTENTO 1
    print(f"\n🔧 INTENTO 1 - Ajustando SUBTOTAL...")
    
    if diferencia > 0:
        # DEBE > HABER → HABER está corto → SUMAR al SUBTOTAL
        operacion = "SUMA"
        nuevo_valor = subtotal_actual + diferencia
        print(f"  DEBE > HABER → OPERACIÓN: SUMA")
        print(f"  Cálculo: ${subtotal_actual:.2f} + ${diferencia:.2f} = ${nuevo_valor:.2f}")
    else:
        # DEBE < HABER → HABER está alto → RESTAR del SUBTOTAL
        operacion = "RESTA"
        nuevo_valor = subtotal_actual + diferencia  # diferencia ya es negativa
        print(f"  DEBE < HABER → OPERACIÓN: RESTA")
        print(f"  Cálculo: ${subtotal_actual:.2f} - ${abs(diferencia):.2f} = ${nuevo_valor:.2f}")
    
    print(f"\n  ✏️  Nuevo SUBTOTAL: ${nuevo_valor:.2f}")
    print(f"  (Sistema hace click fuera para forzar recálculo)")
    
    # SIMULACIÓN: Re-leer después del ajuste
    # En la realidad el servidor recalculará, para la prueba asumimos que funciona
    nuevo_debe = total_debe  # El DEBE generalmente no cambia
    nuevo_haber = ieps_actual + nuevo_valor  # El HABER se recalcula
    diferencia_nueva = nuevo_debe - nuevo_haber
    
    print(f"\n  📊 Después del ajuste:")
    print(f"    DEBE: ${nuevo_debe:.2f}")
    print(f"    HABER (IEPS + SUBTOTAL): ${ieps_actual:.2f} + ${nuevo_valor:.2f} = ${nuevo_haber:.2f}")
    print(f"    Nueva diferencia: ${diferencia_nueva:.2f}")
    
    if abs(diferencia_nueva) < 0.001:
        print(f"\n  ✅ INTENTO 1: ÉXITO - Totales cuadran")
        print(f"     → GUARDAR folio")
        return True
    else:
        # INTENTO 2
        print(f"\n  ❌ INTENTO 1: Aún hay diferencia de ${abs(diferencia_nueva):.2f}")
        print(f"\n🔧 INTENTO 2 - Segundo ajuste...")
        
        # Leer el nuevo valor actual y ajustar de nuevo
        valor_actual = nuevo_valor
        
        if diferencia_nueva > 0:
            nuevo_valor_final = valor_actual + diferencia_nueva
            print(f"  SUMA: ${valor_actual:.2f} + ${diferencia_nueva:.2f} = ${nuevo_valor_final:.2f}")
        else:
            nuevo_valor_final = valor_actual + diferencia_nueva
            print(f"  RESTA: ${valor_actual:.2f} - ${abs(diferencia_nueva):.2f} = ${nuevo_valor_final:.2f}")
        
        # SIMULACIÓN: Re-leer después del segundo ajuste
        nuevo_debe_final = total_debe
        nuevo_haber_final = ieps_actual + nuevo_valor_final
        diferencia_final = nuevo_debe_final - nuevo_haber_final
        
        print(f"\n  📊 Después del 2do ajuste:")
        print(f"    DEBE: ${nuevo_debe_final:.2f}")
        print(f"    HABER (IEPS + SUBTOTAL): ${ieps_actual:.2f} + ${nuevo_valor_final:.2f} = ${nuevo_haber_final:.2f}")
        print(f"    Diferencia final: ${diferencia_final:.2f}")
        
        if abs(diferencia_final) < 0.001:
            print(f"\n  ✅ INTENTO 2: ÉXITO - Totales cuadran")
            print(f"     → GUARDAR folio")
            return True
        else:
            print(f"\n  ❌ INTENTO 2: Error persiste")
            print(f"     → ⛔ PAUSAR BOT")
            return False


# ============================================================================
# CASOS DE PRUEBA
# ============================================================================

print("\n" + "="*70)
print("PRUEBAS DE LÓGICA DE VERIFICACIÓN DEBE vs HABER")
print("="*70)

# Caso 1: Diferencia pequeña positiva (DEBE > HABER) - Necesita SUMA
test_caso(
    "CASO 1: Diferencia positiva (necesita SUMA)",
    total_debe=1000.00,
    total_haber=999.99,
    subtotal_actual=500.00,
    ieps_actual=499.99
)

# Caso 2: Diferencia pequeña negativa (DEBE < HABER) - Necesita RESTA
test_caso(
    "CASO 2: Diferencia negativa (necesita RESTA)",
    total_debe=1000.00,
    total_haber=1000.01,
    subtotal_actual=500.00,
    ieps_actual=500.01
)

# Caso 3: Totales cuadran perfecto
test_caso(
    "CASO 3: Totales cuadran perfectamente",
    total_debe=1500.00,
    total_haber=1500.00,
    subtotal_actual=750.00,
    ieps_actual=750.00
)

# Caso 4: Diferencia más grande (múltiples centavos) - SUMA
test_caso(
    "CASO 4: Diferencia mayor con SUMA",
    total_debe=5000.50,
    total_haber=4999.99,
    subtotal_actual=2500.25,
    ieps_actual=2499.74
)

# Caso 5: Números con formato de comas (como en el sistema real)
print(f"\n{'='*70}")
print("CASO 5: Test con números formateados (con comas)")
print(f"{'='*70}")

texto_debe = "$5,786.62"
texto_haber = "$5,786.61"

debe = extraer_numero(texto_debe)
haber = extraer_numero(texto_haber)
diferencia = debe - haber

print(f"\n📊 VALORES CON FORMATO:")
print(f"  DEBE (texto): {texto_debe}")
print(f"  HABER (texto): {texto_haber}")
print(f"\n✅ NÚMEROS EXTRAÍDOS:")
print(f"  DEBE (número): ${debe:.2f}")
print(f"  HABER (número): ${haber:.2f}")
print(f"  Diferencia: ${diferencia:.2f}")
print(f"\n🎯 RESULTADO: {'SUMA' if diferencia > 0 else 'RESTA' if diferencia < 0 else 'SIN AJUSTE'}")

# Caso 6: Simulación de caso real con números grandes
test_caso(
    "CASO 6: Caso real con números grandes",
    total_debe=123456.78,
    total_haber=123456.77,
    subtotal_actual=61728.39,
    ieps_actual=61728.38
)

print(f"\n{'='*70}")
print("✅ TODAS LAS PRUEBAS COMPLETADAS")
print(f"{'='*70}\n")
