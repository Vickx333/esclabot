# -*- coding: utf-8 -*-
"""
Algoritmo de Liquidación Secuencial para Conciliación de Flujos vs Contalink
Procesa CFDI y los asigna contra montos bancarios usando estrategia de "first-fit"
"""

import pandas as pd
from datetime import datetime
from typing import Dict, List, Tuple


def liquidacion_secuencial(
    df_cfdi: pd.DataFrame,
    fecha_conciliacion: str,
    monto_tarjetas: float,
    monto_efectivo: float,
    monto_transferencias: float
) -> Tuple[pd.DataFrame, Dict]:
    """
    Ejecuta el algoritmo de liquidación secuencial para conciliar CFDI.
    Asigna cada CFDI secuencialmente contra los montos bancarios disponibles.
    
    Parameters:
    -----------
    df_cfdi : pd.DataFrame
        DataFrame con columnas: UUID, Folio, Total, Pagado
    
    fecha_conciliacion : str
        Fecha a conciliar en formato 'YYYY-MM-DD' o 'YYYY-MM'
    
    monto_tarjetas : float
        Monto total en tarjetas según el banco
    
    monto_efectivo : float
        Monto total en efectivo según el banco
    
    monto_transferencias : float
        Monto total en transferencias según el banco
    
    Returns:
    --------
    Tuple[pd.DataFrame, Dict]
        - DataFrame con resultado de conciliación (cada CFDI marcado)
        - Diccionario con resumen de conciliación
    """
    
    # Crear copia para no modificar original
    df_resultado = df_cfdi.copy()
    
    # Inicializar saldos bancarios por tipo de pago
    saldos_banco = {
        'TARJETAS': monto_tarjetas,
        'EFECTIVO': monto_efectivo,
        'TRANSFERENCIAS': monto_transferencias,
    }
    
    # Cola de métodos de pago a usar (en orden)
    metodos_orden = ['TARJETAS', 'EFECTIVO', 'TRANSFERENCIAS']
    metodo_actual_idx = 0
    
    # Inicializar columnas de resultado
    df_resultado['Metodo_Asignado'] = ''
    df_resultado['Estado_Conciliacion'] = 'No Conciliado'
    df_resultado['Monto_Conciliado'] = 0.0
    df_resultado['Monto_Pendiente'] = df_resultado['Total']
    df_resultado['Observaciones'] = ''
    
    # Procesar cada CFDI secuencialmente
    for idx, row in df_resultado.iterrows():
        monto_cfdi = row['Total']
        monto_pendiente = monto_cfdi
        metodo_usado = None
        
        # Intentar asignar el CFDI contra los saldos disponibles
        for intento in range(len(metodos_orden)):
            metodo_actual = metodos_orden[metodo_actual_idx % len(metodos_orden)]
            saldo_disponible = saldos_banco[metodo_actual]
            
            if saldo_disponible > 0:
                # Si el saldo cubre completamente el CFDI
                if saldo_disponible >= monto_cfdi:
                    saldos_banco[metodo_actual] -= monto_cfdi
                    df_resultado.at[idx, 'Metodo_Asignado'] = metodo_actual
                    df_resultado.at[idx, 'Estado_Conciliacion'] = 'Conciliado Completo'
                    df_resultado.at[idx, 'Monto_Conciliado'] = monto_cfdi
                    df_resultado.at[idx, 'Monto_Pendiente'] = 0.0
                    df_resultado.at[idx, 'Observaciones'] = f'Conciliado contra {metodo_actual}'
                    monto_pendiente = 0.0
                    metodo_usado = metodo_actual
                    metodo_actual_idx += 1
                    break
                else:
                    # Si el saldo cubre parcialmente
                    conciliado = saldo_disponible
                    saldos_banco[metodo_actual] = 0
                    monto_cfdi -= conciliado
                    monto_pendiente -= conciliado
                    
                    # Si esto es el último CFDI asignado a este método, pasar al siguiente
                    metodo_actual_idx += 1
            else:
                metodo_actual_idx += 1
        
        # Si no se concilió completamente
        if monto_pendiente > 0.00001:  # Pequeño margen por decimales
            if not metodo_usado:
                df_resultado.at[idx, 'Metodo_Asignado'] = 'NO ASIGNADO'
                df_resultado.at[idx, 'Estado_Conciliacion'] = 'No Conciliado'
                df_resultado.at[idx, 'Monto_Conciliado'] = monto_cfdi - monto_pendiente
                df_resultado.at[idx, 'Monto_Pendiente'] = monto_pendiente
                df_resultado.at[idx, 'Observaciones'] = 'Sin saldos disponibles'
            else:
                df_resultado.at[idx, 'Estado_Conciliacion'] = 'Conciliado Parcial'
                df_resultado.at[idx, 'Monto_Pendiente'] = monto_pendiente
    
    # Calcular resumen
    resumen = _calcular_resumen(
        df_resultado,
        saldos_banco,
        monto_tarjetas,
        monto_efectivo,
        monto_transferencias,
    )

    return df_resultado, resumen


