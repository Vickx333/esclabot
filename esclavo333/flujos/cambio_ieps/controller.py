"""Controlador de cambio de IEPS en Contalink."""

import time
import re
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys


class CambioIepsController:
    def __init__(self, driver, df_datos, pausado_ref, callbacks):
        self.driver = driver
        self.df_datos = df_datos
        self.pausado_ref = pausado_ref  # {'valor': bool}
        self.callbacks = callbacks  # {imprimir, actualizar_progreso, actualizar_folio, sleep_inteligente}
        self.ventana_principal_id = None
        self.cuenta_ieps = "209-02~IEPS trasladado no cobrado"

    def establecer_ventana_principal(self, ventana_id):
        """Guardar ID de la ventana principal."""
        self.ventana_principal_id = ventana_id
        print(f"[INFO] Ventana principal guardada con ID: {self.ventana_principal_id}")

    def sleep_inteligente(self, segundos):
        """Sleep que respeta la pausa."""
        tiempo_transcurrido = 0
        intervalo = 0.1

        while tiempo_transcurrido < segundos:
            while self.pausado_ref['valor']:
                time.sleep(0.2)

            time.sleep(intervalo)
            tiempo_transcurrido += intervalo

    def extraer_folios_pagina_actual(self):
        """Extrae folios visibles en la tabla de Contalink."""
        try:
            folios = []
            estrategias_xpath = [
                ("//table[@id='invoices-grid-table']//tbody//tr//td[1]//a", "XPath original"),
                ("//table[@id='invoices-grid-table']//tr//td[1]//a", "Sin tbody"),
                ("//a[@class='invoice-details']", "Links con clase invoice-details"),
                ("//table[@id='invoices-grid-table']//a", "Todos los links en tabla"),
                ("//a[contains(@href, 'invoices')]", "Links con href de invoices"),
                ("//tr//td//a[not(contains(@class, 'btn'))]", "Links en td sin clase btn"),
            ]

            elementos_folio = []
            estrategia_usada = None

            for xpath, descripcion in estrategias_xpath:
                try:
                    print(f"[DEBUG] Intentando: {descripcion}")
                    elementos_folio = self.driver.find_elements(By.XPATH, xpath)
                    if elementos_folio and len(elementos_folio) > 0:
                        print(f"[DEBUG] ✓ Encontrado con: {descripcion} ({len(elementos_folio)} elementos)")
                        estrategia_usada = descripcion
                        break
                except Exception as e:
                    print(f"[DEBUG] ✗ Error con {descripcion}: {str(e)[:30]}")

            if estrategia_usada:
                print(f"[DEBUG] Usando estrategia: {estrategia_usada}")
            else:
                print(f"[WARN] No se pudo encontrar folios con ninguna estrategia")
                return []

            for elemento in elementos_folio:
                try:
                    folio_texto = elemento.text.strip()
                    if folio_texto and folio_texto.isdigit():
                        folios.append(folio_texto)
                except Exception as e:
                    print(f"[DEBUG] Error extrayendo texto: {str(e)[:30]}")

            print(f"[SCAN] Folios encontrados: {folios} (Total: {len(folios)})")
            return folios
        except Exception as e:
            print(f"[WARN] Error extrayendo folios: {str(e)[:80]}")
            return []

    def buscar_folio_en_excel(self, folio_buscado):
        """Busca un folio en el DataFrame del Excel."""
        try:
            for idx, row in self.df_datos.iterrows():
                folio_excel = str(int(float(row['FOLIO'])))
                if folio_excel == str(folio_buscado):
                    return idx, row
            return None, None
        except Exception as e:
            print(f"[WARN] Error buscando folio en Excel: {str(e)[:50]}")
            return None, None

    def procesar_folio(self, folio, subtotal, ieps):
        """Procesa un folio individual con toda la lógica original."""
        try:
            cuenta_ieps = self.cuenta_ieps

            # ==================== HACER CLIC EN FOLIO ====================
            print(f"🔗 Abriendo folio {folio}...")

            try:
                elemento = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, f"//table[@id='invoices-grid-table']//a[text()='{folio}']"))
                )
            except:
                print(f"  [WARN] No se encontró el folio en la tabla")
                return False

            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", elemento)
            self.sleep_inteligente(1)
            elemento.click()
            print(f"  [OK] Folio abierto")

            # Cambiar a nueva pestaña
            self.sleep_inteligente(3)
            ventanas = self.driver.window_handles
            if len(ventanas) > 1:
                self.driver.switch_to.window(ventanas[-1])
                self.sleep_inteligente(2)
                print(f"  [OK] Cambio a nueva pestaña")

            # ==================== INTERACTUAR CON BOTÓN TOGGLE ====================
            print(f"[LOAD] Cargando tabla de pólizas...")
            try:
                boton_toggle = WebDriverWait(self.driver, 10).until(
                    EC.element_to_be_clickable((By.ID, "poliza-provision-toggle"))
                )
                self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", boton_toggle)
                self.sleep_inteligente(1)

                for _ in range(2):
                    boton_toggle.click()
                    self.sleep_inteligente(2)

                print(f"  [OK] Tabla cargada")
            except Exception as e:
                print(f"  [WARN] Error con toggle: {str(e)[:40]}")

            # ==================== PINTAR TABLA ====================
            print(f"[MARK] Marcando tabla...")
            try:
                accordion = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.ID, "accordion1"))
                )
                tabla_polizas = accordion.find_element(By.XPATH, ".//table[@class='table table-condensed table-striped']")
                self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", tabla_polizas)
                time.sleep(1)
                self.driver.execute_script(
                    """
                    arguments[0].style.border = '4px solid red !important';
                    arguments[0].style.boxShadow = '0 0 20px rgba(255, 0, 0, 1) !important';
                    """,
                    tabla_polizas,
                )
                print(f"  [OK] Tabla marcada")
            except Exception as e:
                print(f"  [WARN] Error pintando tabla: {str(e)[:40]}")

            # ==================== VERIFICAR CUENTA IEPS ====================
            print(f"[CHECK] Verificando cuenta IEPS...")
            try:
                accordion_body = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.ID, "collapseOne"))
                )
                contenido = accordion_body.text
                cuenta_existe = cuenta_ieps in contenido or "209-02" in contenido

                if cuenta_existe:
                    print(f"  [OK] Cuenta IEPS ya existe - Volviendo a lista")
                    try:
                        print(f"  [INFO] Cerrando pestaña del folio...")
                        self.driver.close()
                        print(f"  [OK] Pestaña cerrada")
                    except Exception as e:
                        print(f"  [WARN] Error cerrando pestaña: {str(e)[:40]}")

                    self.driver.switch_to.window(self.ventana_principal_id)
                    time.sleep(2)
                    print(f"  [OK] Folio {folio} ya estaba procesado - Saltado")
                    return True

                # Cuenta IEPS no existe - Agregar
                print(f"  [ERROR] Cuenta IEPS no existe - Agregando...")

                try:
                    boton_editar = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located(
                            (By.XPATH, "//a[contains(@href, 'edit=true')]")
                        )
                    )
                    self.driver.execute_script(
                        "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                        boton_editar,
                    )
                    time.sleep(2)
                    boton_editar.click()
                    print(f"    [OK] Modo edición activado")
                    time.sleep(3)

                    # Buscar botón Agregar asiento
                    boton_agregar = WebDriverWait(self.driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, "//a[@class='btn btn-small btn-primary add-line']"))
                    )
                    self.driver.execute_script(
                        "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                        boton_agregar,
                    )
                    time.sleep(1)
                    boton_agregar.click()
                    print(f"    [OK] Nuevo asiento agregado")
                    time.sleep(2)

                    # Llenar cuenta
                    campos = self.driver.find_elements(
                        By.XPATH,
                        "//input[@class='autocomplete cuenta_contables_id ui-autocomplete-input']",
                    )
                    if campos:
                        campo_cuenta = campos[-1]
                        self.driver.execute_script(
                            "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                            campo_cuenta,
                        )
                        time.sleep(1)
                        campo_cuenta.click()
                        time.sleep(0.5)

                        # Escribir código de cuenta
                        codigo_cuenta = "209-02"
                        print(f"    [INFO] Escribiendo código de cuenta {codigo_cuenta}...")
                        for caracter in codigo_cuenta:
                            campo_cuenta.send_keys(caracter)
                            self.sleep_inteligente(0.1)

                        print(f"    [OK] Código de cuenta ingresado")
                        self.sleep_inteligente(1.5)

                        # Seleccionar opción
                        print(f"    [INFO] Seleccionando opción...")
                        campo_cuenta.send_keys(Keys.DOWN)
                        self.sleep_inteligente(0.5)
                        campo_cuenta.send_keys(Keys.RETURN)
                        print(f"    [OK] Opción seleccionada")
                        self.sleep_inteligente(2)

                        # LLENAR MONTOS
                        print(f"[AMOUNT] Llenando montos...")

                        campo_haber_401 = None

                        # MONTO SUBTOTAL
                        try:
                            print(f"  [SEARCH] Buscando input 401-01...")
                            campo_401 = WebDriverWait(self.driver, 5).until(
                                EC.presence_of_element_located(
                                    (By.ID, "factura_polizas_attributes_2_haber")
                                )
                            )
                            campo_haber_401 = campo_401

                            self.driver.execute_script(
                                "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                                campo_401,
                            )
                            self.sleep_inteligente(1)

                            campo_401.clear()
                            self.sleep_inteligente(0.5)
                            campo_401.send_keys(f"{subtotal:.2f}")
                            self.sleep_inteligente(0.5)
                            campo_401.send_keys("\t")
                            print(f"    [OK] Monto Subtotal ${subtotal:.2f}")
                            self.sleep_inteligente(1)
                        except Exception as e:
                            print(f"    [ERROR] No se encontró input 401-01: {str(e)[:50]}")

                        # MONTO IEPS
                        try:
                            print(f"  [SEARCH] Buscando input IEPS...")
                            todos_inputs_haber = self.driver.find_elements(
                                By.XPATH, "//input[@class='haber poliza_manual_input_number']"
                            )
                            print(f"    Total inputs HABER: {len(todos_inputs_haber)}")

                            if todos_inputs_haber:
                                campo_ieps = todos_inputs_haber[-1]
                                campo_id = campo_ieps.get_attribute('id')
                                print(f"    [OK] Input IEPS con ID: {campo_id}")

                                self.driver.execute_script(
                                    "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                                    campo_ieps,
                                )
                                self.sleep_inteligente(1)

                                campo_ieps.clear()
                                self.sleep_inteligente(0.5)
                                campo_ieps.send_keys(f"{ieps:.2f}")
                                self.sleep_inteligente(0.5)
                                campo_ieps.send_keys("\t")
                                print(f"    [OK] Monto IEPS ${ieps:.2f}")
                                self.sleep_inteligente(1)
                            else:
                                print(f"    [ERROR] No se encontraron inputs HABER")
                        except Exception as e:
                            print(f"    [ERROR] Error llenando IEPS: {str(e)[:50]}")

                        # VERIFICAR Y GUARDAR - MÉTODO DIRECTO
                        print(f"[VERIFY] Verificando DEBE vs HABER...")
                        try:
                            def extraer_numero(texto):
                                numeros = re.findall(r"[\d,.]+", texto)
                                if numeros:
                                    return float(numeros[0].replace(",", ""))
                                return 0.0

                            total_debe_elem = self.driver.find_element(By.ID, "total_debe")
                            total_haber_elem = self.driver.find_element(By.ID, "total_haber")

                            total_debe_texto = total_debe_elem.text.strip()
                            total_haber_texto = total_haber_elem.text.strip()

                            total_debe = extraer_numero(total_debe_texto)
                            total_haber = extraer_numero(total_haber_texto)

                            print(f"  Total DEBE: ${total_debe:.2f}")
                            print(f"  Total HABER: ${total_haber:.2f}")

                            diferencia = total_debe - total_haber
                            print(f"  Diferencia: ${diferencia:.2f}")

                            if abs(diferencia) < 0.001:
                                print(f"  [OK] Totales cuadran perfectamente - GUARDANDO...")

                                boton_guardar = WebDriverWait(self.driver, 10).until(
                                    EC.element_to_be_clickable((By.ID, "submit"))
                                )
                                self.driver.execute_script(
                                    "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                                    boton_guardar,
                                )
                                self.sleep_inteligente(1)
                                boton_guardar.click()
                                print(f"  [OK] Folio guardado")
                                self.sleep_inteligente(3)

                                try:
                                    WebDriverWait(self.driver, 10).until(
                                        EC.presence_of_element_located((By.ID, "alert"))
                                    )
                                    self.sleep_inteligente(1)
                                    self.driver.close()
                                except:
                                    pass

                                try:
                                    self.driver.switch_to.window(self.ventana_principal_id)
                                    self.sleep_inteligente(2)
                                except:
                                    pass

                                return True

                            # Hay diferencia - AJUSTAR
                            print(f"  [FIX] Hay diferencia de ${abs(diferencia):.2f} - AJUSTANDO...")

                            if campo_haber_401:
                                # INTENTO 1
                                print(f"  [ATTEMPT 1] Primer ajuste...")

                                valor_actual_texto = campo_haber_401.get_attribute("value")
                                valor_actual_texto = (
                                    valor_actual_texto.replace(",", "") if valor_actual_texto else f"{subtotal:.2f}"
                                )
                                valor_actual = float(valor_actual_texto) if valor_actual_texto else subtotal

                                if diferencia > 0:
                                    nuevo_valor = valor_actual + diferencia
                                    print(
                                        f"    DEBE > HABER → SUMA: ${valor_actual:.2f} + ${diferencia:.2f} = ${nuevo_valor:.2f}"
                                    )
                                else:
                                    nuevo_valor = valor_actual + diferencia
                                    print(
                                        f"    DEBE < HABER → RESTA: ${valor_actual:.2f} - ${abs(diferencia):.2f} = ${nuevo_valor:.2f}"
                                    )

                                self.driver.execute_script(
                                    f"""
                                        var campo = arguments[0];
                                        campo.value = '{nuevo_valor:.2f}';
                                        var event = new Event('change', {{ bubbles: true }});
                                        campo.dispatchEvent(event);
                                    """,
                                    campo_haber_401,
                                )
                                print(f"    [OK] Campo actualizado: ${nuevo_valor:.2f}")
                                self.sleep_inteligente(0.5)

                                print(f"  [TRIGGER] Click fuera para recálculo...")
                                try:
                                    notas_elem = self.driver.find_element(By.XPATH, "//textarea[@id='factura_notas']")
                                    self.driver.execute_script("arguments[0].click();", notas_elem)
                                except:
                                    self.driver.execute_script("document.body.click();")
                                self.sleep_inteligente(0.5)

                                print(f"  [CHECK] Leyendo DEBE y HABER nuevamente...")
                                total_debe_elem = self.driver.find_element(By.ID, "total_debe")
                                total_haber_elem = self.driver.find_element(By.ID, "total_haber")

                                total_debe_nuevo = extraer_numero(total_debe_elem.text.strip())
                                total_haber_nuevo = extraer_numero(total_haber_elem.text.strip())
                                diferencia_nueva = total_debe_nuevo - total_haber_nuevo

                                print(
                                    f"    DEBE: ${total_debe_nuevo:.2f}, HABER: ${total_haber_nuevo:.2f}, Diferencia: ${diferencia_nueva:.2f}"
                                )

                                if abs(diferencia_nueva) < 0.001:
                                    print(f"  [OK] ¡Cuadran tras primer ajuste! GUARDANDO...")

                                    boton_guardar = WebDriverWait(self.driver, 10).until(
                                        EC.element_to_be_clickable((By.ID, "submit"))
                                    )
                                    self.driver.execute_script(
                                        "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                                        boton_guardar,
                                    )
                                    self.sleep_inteligente(1)
                                    boton_guardar.click()
                                    print(f"  [OK] Folio guardado")
                                    self.sleep_inteligente(3)

                                    try:
                                        WebDriverWait(self.driver, 10).until(
                                            EC.presence_of_element_located((By.ID, "alert"))
                                        )
                                        self.sleep_inteligente(1)
                                        self.driver.close()
                                    except:
                                        pass

                                    try:
                                        self.driver.switch_to.window(self.ventana_principal_id)
                                        self.sleep_inteligente(2)
                                    except:
                                        pass

                                    return True

                                # INTENTO 2
                                print(f"  [ATTEMPT 2] Segundo ajuste...")
                                print(f"    Aún hay diferencia de ${abs(diferencia_nueva):.2f}")

                                valor_actual_texto = campo_haber_401.get_attribute("value")
                                valor_actual_texto = (
                                    valor_actual_texto.replace(",", "") if valor_actual_texto else f"{nuevo_valor:.2f}"
                                )
                                valor_actual = float(valor_actual_texto) if valor_actual_texto else nuevo_valor

                                if diferencia_nueva > 0:
                                    nuevo_valor_final = valor_actual + diferencia_nueva
                                    print(
                                        f"    SUMA: ${valor_actual:.2f} + ${diferencia_nueva:.2f} = ${nuevo_valor_final:.2f}"
                                    )
                                else:
                                    nuevo_valor_final = valor_actual + diferencia_nueva
                                    print(
                                        f"    RESTA: ${valor_actual:.2f} - ${abs(diferencia_nueva):.2f} = ${nuevo_valor_final:.2f}"
                                    )

                                self.driver.execute_script(
                                    f"""
                                        var campo = arguments[0];
                                        campo.value = '{nuevo_valor_final:.2f}';
                                        var event = new Event('change', {{ bubbles: true }});
                                        campo.dispatchEvent(event);
                                    """,
                                    campo_haber_401,
                                )
                                print(f"    [OK] Campo re-ajustado: ${nuevo_valor_final:.2f}")
                                self.sleep_inteligente(0.5)

                                try:
                                    notas_elem = self.driver.find_element(By.XPATH, "//textarea[@id='factura_notas']")
                                    self.driver.execute_script("arguments[0].click();", notas_elem)
                                except:
                                    self.driver.execute_script("document.body.click();")
                                self.sleep_inteligente(0.5)

                                print(f"  [FINAL] Lectura final...")
                                total_debe_elem = self.driver.find_element(By.ID, "total_debe")
                                total_haber_elem = self.driver.find_element(By.ID, "total_haber")

                                total_debe_final = extraer_numero(total_debe_elem.text.strip())
                                total_haber_final = extraer_numero(total_haber_elem.text.strip())
                                diferencia_final = total_debe_final - total_haber_final

                                print(
                                    f"    DEBE: ${total_debe_final:.2f}, HABER: ${total_haber_final:.2f}, Diferencia: ${diferencia_final:.2f}"
                                )

                                if abs(diferencia_final) < 0.001:
                                    print(f"  [OK] ¡Cuadran tras segundo ajuste! GUARDANDO...")

                                    boton_guardar = WebDriverWait(self.driver, 10).until(
                                        EC.element_to_be_clickable((By.ID, "submit"))
                                    )
                                    self.driver.execute_script(
                                        "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                                        boton_guardar,
                                    )
                                    self.sleep_inteligente(1)
                                    boton_guardar.click()
                                    print(f"  [OK] Folio guardado")
                                    self.sleep_inteligente(3)

                                    try:
                                        WebDriverWait(self.driver, 10).until(
                                            EC.presence_of_element_located((By.ID, "alert"))
                                        )
                                        self.sleep_inteligente(1)
                                        self.driver.close()
                                    except:
                                        pass

                                    try:
                                        self.driver.switch_to.window(self.ventana_principal_id)
                                        self.sleep_inteligente(2)
                                    except:
                                        pass

                                    return True

                                print(f"  [ERROR] No se pudo resolver tras 2 intentos")
                                print(f"  [PAUSE] PAUSANDO BOT")

                                self.pausado_ref['valor'] = True
                                self.callbacks['imprimir'](
                                    f"⚠️  FOLIO {folio}: No se pudo resolver diferencia - Bot PAUSADO",
                                    error=True,
                                )

                                try:
                                    self.driver.close()
                                    self.driver.switch_to.window(self.ventana_principal_id)
                                    self.sleep_inteligente(1)
                                except:
                                    pass

                                return False

                            print(f"  [ERROR] Campo SUBTOTAL no encontrado")
                            return False
                        except Exception as e:
                            print(f"  [ERROR] Error en verificación: {str(e)[:60]}")
                            import traceback
                            traceback.print_exc()
                            return False
                except Exception as e:
                    print(f"    [ERROR] Error agregando/llenando folio: {str(e)[:50]}")
                    return False
            except Exception as e:
                print(f"  [WARN] Error verificando cuenta IEPS/agregando: {str(e)[:50]}")
                return False
        except Exception as e:
            print(f"[ERROR] Error procesando folio: {str(e)}")
            return False

    def ejecutar(self):
        """Ejecutar el procesamiento de CAMBIO DE IEPS."""
        try:
            total_folios_excel = len(self.df_datos)

            self.callbacks['imprimir'](f"TOTAL FOLIOS EN EXCEL: {total_folios_excel}", warning=True)
            self.callbacks['imprimir']("PROCESANDO: Cambio de IEPS por folio", warning=True)

            folios_totales_procesados = 0
            folios_saltados = 0
            pagina = 1

            while True:
                if self.pausado_ref.get('detener', False):
                    print(f"\n[STOP] Cerrando bot detectado. Finalizando...")
                    break

                print(f"\n{'='*60}")
                print(f"[PAGE] Extrayendo folios de página {pagina}...")
                print(f"{'='*60}\n")

                self.callbacks['imprimir'](f"[PAGE] Procesando página {pagina}", warning=True)

                folios_en_pagina = self.extraer_folios_pagina_actual()

                if not folios_en_pagina:
                    print(f"[DONE] No hay más folios. Finalizando...")
                    break

                for folio_str in folios_en_pagina:
                    try:
                        if self.pausado_ref.get('detener', False):
                            print(f"[STOP] Cierre detectado, deteniendo...")
                            break

                        while self.pausado_ref.get('valor', False):
                            self.sleep_inteligente(0.5)
                            if self.pausado_ref.get('detener', False):
                                break

                        if self.pausado_ref.get('detener', False):
                            break

                        idx, fila = self.buscar_folio_en_excel(folio_str)

                        if idx is None:
                            print(f"[SKIP] Folio {folio_str} no encontrado en Excel")
                            folios_saltados += 1
                            continue

                        subtotal = float(fila['SUBTOTAL'])
                        ieps = float(fila['IEPS'])

                        print(f"\n[PROC] Procesando folio {folio_str} (${subtotal:.2f} + ${ieps:.2f} IEPS)")
                        self.callbacks['imprimir'](
                            f"[PROC] Folio {folio_str} (${subtotal:.2f} + ${ieps:.2f})",
                            warning=False,
                        )
                        self.callbacks['actualizar_folio'](int(folio_str), 'en_progreso')

                        resultado = self.procesar_folio(folio_str, subtotal, ieps)

                        if resultado:
                            folios_totales_procesados += 1
                            self.callbacks['actualizar_folio'](int(folio_str), 'procesado')
                            self.callbacks['imprimir'](f"[OK] Folio {folio_str} completado", success=True)
                        else:
                            self.callbacks['actualizar_folio'](int(folio_str), 'procesado', error=True)
                            self.callbacks['imprimir'](f"[ERROR] Folio {folio_str} - Error", error=True)

                            if self.pausado_ref.get('valor', False):
                                print(f"[PAUSE] Bot pausado tras error en folio {folio_str}")
                                break

                        porcentaje = int((folios_totales_procesados / total_folios_excel) * 100)
                        self.callbacks['actualizar_progreso'](
                            porcentaje, folios_totales_procesados, total_folios_excel
                        )
                        self.sleep_inteligente(1)

                    except Exception as e_folio:
                        print(f"[ERROR] Excepción procesando folio {folio_str}: {str(e_folio)[:60]}")
                        self.callbacks['actualizar_folio'](int(folio_str), 'procesado', error=True)
                        self.callbacks['imprimir'](f"[ERROR] Folio {folio_str}: {str(e_folio)[:40]}", error=True)

                        try:
                            self.driver.switch_to.window(self.ventana_principal_id)
                            print(f"[RECOVER] Volviendo a ventana principal...")
                        except:
                            print(f"[RECOVER] No se pudo recuperar")

                        porcentaje = int((folios_totales_procesados / total_folios_excel) * 100)
                        self.callbacks['actualizar_progreso'](
                            porcentaje, folios_totales_procesados, total_folios_excel
                        )

                if self.pausado_ref.get('valor', False):
                    print(f"[PAUSE] Bot pausado. Saliendo del loop de páginas...")
                    break

                if self.pausado_ref.get('detener', False):
                    print(f"[STOP] Cierre detectado. Finalizando...")
                    break

                try:
                    print(f"\n[NEXT] Navegando a página siguiente...")
                    boton_siguiente = None
                    selectores = [
                        (By.ID, "invoices-grid-table_next"),
                        (By.XPATH, "//a[@class='paginate_button next']"),
                        (By.XPATH, "//a[@id='invoices-grid-table_next']"),
                        (By.XPATH, "//a[@rel='next']"),
                    ]

                    for selector_type, selector_value in selectores:
                        try:
                            elementos = self.driver.find_elements(selector_type, selector_value)
                            if elementos:
                                boton = elementos[0]
                                clase = boton.get_attribute('class') or ''
                                if 'disabled' not in clase:
                                    boton_siguiente = boton
                                    print(f"  [OK] Botón encontrado con selector: {selector_value[:40]}")
                                    break
                        except:
                            continue

                    if boton_siguiente:
                        self.driver.execute_script(
                            "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                            boton_siguiente,
                        )
                        self.sleep_inteligente(1)
                        boton_siguiente.click()
                        pagina += 1
                        self.sleep_inteligente(3)
                    else:
                        print(f"[DONE] No hay más páginas (botón siguiente no encontrado o deshabilitado)")
                        break
                except Exception as e:
                    print(f"[DONE] No hay más páginas: {str(e)[:50]}")
                    break

            print(f"\n{'='*60}")
            print(f"[RESUMEN] CAMBIO DE IEPS FINALIZADO")
            print(f"  Folios procesados: {folios_totales_procesados}/{total_folios_excel}")
            print(f"  Folios saltados: {folios_saltados}")
            print(f"  Porcentaje: {int((folios_totales_procesados/total_folios_excel)*100)}%")
            print(f"{'='*60}\n")

            self.callbacks['imprimir'](
                f"[FINALIZADO] Procesados {folios_totales_procesados}/{total_folios_excel} folios",
                success=True,
            )

        except Exception as e:
            print(f"[FATAL] Error en ejecutar: {str(e)}")
            self.callbacks['imprimir'](f"[ERROR FATAL] {str(e)}", error=True)
            import traceback
            traceback.print_exc()
    
    def ejecutar(self):
        """Ejecutar el procesamiento de CAMBIO DE IEPS"""
        try:
            cuenta_ieps = self.cuenta_ieps
            total_folios_excel = len(self.df_datos)
            
            self.callbacks['imprimir'](f"TOTAL FOLIOS EN EXCEL: {total_folios_excel}", warning=True)
            self.callbacks['imprimir']("PROCESANDO: Cambio de IEPS por folio", warning=True)
            
            folios_totales_procesados = 0
            folios_saltados = 0
            pagina = 1
            
            # ==================== PROCESAR PÁGINA POR PÁGINA ====================
            while True:
                # Verificar si se debe detener
                if self.pausado_ref.get('detener', False):
                    print(f"\n[STOP] Cerrando bot detectado. Finalizando...")
                    break
                
                print(f"\n{'='*60}")
                print(f"[PAGE] Extrayendo folios de página {pagina}...")
                print(f"{'='*60}\n")
                
                self.callbacks['imprimir'](f"[PAGE] Procesando página {pagina}", warning=True)
                
                # Extraer folios de la página actual
                folios_en_pagina = self.extraer_folios_pagina_actual()
                
                if not folios_en_pagina:
                    print(f"[DONE] No hay más folios. Finalizando...")
                    break
                
                # Procesar cada folio de la página
                for folio_str in folios_en_pagina:
                    try:
                        # Verificar si se debe detener
                        if self.pausado_ref.get('detener', False):
                            print(f"[STOP] Cierre detectado, deteniendo...")
                            break
                        
                        # Respetar pausa
                        while self.pausado_ref.get('valor', False):
                            self.sleep_inteligente(0.5)
                            if self.pausado_ref.get('detener', False):
                                break
                        
                        # Si se detectó cierre, salir
                        if self.pausado_ref.get('detener', False):
                            break
                        
                        # ==================== CLEANUP: Cerrar pestañas huérfanas ====================
                        try:
                            ventanas_actuales = self.driver.window_handles
                            if len(ventanas_actuales) > 1:
                                print(f"  [CLEANUP] Detectadas {len(ventanas_actuales)} pestañas abiertas. Limpiando...")
                                ventana_principal_local = self.driver.current_window_handle
                                for ventana in ventanas_actuales:
                                    if ventana != ventana_principal_local:
                                        try:
                                            self.driver.switch_to.window(ventana)
                                            self.driver.close()
                                            print(f"    [CLEANUP] Pestaña huérfana cerrada")
                                        except:
                                            pass
                                self.driver.switch_to.window(ventana_principal_local)
                                print(f"  [CLEANUP] Volviendo a ventana principal")
                        except Exception as e:
                            print(f"  [CLEANUP ERROR] {str(e)[:40]}")
                        
                        # Buscar en Excel
                        idx, fila = self.buscar_folio_en_excel(folio_str)
                        
                        if idx is None:
                            print(f"[SKIP] Folio {folio_str} no encontrado en Excel")
                            folios_saltados += 1
                            continue
                        
                        # Extraer montos
                        subtotal = float(fila['SUBTOTAL'])
                        ieps = float(fila['IEPS'])
                        
                        print(f"\n[PROC] Procesando folio {folio_str} (${subtotal:.2f} + ${ieps:.2f} IEPS)")
                        self.callbacks['imprimir'](f"[PROC] Folio {folio_str} (${subtotal:.2f} + ${ieps:.2f})", warning=False)
                        self.callbacks['actualizar_folio'](int(folio_str), 'en_progreso')
                        
                        # Procesar el folio
                        resultado = self.procesar_folio(folio_str, subtotal, ieps)
                        
                        if resultado:
                            folios_totales_procesados += 1
                            self.callbacks['actualizar_folio'](int(folio_str), 'procesado')
                            self.callbacks['imprimir'](f"[OK] Folio {folio_str} completado", success=True)
                        else:
                            self.callbacks['actualizar_folio'](int(folio_str), 'procesado', error=True)
                            self.callbacks['imprimir'](f"[ERROR] Folio {folio_str} - Error", error=True)
                            
                            # Si hay error y el bot está pausado → ROMPER el loop
                            if self.pausado_ref.get('valor', False):
                                print(f"[PAUSE] Bot pausado tras error en folio {folio_str}")
                                break  # Romper el loop para salir de la página
                        
                        # Actualizar progreso
                        porcentaje = int((folios_totales_procesados / total_folios_excel) * 100)
                        self.callbacks['actualizar_progreso'](porcentaje, folios_totales_procesados, total_folios_excel)
                        self.sleep_inteligente(1)
                    
                    except Exception as e_folio:
                        # Error procesando folio individual
                        print(f"[ERROR] Excepción procesando folio {folio_str}: {str(e_folio)[:60]}")
                        self.callbacks['actualizar_folio'](int(folio_str), 'procesado', error=True)
                        self.callbacks['imprimir'](f"[ERROR] Folio {folio_str}: {str(e_folio)[:40]}", error=True)
                        
                        # Intentar recuperar conexión
                        try:
                            self.driver.switch_to.window(ventana_principal_local)
                            print(f"[RECOVER] Volviendo a ventana principal...")
                        except:
                            print(f"[RECOVER] No se pudo recuperar")
                        
                        # Actualizar progreso aunque haya error
                        porcentaje = int((folios_totales_procesados / total_folios_excel) * 100)
                        self.callbacks['actualizar_progreso'](porcentaje, folios_totales_procesados, total_folios_excel)
                
                # Si se pausó el bot durante la página, salir del loop principal
                if self.pausado_ref.get('valor', False):
                    print(f"[PAUSE] Bot pausado. Saliendo del loop de páginas...")
                    break
                
                # Si se detectó cierre durante la página, salir del loop principal
                if self.pausado_ref.get('detener', False):
                    print(f"[STOP] Cierre detectado. Finalizando...")
                    break
                
                # Ir a la siguiente página
                try:
                    print(f"\n[NEXT] Navegando a página siguiente...")
                    # Intentar múltiples selectores para el botón siguiente
                    boton_siguiente = None
                    selectores = [
                        (By.ID, "invoices-grid-table_next"),  # ID específico
                        (By.XPATH, "//a[@class='paginate_button next']"),  # Clase y atributo
                        (By.XPATH, "//a[@id='invoices-grid-table_next']"),  # Por ID en XPath
                        (By.XPATH, "//a[@rel='next']"),  # Fallback original
                    ]
                    
                    for selector_type, selector_value in selectores:
                        try:
                            elementos = self.driver.find_elements(selector_type, selector_value)
                            if elementos:
                                boton = elementos[0]
                                # Verificar que el botón está habilitado (sin clase 'disabled')
                                clase = boton.get_attribute('class') or ''
                                if 'disabled' not in clase:
                                    boton_siguiente = boton
                                    print(f"  [OK] Botón encontrado con selector: {selector_value[:40]}")
                                    break
                        except:
                            continue
                    
                    if boton_siguiente:
                        self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", boton_siguiente)
                        self.sleep_inteligente(1)
                        boton_siguiente.click()
                        pagina += 1
                        self.sleep_inteligente(3)
                    else:
                        print(f"[DONE] No hay más páginas (botón siguiente no encontrado o deshabilitado)")
                        break
                except Exception as e:
                    print(f"[DONE] No hay más páginas: {str(e)[:50]}")
                    break
            
            # Resumen final
            print(f"\n{'='*60}")
            print(f"[RESUMEN] CAMBIO DE IEPS FINALIZADO")
            print(f"  Folios procesados: {folios_totales_procesados}/{total_folios_excel}")
            print(f"  Folios saltados: {folios_saltados}")
            print(f"  Porcentaje: {int((folios_totales_procesados/total_folios_excel)*100)}%")
            print(f"{'='*60}\n")
            
            self.callbacks['imprimir'](f"[FINALIZADO] Procesados {folios_totales_procesados}/{total_folios_excel} folios", success=True)
            
        except Exception as e:
            print(f"[FATAL] Error en ejecutar: {str(e)}")
            self.callbacks['imprimir'](f"[ERROR FATAL] {str(e)}", error=True)
            import traceback
            traceback.print_exc()
