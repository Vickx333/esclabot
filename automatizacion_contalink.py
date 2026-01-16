# Script de Automatización RPA - Contalink
# Requiere: pandas, selenium, webdriver-manager

import pandas as pd
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

def automatizar_contalink():
    """
    Automatiza el proceso de búsqueda y selección de folios en Contalink
    """
    
    try:
        # ==================== FOLIO A BUSCAR ====================
        # Folio específico para la prueba
        primer_folio = "5400"
        cuenta_ieps = "209-02~IEPS trasladado no cobrado"
        print(f"✅ Folio a buscar: {primer_folio}")
        print(f"✅ Cuenta contable a verificar: {cuenta_ieps}")
        
        # ==================== CONFIGURACIÓN DEL NAVEGADOR ====================
        print("Configurando navegador Chrome...")
        
        # Configurar opciones de Chrome
        opciones = webdriver.ChromeOptions()
        opciones.add_argument('--disable-blink-features=AutomationControlled')
        
        # Crear servicio con webdriver-manager
        servicio = Service(ChromeDriverManager().install())
        
        # Inicializar el driver con la opción detach para mantener la ventana abierta
        driver = webdriver.Chrome(service=servicio, options=opciones)
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': 'Object.defineProperty(navigator, "webdriver", {get: () => false})'
        })
        
        # ==================== ABRIR PÁGINA DE LOGIN ====================
        print("Abriendo página de login...")
        driver.get('https://app.contalink.com/login')
        
        # Esperar a que el usuario inicie sesión manualmente
        print("\n⏳ Por favor, inicia sesión manualmente y navega hasta la lista de facturas.")
        print("   Una vez que estés en la página correcta, presiona Enter en esta terminal...")
        input()
        
        # ==================== BUSCAR Y SELECCIONAR FOLIO ====================
        print(f"\n🔍 Buscando el folio: {primer_folio}")
        
        elemento = None
        pagina = 1
        max_intentos = 15  # Máximo de páginas a revisar
        
        # Estrategia principal: buscar el link específico con clase "invoice-details"
        selector_principal = f"//a[@class='invoice-details'][contains(text(), '{primer_folio}')]"
        
        # Estrategias alternativas
        estrategias_alternativas = [
            (By.XPATH, f"//a[contains(@class, 'invoice-details')][contains(text(), '{primer_folio}')]"),
            (By.XPATH, f"//a[contains(text(), '{primer_folio}')]"),
            (By.XPATH, f"//tr[contains(., '{primer_folio}')]"),
        ]
        
        # Navegar por páginas hasta encontrar el folio
        while pagina <= max_intentos:
            print(f"📄 Revisando página {pagina}...")
            
            # Primero intentar con el selector principal
            try:
                elemento = WebDriverWait(driver, 3).until(
                    EC.presence_of_element_located((By.XPATH, selector_principal))
                )
                print(f"✅ Folio encontrado en página {pagina} (selector principal)")
                break
            except:
                pass
            
            # Intentar con estrategias alternativas
            if elemento is None:
                for estrategia, selector in estrategias_alternativas:
                    try:
                        elemento = WebDriverWait(driver, 2).until(
                            EC.presence_of_element_located((estrategia, selector))
                        )
                        print(f"✅ Folio encontrado en página {pagina}")
                        break
                    except:
                        continue
            
            # Si encontramos el elemento, salimos del bucle
            if elemento is not None:
                break
            
            # Si no encontramos el folio, intentamos ir a la siguiente página
            print(f"❌ Folio no encontrado en página {pagina}, navegando a la siguiente...")
            
            try:
                # Buscar el botón "Siguiente"
                boton_siguiente = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.ID, "invoices-grid-table_next"))
                )
                
                # Verificar que el botón no esté deshabilitado
                if "disabled" in boton_siguiente.get_attribute("class"):
                    print("❌ Botón 'Siguiente' está deshabilitado. No hay más páginas.")
                    break
                
                # Hacer scroll al botón si es necesario
                driver.execute_script("arguments[0].scrollIntoView(true);", boton_siguiente)
                time.sleep(0.5)
                
                # Hacer clic en el botón siguiente
                boton_siguiente.click()
                time.sleep(2)  # Esperar a que cargue la siguiente página
                pagina += 1
                
            except Exception as e:
                print(f"❌ Error al navegar a la siguiente página: {str(e)}")
                break
        
        # Verificar si se encontró el folio
        if elemento is None:
            print(f"❌ No se pudo encontrar el folio {primer_folio} en las páginas revisadas")
            input("Presiona Enter para cerrar...")
            driver.quit()
            return
        
        # ==================== DIBUJAR BORDE ROJO ALREDEDOR DEL ELEMENTO ====================
        print("Dibujando borde rojo alrededor del folio...")
        
        # Hacer scroll al elemento para asegurar que es visible
        driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", elemento)
        time.sleep(1)
        
        # Script JavaScript para dibujar un borde rojo
        script_borde = """
        arguments[0].style.border = '3px solid red';
        arguments[0].style.boxShadow = '0 0 10px rgba(255, 0, 0, 0.7)';
        """
        
        driver.execute_script(script_borde, elemento)
        print("✅ Borde rojo dibujado")
        
        # ==================== ESPERAR Y HACER CLIC ====================
        print("Esperando 2 segundos...")
        time.sleep(2)
        
        print("Haciendo clic en el folio...")
        
        try:
            # Hacer scroll al elemento para asegurar visibilidad
            driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", elemento)
            time.sleep(1)
            
            # Clic directo en el elemento <a>
            elemento.click()
            print("✅ Clic realizado exitosamente en el folio")
            
            # Esperar a que se abra la nueva pestaña
            time.sleep(3)
            
            # IMPORTANTE: Cambiar a la nueva pestaña que se abrió
            print("🔄 Cambiando a la nueva pestaña del folio...")
            ventanas = driver.window_handles
            if len(ventanas) > 1:
                driver.switch_to.window(ventanas[-1])  # Cambiar a la última pestaña (la más reciente)
                print("✅ Cambiado a la nueva pestaña")
                time.sleep(2)
            else:
                print("⚠️ Solo hay una pestaña abierta")
            
        except Exception as clic_error:
            print(f"❌ Error al hacer clic: {str(clic_error)}")
            raise
        
        # Esperar a que cargue la página del folio
        time.sleep(3)
        
        # Esperar a que el contenido de la póliza esté listo
        print("\n⏳ Esperando a que cargue el contenido de la póliza...")
        try:
            WebDriverWait(driver, 10).until(
                lambda d: len(d.find_elements(By.ID, "collapseOne")) > 0
            )
            time.sleep(2)
        except:
            print("⚠️ El contenedor collapseOne no se encontró inmediatamente")
        
        # ==================== INTERACTUAR CON BOTÓN TOGGLE ====================
        print("\n📋 Buscando botón toggle de tabla de pólizas...")
        
        try:
            # Buscar el botón toggle que colapsa/expande la tabla
            boton_toggle = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.ID, "poliza-provision-toggle"))
            )
            print("✅ Botón toggle encontrado")
            
            # Hacer scroll al botón si es necesario
            driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", boton_toggle)
            time.sleep(1)
            
            # Hacer clic en el botón 2 veces para asegurar que la tabla esté visible y cargada
            print("🔄 Interactuando con el botón toggle para cargar la tabla...")
            for i in range(2):
                print(f"  Clic {i+1}...")
                boton_toggle.click()
                time.sleep(2)
            
            print("✅ Tabla debería estar cargada después de los clics")
            time.sleep(2)
            
        except Exception as e:
            print(f"⚠️ Error con botón toggle: {str(e)}")
        
        # ==================== PINTAR CONTORNO EN LA TABLA ====================
        print("\n🎨 Buscando tabla para pintar contorno rojo...")
        
        tabla_polizas = None
        try:
            # Buscar la tabla dentro del accordion
            accordion = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, "accordion1"))
            )
            
            tabla_polizas = accordion.find_element(By.XPATH, ".//table[@class='table table-condensed table-striped']")
            
            # Hacer scroll a la tabla
            driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", tabla_polizas)
            time.sleep(1)
            
            # Dibujar un contorno rojo alrededor de la tabla
            print("Dibujando contorno rojo en la tabla...")
            driver.execute_script("""
                var tabla = arguments[0];
                tabla.style.border = '4px solid red !important';
                tabla.style.boxShadow = '0 0 20px rgba(255, 0, 0, 1) !important';
                tabla.style.outline = '4px solid red !important';
                console.log('Contorno dibujado en tabla');
            """, tabla_polizas)
            
            print("✅ Tabla de pólizas visible con contorno rojo")
            time.sleep(1)
            
        except Exception as e:
            print(f"⚠️ Error al pintar tabla: {str(e)}")
        
        # ==================== VERIFICAR CUENTA CONTABLE ====================
        print("\n📋 Verificando si existe la cuenta contable '{}'...".format(cuenta_ieps))
        
        try:
            # Buscar el div collapseOne que contiene las pólizas
            accordion_body = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, "collapseOne"))
            )
            
            # Obtener el contenido del div
            contenido_accordion = accordion_body.text
            
            # Verificar si la cuenta contable existe
            cuenta_existe = cuenta_ieps in contenido_accordion or "209-02" in contenido_accordion
            
            if cuenta_existe:
                print("✅ La cuenta contable {} ya existe en el folio".format(cuenta_ieps))
                print("🔙 Regresando a la paginación de facturas...")
                
                # Remover el contorno rojo de la tabla
                try:
                    driver.execute_script("arguments[0].style.border = ''; arguments[0].style.boxShadow = '';", accordion_body)
                except:
                    pass
                
                # Ir atrás en el navegador
                driver.back()
                time.sleep(3)
                print("✅ Regresado a la lista de facturas")
                
                input("Presiona Enter para cerrar el navegador...")
                driver.quit()
                return
            
            else:
                print("❌ La cuenta contable {} NO existe, procediendo a agregarla...".format(cuenta_ieps))
                
                # ==================== CLICK EN EDITAR PÓLIZAS ====================
                print("\n🔍 Buscando botón 'Editar pólizas' dentro del accordion...")
                
                boton_editar = None
                
                # Estrategia 1: Buscar dentro del accordion1 específicamente
                print("  Intentando encontrar botón dentro del accordion1...")
                try:
                    accordion = driver.find_element(By.ID, "accordion1")
                    boton_editar = accordion.find_element(By.XPATH, ".//a[contains(@href, 'edit=true')]")
                    print(f"✅ Botón encontrado dentro del accordion")
                except:
                    print("  ⚠️ No encontrado con búsqueda en accordion")
                
                # Estrategia 2: Búsqueda global por href
                if boton_editar is None:
                    print("  Intentando búsqueda global por href...")
                    try:
                        boton_editar = WebDriverWait(driver, 5).until(
                            EC.presence_of_element_located((By.XPATH, "//a[contains(@href, 'edit=true')]"))
                        )
                        print(f"✅ Botón encontrado con búsqueda global")
                    except:
                        print("  ⚠️ No encontrado")
                
                # Estrategia 3: JavaScript directo
                if boton_editar is None:
                    print("  Usando JavaScript...")
                    script_buscar = """
                    var accordion = document.getElementById('accordion1');
                    if (accordion) {
                        var links = accordion.querySelectorAll('a[href*="edit=true"]');
                        if (links.length > 0) return links[0];
                    }
                    
                    // Búsqueda global si no está en accordion
                    var links = document.querySelectorAll('a[href*="edit=true"]');
                    if (links.length > 0) return links[0];
                    
                    return null;
                    """
                    boton_editar = driver.execute_script(script_buscar)
                    if boton_editar:
                        print(f"✅ Botón encontrado por JavaScript")
                
                if boton_editar is None:
                    print("❌ No se encontró el botón 'Editar pólizas'")
                    raise Exception("Botón 'Editar pólizas' no encontrado")
                
                # Hacer scroll al botón
                print("⏳ Haciendo scroll al botón...")
                driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", boton_editar)
                time.sleep(2)
                
                # Hacer clic
                print("Haciendo clic en 'Editar pólizas'...")
                try:
                    boton_editar.click()
                    print("✅ Clic realizado en 'Editar pólizas'")
                except:
                    print("  Usando clic por JavaScript...")
                    driver.execute_script("arguments[0].click();", boton_editar)
                    print("✅ Clic realizado en 'Editar pólizas' (JavaScript)")
                
                # Esperar a que se habilite la edición
                time.sleep(3)
                
                # ==================== CLICK EN AGREGAR ASIENTO ====================
                print("\n🔍 Buscando botón 'Agregar asiento'...")
                
                boton_agregar = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//a[@class='btn btn-small btn-primary add-line']"))
                )
                
                driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", boton_agregar)
                time.sleep(1)
                
                boton_agregar.click()
                print("✅ Clic realizado en 'Agregar asiento'")
                
                # Esperar a que se genere el nuevo campo
                time.sleep(2)
                
                # ==================== LLENAR CUENTA CONTABLE ====================
                print("\n📝 Buscando campo de cuenta contable...")
                
                # Buscar el input más reciente generado
                campos_autocomplete = driver.find_elements(By.XPATH, "//input[@class='autocomplete cuenta_contables_id ui-autocomplete-input']")
                
                if campos_autocomplete:
                    # Usar el último campo agregado
                    campo_cuenta = campos_autocomplete[-1]
                    
                    driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", campo_cuenta)
                    time.sleep(1)
                    
                    # Hacer clic en el campo
                    campo_cuenta.click()
                    time.sleep(0.5)
                    
                    # Escribir la cuenta contable
                    campo_cuenta.send_keys(cuenta_ieps)
                    print("✅ Texto ingresado en el campo de cuenta contable")
                    
                    # Esperar a que aparezcan las sugerencias del autocomplete
                    time.sleep(2)
                    
                    # Buscar y hacer clic en la opción que coincida
                    try:
                        opcion_autocomplete = WebDriverWait(driver, 5).until(
                            EC.element_to_be_clickable((By.XPATH, "//li[contains(text(), '209-02')]"))
                        )
                        opcion_autocomplete.click()
                        print("✅ Opción de autocomplete seleccionada")
                        
                        time.sleep(1)
                        print("✅ Cuenta contable {} agregada exitosamente".format(cuenta_ieps))
                        
                    except:
                        print("⚠️ No se encontró opción de autocomplete, puede que haya sido seleccionada automáticamente")
                else:
                    print("❌ No se encontró el campo de cuenta contable")
        
        except Exception as e:
            print(f"❌ Error durante la verificación/edición: {str(e)}")
            import traceback
            traceback.print_exc()
        
        # Mantener el navegador abierto para revisar resultados
        print("\n✅ Proceso completado")
        input("Presiona Enter para cerrar el navegador...")
        driver.quit()
        
    except FileNotFoundError:
        print("❌ Error: No se encontró el archivo 'prueba.xlsx'")
        print("   Asegúrate de que el archivo existe en el directorio actual")
    except Exception as e:
        print(f"❌ Error inesperado: {str(e)}")
        print(f"   Tipo de error: {type(e).__name__}")

if __name__ == "__main__":
    automatizar_contalink()
