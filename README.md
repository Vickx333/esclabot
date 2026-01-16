# 🤖 ESCLABOT - Bot de Cambio de IEPS

Bot automatizado para cambio de IEPS en sistema contable. Procesa folios mediante Selenium y valida diferencias DEBE vs HABER.

## 📋 Características

- **Automatización Web**: Selenium + ChromeDriver
- **Interfaz GUI**: PyQt5 con soporte multi-threading
- **Verificación Inteligente**: Detección y corrección automática de diferencias DEBE/HABER
- **2-Attempt Strategy**: Reintentos automáticos ante diferencias residuales
- **Procesamiento por Lotes**: Carga archivos Excel y procesa múltiples folios
- **Logs Detallados**: Rastreo completo de cada operación

## 🛠️ Requisitos

- **Python**: 3.10+
- **Sistema Operativo**: Windows 10+ (optimizado para Windows)
- **Navegador**: Google Chrome (se descarga automáticamente)
- **RAM**: Mínimo 4GB recomendado

## 📦 Instalación

### 1. Clonar el repositorio
```powershell
git clone https://github.com/Vickx333/esclabot.git
cd esclabot
```

### 2. Crear entorno virtual (recomendado)
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Instalar dependencias
```powershell
pip install -r requirements.txt
```

## 🚀 Uso

### Ejecutar la aplicación
```powershell
python esclavo333/main.py
```

### Estructura del proyecto
```
esclabot/
├── esclavo333/
│   ├── main.py                 # Punto de entrada (GUI)
│   ├── flujos/
│   │   └── cambio_ieps/
│   │       ├── controller.py   # Lógica principal de verificación
│   │       └── ...
│   └── ...
├── requirements.txt            # Dependencias Python
├── .gitignore                 # Archivos ignorados por git
└── README.md                  # Este archivo
```

## 💡 Lógica de Verificación DEBE vs HABER

El bot implementa una estrategia inteligente de verificación:

### Flujo Principal
1. **Lectura Inicial**: Extrae DEBE y HABER del formulario
2. **Comparación**: Calcula diferencia = DEBE - HABER
3. **Verificación Rápida**:
   - Si |diferencia| < 0.001 → **GUARDAR** ✅
   - Si no → Pasar a **AJUSTE**

### Estrategia de 2 Intentos
- **INTENTO 1**: 
  - Detecta si necesita SUMA (DEBE > HABER) o RESTA (DEBE < HABER)
  - Ajusta automáticamente el campo SUBTOTAL
  - Fuerza recálculo del servidor (click fuera)
  - Re-verifica diferencia
  
- **INTENTO 2** (si falla INTENTO 1):
  - Repite el proceso con la diferencia residual
  - Aplicación final de SUMA/RESTA
  
- **Si falla INTENTO 2**: Bot se PAUSA automáticamente

### Casos Cubiertos
| Caso | DEBE | HABER | Acción |
|------|------|-------|--------|
| Suma | $500.00 | $499.99 | +$0.01 al SUBTOTAL |
| Resta | $500.00 | $500.01 | -$0.01 al SUBTOTAL |
| Exacto | $500.00 | $500.00 | Guardar sin ajuste |
| Números grandes | $123,456.78 | ... | Manejo correcto |

## 🔧 Configuración

### Variables de entorno (opcional)
Crea un archivo `.env` en la raíz del proyecto:
```
CHROME_BINARY_PATH=/ruta/a/chrome
DEBUG_MODE=True
```

## 📊 Pruebas

Se incluyen scripts de prueba para validar la lógica:

```powershell
# Pruebas básicas de suma/resta
python test_verificacion.py

# Casos avanzados con 2 intentos
python test_2intentos.py

# Diagrama del flujo
python diagrama_flujo.py
```

## ⚠️ Notas Importantes

- **Chrome Driver**: Se descarga automáticamente en la primera ejecución
- **Permisos**: Asegúrate de tener permisos de escritura en la carpeta
- **Archivo Excel**: Debe tener columnas: FOLIO, SUBTOTAL, IEPS
- **Conexión**: Requiere acceso a la URL del sistema contable

## 🐛 Solución de Problemas

### ChromeDriver no se descarga
```powershell
pip install --upgrade webdriver-manager
```

### Error de PyQt5
```powershell
pip install --upgrade PyQt5
```

### Problema de permisos
Ejecuta PowerShell como administrador

## 📝 Changelog

### v1.0 (Actual)
- ✅ Verificación DEBE/HABER funcional
- ✅ 2-attempt strategy implementada
- ✅ Manejo de números con comas
- ✅ GUI completa con PyQt5
- ✅ Thread-safe operations

## 👤 Autor

Desenvolvimiento contable automatizado

## 📄 Licencia

Privado - Uso personal únicamente

## 🤝 Contribuir

Para cambios importantes, abre un issue primero.

---

**Última actualización**: 16 de Enero de 2026
