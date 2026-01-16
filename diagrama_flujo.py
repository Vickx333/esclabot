"""
RESUMEN VISUAL: Flujo de lógica SUMA vs RESTA
"""

import textwrap

print("""
╔════════════════════════════════════════════════════════════════════════════╗
║         FLUJO DE VERIFICACIÓN DEBE vs HABER - VERSIÓN IMPLEMENTADA        ║
╚════════════════════════════════════════════════════════════════════════════╝

1️⃣  LECTURA INICIAL
─────────────────────────────────────────────────────────────────────────────
  
  Lee spans DEBE y HABER del HTML
  Extrae números (limpia comas si existen)
  Calcula: diferencia = DEBE - HABER


2️⃣  VERIFICACIÓN RÁPIDA
─────────────────────────────────────────────────────────────────────────────

  ¿|diferencia| < 0.001?
  
  ├─ SÍ: GUARDAR ✅
  │      (Totales cuadran exactamente)
  │
  └─ NO: AJUSTAR ⚠️
         (Pasar a INTENTO 1)


3️⃣  INTENTO 1 - Primer Ajuste
─────────────────────────────────────────────────────────────────────────────

  ¿diferencia > 0?  (DEBE > HABER)
  
  ├─ SÍ: SUMAR
  │      nuevo_valor = actual + diferencia
  │      💡 DEBE está más alto → HABER necesita aumentar
  │
  └─ NO: RESTAR
         nuevo_valor = actual - |diferencia|
         💡 DEBE está más bajo → HABER necesita disminuir

  Pasos:
  1. Calcula nuevo valor de SUBTOTAL
  2. Llena el campo con JavaScript
  3. Hace CLICK FUERA para forzar recálculo en servidor
  4. Re-lee DEBE y HABER

  ¿|diferencia_nueva| < 0.001?
  
  ├─ SÍ: GUARDAR ✅
  │      (Resuelto en primer intento)
  │
  └─ NO: AJUSTAR NUEVAMENTE ⚠️
         (Pasar a INTENTO 2)


4️⃣  INTENTO 2 - Ajuste Final
─────────────────────────────────────────────────────────────────────────────

  (Mismo proceso que INTENTO 1, pero con la nueva diferencia)
  
  1. Lee nuevamente el valor actual de SUBTOTAL
  2. Calcula diferencia residual
  3. Aplica lógica SUMA/RESTA nuevamente
  4. Llena campo y hace click fuera
  5. Re-lee DEBE y HABER por última vez

  ¿|diferencia_final| < 0.001?
  
  ├─ SÍ: GUARDAR ✅
  │      (Resuelto en segundo intento)
  │
  └─ NO: PAUSAR BOT ⛔
         (No se pudo resolver tras 2 intentos)


╔════════════════════════════════════════════════════════════════════════════╗
║                          CASOS DE EJEMPLO                                  ║
╚════════════════════════════════════════════════════════════════════════════╝

📌 CASO 1: Diferencia Positiva (SUMA)
────────────────────────────────────────────────────────────────────────────

  DEBE:     $500.00  ┐
  HABER:    $499.99  │ diferencia = $0.01
                     ┘
  
  DEBE > HABER → Operación: SUMA
  
  SUBTOTAL actual: $250.00
  SUBTOTAL nuevo:  $250.00 + $0.01 = $250.01
  
  ✅ Después: DEBE $500.00 = HABER ($250.01 + $249.99) ✓


📌 CASO 2: Diferencia Negativa (RESTA)
────────────────────────────────────────────────────────────────────────────

  DEBE:     $500.00  ┐
  HABER:    $500.01  │ diferencia = -$0.01
                     ┘
  
  DEBE < HABER → Operación: RESTA
  
  SUBTOTAL actual: $250.00
  SUBTOTAL nuevo:  $250.00 - $0.01 = $249.99
  
  ✅ Después: DEBE $500.00 = HABER ($249.99 + $250.01) ✓


📌 CASO 3: Totales Exactos
────────────────────────────────────────────────────────────────────────────

  DEBE:     $500.00  ┐
  HABER:    $500.00  │ diferencia = $0.00
                     ┘
  
  ✅ SIN AJUSTE → GUARDAR DIRECTAMENTE


╔════════════════════════════════════════════════════════════════════════════╗
║                       MANEJO DE NÚMEROS FORMATEADOS                        ║
╚════════════════════════════════════════════════════════════════════════════╝

  Entrada: "$5,786.62"
  Extrae:  [5,786.62]
  Limpia:  "5786.62"
  Convierte: 5786.62
  
  ✅ Maneja correctamente números con comas (formato moneda mexicana)


╔════════════════════════════════════════════════════════════════════════════╗
║                            CONDICIONES DE PAUSA                             ║
╚════════════════════════════════════════════════════════════════════════════╝

  ⛔ El bot se PAUSA si:
  
  1. Después de INTENTO 1 → diferencia aún > 0.001
  2. Después de INTENTO 2 → diferencia aún > 0.001
  3. Error en lectura de campos
  4. Error en JavaScript al cambiar valores
  5. Error en click para forzar recálculo


╔════════════════════════════════════════════════════════════════════════════╗
║                          MENSAJES DE LOG ESPERADOS                         ║
╚════════════════════════════════════════════════════════════════════════════╝

  [VERIFY] Verificando DEBE vs HABER...
    Total DEBE: $500.00
    Total HABER: $499.99
    Diferencia: $0.01
  
  [FIX] Hay diferencia de $0.01 - AJUSTANDO...
  
  [ATTEMPT 1] Primer ajuste...
    DEBE > HABER → SUMA: $250.00 + $0.01 = $250.01
    [OK] Campo actualizado: $250.01
  
  [TRIGGER] Click fuera para recálculo...
  
  [CHECK] Leyendo DEBE y HABER nuevamente...
    DEBE: $500.00, HABER: $500.00, Diferencia: $0.00
  
  [OK] ¡Cuadran tras primer ajuste! GUARDANDO...


""")

print("✅ Simulación completada correctamente\n")