def _calcular_resumen(
    df_resultado: pd.DataFrame,
    saldos_banco: Dict[str, float],
    monto_tarjetas: float,
    monto_efectivo: float,
    monto_transferencias: float,
) -> Dict:
    saldos_iniciales = {
        'TARJETAS': monto_tarjetas,
        'EFECTIVO': monto_efectivo,
        'TRANSFERENCIAS': monto_transferencias,
    }

    resumen = {
        'total_cfdi': len(df_resultado),
        'total_monto_cfdi': df_resultado['Total'].sum(),
        'conciliados_completos': (df_resultado['Estado_Conciliacion'] == 'Conciliado Completo').sum(),
        'conciliados_parciales': (df_resultado['Estado_Conciliacion'] == 'Conciliado Parcial').sum(),
        'no_conciliados': (df_resultado['Estado_Conciliacion'] == 'No Conciliado').sum(),
        'por_metodo': {},
        'detalles_por_metodo': {},
        'saldos_iniciales': saldos_iniciales,
        'saldos_finales': dict(saldos_banco),
    }

    for metodo in saldos_iniciales.keys():
        mask_metodo = df_resultado['Metodo_Asignado'] == metodo
        monto_conciliado = df_resultado.loc[mask_metodo, 'Monto_Conciliado'].sum()
        monto_pendiente = df_resultado.loc[mask_metodo, 'Monto_Pendiente'].sum()

        resumen['por_metodo'][metodo] = {
            'conciliados': (df_resultado[mask_metodo]['Estado_Conciliacion'] == 'Conciliado Completo').sum(),
            'parciales': (df_resultado[mask_metodo]['Estado_Conciliacion'] == 'Conciliado Parcial').sum(),
            'no_conciliados': (df_resultado[mask_metodo]['Estado_Conciliacion'] == 'No Conciliado').sum(),
            'saldo_final': saldos_banco.get(metodo, 0.0),
        }

        resumen['detalles_por_metodo'][metodo] = {
            'monto_banco_inicial': saldos_iniciales[metodo],
            'monto_conciliado': monto_conciliado,
            'monto_pendiente': monto_pendiente,
            'saldo_final': saldos_banco.get(metodo, 0.0),
        }

    return resumen


def generar_reporte_conciliacion(df_resultado: pd.DataFrame, resumen: Dict) -> str:
    """
    Genera un reporte textual de la conciliación.
    
    Parameters:
    -----------
    df_resultado : pd.DataFrame
        DataFrame con resultado de conciliación
    
    resumen : Dict
        Diccionario con resumen de conciliación
    
    Returns:
    --------
    str
        Reporte formateado
    """
    
    reporte = []
    reporte.append("=" * 80)
    reporte.append("REPORTE DE CONCILIACIÓN DE FLUJOS vs CONTALINK")
    reporte.append("=" * 80)
    reporte.append("")
    
    # Resumen general
    reporte.append("📊 RESUMEN GENERAL:")
    reporte.append(f"  • Total CFDI procesados: {resumen['total_cfdi']}")
    reporte.append(f"  • Monto total CFDI: ${resumen['total_monto_cfdi']:.2f}")
    reporte.append(f"  • Conciliados completos: {resumen['conciliados_completos']}")
    reporte.append(f"  • Conciliados parciales: {resumen['conciliados_parciales']}")
    reporte.append(f"  • No conciliados: {resumen['no_conciliados']}")
    reporte.append("")
    
    # Detalle por método de pago
    reporte.append("💳 DETALLE POR MÉTODO DE PAGO:")
    for metodo, detalles in resumen['por_metodo'].items():
        reporte.append(f"\n  {metodo}:")
        reporte.append(f"    ✓ Conciliados: {detalles['conciliados']}")
        reporte.append(f"    ⚠ Parciales: {detalles['parciales']}")
        reporte.append(f"    ✗ No conciliados: {detalles['no_conciliados']}")
        reporte.append(f"    💰 Saldo final: ${detalles['saldo_final']:.2f}")
    
    reporte.append("\n" + "=" * 80)
    
    return "\n".join(reporte)
