# -*- coding: utf-8 -*-
"""
Controlador para módulo de Conciliación de Flujos vs Contalink
Orquesta la carga de archivos, procesamiento y generación de reportes
"""

import pandas as pd
import os
from pathlib import Path
from typing import Tuple, Dict, Optional
from datetime import datetime
from .algoritmo import liquidacion_secuencial, generar_reporte_conciliacion


class ConciliacionController:
    """Controlador para la conciliación de flujos"""
    
    def __init__(self):
        """Inicializar controlador"""
        self.df_cfdi = None
        self.df_resultado = None
        self.resumen = None
        self.archivo_cargado = None
        self.ultima_fecha_conciliacion = None
    
    def cargar_excel(self, ruta_archivo: str) -> Tuple[bool, str]:
        """
        Carga un archivo Excel con CFDI.
        Solo carga registros donde Pago = "si"
        
        Parameters:
        -----------
        ruta_archivo : str
            Ruta del archivo Excel a cargar
        
        Returns:
        --------
        Tuple[bool, str]
            (éxito, mensaje)
        """
        
        try:
            if not os.path.exists(ruta_archivo):
                return False, f"Archivo no encontrado: {ruta_archivo}"
            
            # Leer Excel
            df = pd.read_excel(ruta_archivo)
            
            # Validar columnas requeridas
            columnas_requeridas = ['UUID', 'Folio', 'Total', 'Pagado', 'SUBTOTAL', 'CLIENTE']
            faltantes = [col for col in columnas_requeridas if col not in df.columns]
            
            if faltantes:
                return False, f"Faltan columnas requeridas: {', '.join(faltantes)}"
            
            # Filtrar solo registros donde Pagado = "si"
            df_filtrado = df[df['Pagado'].astype(str).str.lower() == 'si'].copy()

            # Omitir folios con SUBTOTAL negativo
            df_filtrado['SUBTOTAL'] = pd.to_numeric(df_filtrado['SUBTOTAL'], errors='coerce')
            df_filtrado = df_filtrado[df_filtrado['SUBTOTAL'] >= 0].copy()

            # Asegurar tipo numérico para Total
            df_filtrado['Total'] = pd.to_numeric(df_filtrado['Total'], errors='coerce')
            
            if df_filtrado.empty:
                return False, "No hay registros con Pagado = 'si' en el archivo"
            
            # Seleccionar solo las columnas necesarias
            self.df_cfdi = df_filtrado[['UUID', 'Folio', 'Total', 'Pagado']].copy()

            # Normalizar folios: evitar decimales cuando Excel los lee como float
            self.df_cfdi['Folio'] = self.df_cfdi['Folio'].apply(self._normalizar_folio)
            
            # Limpiar datos: convertir Total a numérico
            self.df_cfdi['Total'] = pd.to_numeric(self.df_cfdi['Total'], errors='coerce')
            self.df_cfdi = self.df_cfdi.dropna(subset=['Total'])
            
            self.archivo_cargado = os.path.basename(ruta_archivo)
            
            mensaje = f"✓ Archivo cargado: {self.archivo_cargado} ({len(self.df_cfdi)} CFDI con pago)"
            return True, mensaje
            
        except Exception as e:
            return False, f"Error cargando archivo: {str(e)}"

    @staticmethod
    def _normalizar_folio(valor) -> str:
        if pd.isna(valor):
            return ''

        if isinstance(valor, (int, float)):
            try:
                if float(valor).is_integer():
                    return str(int(valor))
            except (ValueError, OverflowError):
                pass

        return str(valor).strip()
    
    def ejecutar_conciliacion(
        self,
        fecha_conciliacion: str,
        monto_tarjetas: float,
        monto_efectivo: float,
        monto_transferencias: float
    ) -> Tuple[bool, str]:
        """
        Ejecuta el algoritmo de conciliación.
        
        Parameters:
        -----------
        fecha_conciliacion : str
            Fecha en formato 'YYYY-MM-DD' o 'YYYY-MM'
        monto_tarjetas : float
            Monto total en tarjetas
        monto_efectivo : float
            Monto total en efectivo
        monto_transferencias : float
            Monto total en transferencias
        
        Returns:
        --------
        Tuple[bool, str]
            (éxito, mensaje)
        """
        
        try:
            if self.df_cfdi is None or self.df_cfdi.empty:
                return False, "No hay archivo cargado"
            
            # Validar montos
            if monto_tarjetas < 0 or monto_efectivo < 0 or monto_transferencias < 0:
                return False, "Los montos no pueden ser negativos"
            
            # Ejecutar liquidación
            self.df_resultado, self.resumen = liquidacion_secuencial(
                self.df_cfdi,
                fecha_conciliacion,
                monto_tarjetas,
                monto_efectivo,
                monto_transferencias
            )
            
            self.ultima_fecha_conciliacion = fecha_conciliacion
            
            mensaje = f"✓ Conciliación ejecutada: {self.resumen['conciliados_completos']} completos, {self.resumen['conciliados_parciales']} parciales"
            return True, mensaje
            
        except Exception as e:
            return False, f"Error ejecutando conciliación: {str(e)}"
    
    def obtener_resultado(self) -> Optional[pd.DataFrame]:
        """Obtiene el DataFrame de resultado"""
        return self.df_resultado
    
    def obtener_resumen(self) -> Optional[Dict]:
        """Obtiene el diccionario de resumen"""
        return self.resumen
    
    def generar_reporte(self) -> Optional[str]:
        """Genera reporte textual"""
        if self.df_resultado is None or self.resumen is None:
            return None
        return generar_reporte_conciliacion(self.df_resultado, self.resumen)
    
    def exportar_resultado(self, ruta_salida: str) -> Tuple[bool, str]:
        """
        Exporta el resultado a un archivo Excel.
        
        Parameters:
        -----------
        ruta_salida : str
            Ruta donde guardar el archivo
        
        Returns:
        --------
        Tuple[bool, str]
            (éxito, mensaje)
        """
        
        try:
            if self.df_resultado is None:
                return False, "No hay resultado para exportar"
            
            # Crear writer
            with pd.ExcelWriter(ruta_salida, engine='openpyxl') as writer:
                # Hoja 1: Resultado detallado
                self.df_resultado.to_excel(writer, sheet_name='Conciliacion', index=False)
                
                # Hoja 2: Resumen
                if self.resumen:
                    resumen_data = {
                        'Métrica': [
                            'Total CFDI',
                            'Monto Total CFDI',
                            'Conciliados Completos',
                            'Conciliados Parciales',
                            'No Conciliados'
                        ],
                        'Valor': [
                            self.resumen['total_cfdi'],
                            f"${self.resumen['total_monto_cfdi']:.2f}",
                            self.resumen['conciliados_completos'],
                            self.resumen['conciliados_parciales'],
                            self.resumen['no_conciliados']
                        ]
                    }
                    df_resumen = pd.DataFrame(resumen_data)
                    df_resumen.to_excel(writer, sheet_name='Resumen', index=False)
            
            return True, f"✓ Archivo exportado: {ruta_salida}"
            
        except Exception as e:
            return False, f"Error exportando: {str(e)}"
    
    def obtener_estadisticas(self) -> Optional[Dict]:
        """
        Obtiene estadísticas detalladas de la conciliación.
        
        Returns:
        --------
        Dict con estadísticas
        """
        
        if self.df_resultado is None:
            return None
        
        return {
            'porcentaje_conciliacion': (
                self.resumen['conciliados_completos'] / self.resumen['total_cfdi'] * 100
                if self.resumen['total_cfdi'] > 0 else 0
            ),
            'monto_conciliado': self.df_resultado[
                self.df_resultado['Estado_Conciliacion'] != 'No Conciliado'
            ]['Monto_Conciliado'].sum(),
            'monto_no_conciliado': self.df_resultado[
                self.df_resultado['Estado_Conciliacion'] == 'No Conciliado'
            ]['Monto_Pendiente'].sum(),
            'promedio_monto_cfdi': self.df_resultado['Monto'].mean()
        }
