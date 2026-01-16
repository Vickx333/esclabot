# flujos/pago_clientes/controller.py

class PagoClientesController:
    def __init__(self, driver, df_datos, pausado_ref, callbacks):
        self.driver = driver
        self.df_datos = df_datos
        self.pausado_ref = pausado_ref
        self.callbacks = callbacks
        self.ventana_principal_id = None
    
    def establecer_ventana_principal(self, ventana_id):
        """Guardar ID de la ventana principal"""
        self.ventana_principal_id = ventana_id
    
    def ejecutar(self, pagina_inicial=1):
        """Ejecutar el flujo PAGO DE CLIENTES - POR IMPLEMENTAR"""
        print("[INFO] Workflow PAGO DE CLIENTES aún no implementado")
        return True
