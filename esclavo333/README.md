# ESCLAVO333 v3.0 - MVC Modular Architecture

## Estructura del Proyecto

```
esclavo333/
├── main.py                      # Punto de entrada principal (GUI + orquestación)
├── config/
│   ├── __init__.py
│   └── colores.py              # Configuración de colores compartidos
├── flujos/
│   ├── __init__.py
│   ├── cambio_ieps/            # Workflow: Cambio de IEPS
│   │   ├── __init__.py
│   │   └── controller.py       # Lógica de automatización CAMBIO DE IEPS
│   └── pago_clientes/          # Workflow: Pago de Clientes (stub)
│       ├── __init__.py
│       └── controller.py       # Lógica de automatización PAGO DE CLIENTES
└── utils/
    ├── __init__.py
    └── helpers.py              # Funciones compartidas (sleep_inteligente, UI personalizada)
```

## Cambios Principales

### ✅ Implementado
1. **Estructura MVC Modular** - Cada workflow en carpeta independiente
2. **Selector de Workflows** - Botones en header para cambiar entre CAMBIO DE IEPS y PAGO DE CLIENTES
3. **Configuración Centralizada** - Colores en `config/colores.py`
4. **Funciones Compartidas** - `sleep_inteligente()` y componentes UI en `utils/helpers.py`
5. **Controllers Independientes** - `CambioIepsController` y `PagoClientesController`
6. **Mantención de Funcionalidad Original** - CAMBIO DE IEPS funciona 100% igual

### 🎯 Características
- **CAMBIO DE IEPS**: Completamente funcional con toda la lógica original
- **PAGO DE CLIENTES**: Estructura lista para desarrollo (stub)
- **Interfaz Mejorada**: Selector de workflows en header
- **Pausable**: Ambos workflows respetan `pausado_ref['valor']`
- **Extensible**: Agregar nuevos workflows es trivial

## Cómo Ejecutar

```bash
cd C:\Users\enerf\Documents\bot01
python esclavo333/main.py
```

## Cómo Agregar un Nuevo Workflow

1. **Crear carpeta**: `esclavo333/flujos/nuevo_workflow/`
2. **Crear archivos**:
   - `__init__.py` (vacío)
   - `controller.py` (con clase `NuevoWorkflowController`)
3. **Importar en main.py**:
   ```python
   from flujos.nuevo_workflow.controller import NuevoWorkflowController
   ```
4. **Agregar botón en header** y método `ejecutar_nuevo_workflow()`
5. **Agregar case en ejecutar_bot_thread()**

## Notas de Diseño

- **Sin cambios en funciones**: Toda la lógica de CAMBIO DE IEPS se mantiene idéntica
- **pausado_ref**: Referencia a diccionario `{'valor': bool}` para control de pausa entre threads
- **Colores centralizados**: Un cambio de color afecta toda la UI
- **Controllers reutilizables**: Pueden ser llamados desde diferentes contextos

## Estado del Proyecto

- ✅ CAMBIO DE IEPS: Fully functional
- 🟡 PAGO DE CLIENTES: Ready for implementation
- 🟢 Arquitectura: Scalable y mantenible
