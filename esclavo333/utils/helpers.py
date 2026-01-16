import tkinter as tk
import time

def sleep_inteligente(segundos, pausado_ref):
    """Sleep que respeta la pausa - verifica estado cada 0.1 segundos"""
    tiempo_transcurrido = 0
    intervalo = 0.1
    
    while tiempo_transcurrido < segundos:
        # Verificar pausa
        while pausado_ref['valor']:
            time.sleep(0.2)
        
        time.sleep(intervalo)
        tiempo_transcurrido += intervalo


def mostrar_ventana_personalizada(root, titulo, mensaje, tipo="info", colores=None):
    """Mostrar ventana personalizada con tema esclavo333"""
    if colores is None:
        from config.colores import COLORES as colores
    
    ventana = tk.Toplevel(root)
    ventana.title(titulo)
    ventana.geometry("500x250")
    ventana.resizable(False, False)
    ventana.configure(bg=colores["bg"])
    
    # Determinar color según tipo
    if tipo == "success":
        color_header = colores["success"]
        icono = "✓"
    elif tipo == "error":
        color_header = colores["danger"]
        icono = "✗"
    else:
        color_header = colores["secondary"]
        icono = "ⓘ"
    
    # Header
    header = tk.Frame(ventana, bg=color_header, height=50)
    header.pack(fill=tk.X)
    
    header_label = tk.Label(
        header,
        text=f"{icono} {titulo}",
        font=("Courier New", 12, "bold"),
        bg=color_header,
        fg=colores["bg"],
        padx=20,
        pady=10
    )
    header_label.pack(fill=tk.X, padx=0, pady=0)
    
    # Body
    body = tk.Frame(ventana, bg=colores["card"])
    body.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
    
    msg_label = tk.Label(
        body,
        text=mensaje,
        font=("Courier New", 10),
        bg=colores["card"],
        fg=colores["text"],
        wraplength=450,
        justify=tk.LEFT,
        padx=20,
        pady=20
    )
    msg_label.pack(fill=tk.BOTH, expand=True)
    
    # Footer con botón
    footer = tk.Frame(ventana, bg=colores["bg"])
    footer.pack(fill=tk.X, padx=20, pady=15)
    
    btn_ok = tk.Button(
        footer,
        text="[OK]",
        font=("Courier New", 10, "bold"),
        bg=color_header,
        fg=colores["bg"],
        relief=tk.FLAT,
        padx=30,
        pady=8,
        command=ventana.destroy
    )
    btn_ok.pack(side=tk.RIGHT)
    
    ventana.transient(root)
    ventana.grab_set()
    root.wait_window(ventana)
