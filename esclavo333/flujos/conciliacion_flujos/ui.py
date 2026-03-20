# -*- coding: utf-8 -*-
"""
Interfaz PyQt5 para el módulo de Conciliación de Flujos vs Contalink
"""

import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

import pandas as pd
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QDateEdit,
    QSpinBox, QDoubleSpinBox, QFrame, QMessageBox, QFileDialog,
    QProgressBar, QTabWidget, QTextEdit, QMenu
)
from PyQt5.QtCore import Qt, QDate, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QDropEvent, QDragEnterEvent, QKeySequence
from PyQt5.QtWidgets import QApplication

from .controller import ConciliacionController


class MontoSpinBox(QDoubleSpinBox):
    """Custom QDoubleSpinBox con soporte para copiar/pegar"""
    
    def contextMenuEvent(self, event):
        """Crea un menú contextual con Cut, Copy, Paste"""
        menu = QMenu(self)
        
        # Cut
        cut_action = menu.addAction("✂️ Cortar")
        cut_action.triggered.connect(self._cut)
        
        # Copy
        copy_action = menu.addAction("📋 Copiar")
        copy_action.triggered.connect(self._copy)
        
        # Paste
        paste_action = menu.addAction("📌 Pegar")
        paste_action.triggered.connect(self._paste)
        
        menu.exec_(event.globalPos())
    
    def _cut(self):
        """Corta el valor al portapapeles"""
        self._copy()
        self.setValue(0)
    
    def _copy(self):
        """Copia el valor al portapapeles"""
        clipboard = QApplication.clipboard()
        clipboard.setText(str(self.value()))
    
    def _paste(self):
        """Pega el valor exacto desde el portapapeles sin redondeos"""
        clipboard = QApplication.clipboard()
        text = clipboard.text()
        try:
            # Limpiar: remover símbolos monetarios y espacios
            cleaned = text.replace(',', '.').replace('$', '').replace(' ', '').strip()
            value = float(cleaned)
            # Pegar valor exacto sin redondeos ni validaciones
            self.setValue(value)
        except ValueError:
            pass  # Ignorar si no es un número válido
    
    def keyPressEvent(self, event):
        """Maneja atajos de teclado"""
        if event.matches(QKeySequence.Paste):
            self._paste()
        elif event.matches(QKeySequence.Copy):
            self._copy()
        elif event.matches(QKeySequence.Cut):
            self._cut()
        else:
            super().keyPressEvent(event)


class ConciliacionWorker(QThread):
    """Worker thread para ejecutar la conciliación sin bloquear la UI"""
    
    finished = pyqtSignal()
    progress = pyqtSignal(str)
    error = pyqtSignal(str)
    
    def __init__(self, controller, fecha, monto_tarjetas, monto_efectivo, monto_transferencias):
        super().__init__()
        self.controller = controller
        self.fecha = fecha
        self.monto_tarjetas = monto_tarjetas
        self.monto_efectivo = monto_efectivo
        self.monto_transferencias = monto_transferencias
    
    def run(self):
        try:
            self.progress.emit("Iniciando conciliación...")
            
            # Ejecutar conciliación
            resultado_ok = self.controller.ejecutar_conciliacion(
                fecha_conciliacion=self.fecha,
                monto_tarjetas=self.monto_tarjetas,
                monto_efectivo=self.monto_efectivo,
                monto_transferencias=self.monto_transferencias
            )
            
            if resultado_ok:
                self.progress.emit("Conciliación completada exitosamente")
            else:
                self.error.emit("Error al ejecutar la conciliación")
            
            self.finished.emit()
        except Exception as e:
            self.error.emit(f"Error: {str(e)}")
            self.finished.emit()


class ConciliacionWidget(QWidget):
    """Widget principal para la conciliación de flujos"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.controller = ConciliacionController()
        self.worker = None
        self.initUI()
        self.setAcceptDrops(True)
    
    def initUI(self):
        """Inicializa los componentes de la interfaz"""
        main_layout = QVBoxLayout()
        
        # ============ SECCIÓN: CARGA DE ARCHIVO ============
        file_section = QFrame()
        file_section.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        file_layout = QVBoxLayout()
        
        titulo_archivo = QLabel("📂 Cargar Archivo CFDI")
        titulo_archivo.setFont(QFont("Arial", 11, QFont.Bold))
        file_layout.addWidget(titulo_archivo)
        
        # Zona drag-drop
        self.drop_area = QFrame()
        self.drop_area.setStyleSheet("""
            QFrame {
                border: 2px dashed #3498db;
                border-radius: 8px;
                background-color: #ecf0f1;
                min-height: 80px;
            }
        """)
        self.drop_area.setAcceptDrops(True)
        drop_layout = QVBoxLayout()
        
        self.drop_label = QLabel("Arrastra un archivo Excel aquí\no haz clic para seleccionar")
        self.drop_label.setAlignment(Qt.AlignCenter)
        self.drop_label.setFont(QFont("Arial", 10))
        self.drop_label.setStyleSheet("color: #7f8c8d;")
        drop_layout.addWidget(self.drop_label)
        
        self.drop_area.setLayout(drop_layout)
        self.drop_area.mousePressEvent = self.select_file
        file_layout.addWidget(self.drop_area)
        
        # Archivo seleccionado
        file_info_layout = QHBoxLayout()
        QLabel("Archivo:")
        self.file_label = QLabel("Ningún archivo cargado")
        self.file_label.setStyleSheet("color: #95a5a6; font-style: italic;")
        file_info_layout.addWidget(QLabel("Archivo:"))
        file_info_layout.addWidget(self.file_label)
        file_layout.addLayout(file_info_layout)
        
        file_section.setLayout(file_layout)
        main_layout.addWidget(file_section)
        
        # ============ SECCIÓN: PARÁMETROS ============
        params_section = QFrame()
        params_section.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        params_layout = QVBoxLayout()
        
        titulo_params = QLabel("⚙️ Parámetros de Conciliación")
        titulo_params.setFont(QFont("Arial", 11, QFont.Bold))
        params_layout.addWidget(titulo_params)
        
        # Fecha
        fecha_layout = QHBoxLayout()
        fecha_layout.addWidget(QLabel("Fecha a Conciliar:"))
        self.date_edit = QDateEdit()
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("dd/MM/yyyy")
        fecha_layout.addWidget(self.date_edit)
        fecha_layout.addStretch()
        params_layout.addLayout(fecha_layout)
        
        # Montos
        montos_layout = QHBoxLayout()
        
        # Monto Tarjetas
        montos_layout.addWidget(QLabel("Monto Tarjetas ($):"))
        self.spin_tarjetas = MontoSpinBox()
        self.spin_tarjetas.setMaximum(999999999999.99)
        self.spin_tarjetas.setDecimals(2)
        self.spin_tarjetas.setStyleSheet("min-width: 120px;")
        montos_layout.addWidget(self.spin_tarjetas)
        
        # Monto Efectivo
        montos_layout.addWidget(QLabel("Monto Efectivo ($):"))
        self.spin_efectivo = MontoSpinBox()
        self.spin_efectivo.setMaximum(999999999999.99)
        self.spin_efectivo.setDecimals(2)
        self.spin_efectivo.setStyleSheet("min-width: 120px;")
        montos_layout.addWidget(self.spin_efectivo)
        
        # Monto Transferencias
        montos_layout.addWidget(QLabel("Monto Transferencias ($):"))
        self.spin_transferencias = MontoSpinBox()
        self.spin_transferencias.setMaximum(999999999999.99)
        self.spin_transferencias.setDecimals(2)
        self.spin_transferencias.setStyleSheet("min-width: 120px;")
        montos_layout.addWidget(self.spin_transferencias)
        
        montos_layout.addStretch()
        params_layout.addLayout(montos_layout)
        
        params_section.setLayout(params_layout)
        main_layout.addWidget(params_section)
        
        # ============ SECCIÓN: CONTROL ============
        control_layout = QHBoxLayout()
        
        self.btn_ejecutar = QPushButton("▶ Ejecutar Conciliación")
        self.btn_ejecutar.setFont(QFont("Arial", 10, QFont.Bold))
        self.btn_ejecutar.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                min-width: 180px;
            }
            QPushButton:hover {
                background-color: #229954;
            }
            QPushButton:pressed {
                background-color: #1e8449;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        self.btn_ejecutar.clicked.connect(self.ejecutar_conciliacion)
        self.btn_ejecutar.setEnabled(False)
        control_layout.addWidget(self.btn_ejecutar)
        
        self.btn_exportar = QPushButton("💾 Exportar Resultados")
        self.btn_exportar.setFont(QFont("Arial", 10, QFont.Bold))
        self.btn_exportar.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                min-width: 180px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:pressed {
                background-color: #1f618d;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        self.btn_exportar.clicked.connect(self.exportar_resultados)
        self.btn_exportar.setEnabled(False)
        control_layout.addWidget(self.btn_exportar)
        
        control_layout.addStretch()
        main_layout.addLayout(control_layout)
        
        # ============ SECCIÓN: PROGRESO ============
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                background-color: #ecf0f1;
            }
            QProgressBar::chunk {
                background-color: #27ae60;
            }
        """)
        main_layout.addWidget(self.progress_bar)
        
        # Estado
        self.status_label = QLabel("Estado: Esperando archivo...")
        self.status_label.setStyleSheet("color: #7f8c8d; font-style: italic;")
        main_layout.addWidget(self.status_label)
        
        # ============ SECCIÓN: RESULTADOS ============
        results_section = QFrame()
        results_section.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        results_layout = QVBoxLayout()
        
        titulo_resultados = QLabel("📊 Resultados de la Conciliación")
        titulo_resultados.setFont(QFont("Arial", 11, QFont.Bold))
        results_layout.addWidget(titulo_resultados)
        
        # Tabla de resultados
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(6)
        self.results_table.setHorizontalHeaderLabels([
            "CFDI", "Monto", "Estado", "Conciliado", "Pendiente", "Observaciones"
        ])
        self.results_table.setMaximumHeight(250)
        self.results_table.setVisible(False)
        results_layout.addWidget(self.results_table)
        
        # Resumen
        self.resumen_text = QTextEdit()
        self.resumen_text.setReadOnly(True)
        self.resumen_text.setMaximumHeight(150)
        self.resumen_text.setVisible(False)
        results_layout.addWidget(self.resumen_text)
        
        results_section.setLayout(results_layout)
        main_layout.addWidget(results_section)
        
        main_layout.addStretch()
        self.setLayout(main_layout)
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """Maneja el evento de arrastrar sobre el widget"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.drop_area.setStyleSheet("""
                QFrame {
                    border: 2px dashed #27ae60;
                    border-radius: 8px;
                    background-color: #d5f4e6;
                    min-height: 80px;
                }
            """)
    
    def dragLeaveEvent(self, event):
        """Maneja el evento de salir del widget"""
        self.drop_area.setStyleSheet("""
            QFrame {
                border: 2px dashed #3498db;
                border-radius: 8px;
                background-color: #ecf0f1;
                min-height: 80px;
            }
        """)
    
    def dropEvent(self, event: QDropEvent):
        """Maneja el evento de soltar archivo"""
        files = [u.toLocalFile() for u in event.mimeData().urls()]
        if files:
            self.cargar_archivo(files[0])
        
        self.drop_area.setStyleSheet("""
            QFrame {
                border: 2px dashed #3498db;
                border-radius: 8px;
                background-color: #ecf0f1;
                min-height: 80px;
            }
        """)
    
    def select_file(self, event):
        """Abre diálogo para seleccionar archivo"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar archivo CFDI",
            "",
            "Excel Files (*.xlsx *.xls);;All Files (*)"
        )
        if file_path:
            self.cargar_archivo(file_path)
    
    def cargar_archivo(self, file_path: str):
        """Carga el archivo Excel"""
        try:
            self.status_label.setText(f"Cargando archivo: {Path(file_path).name}...")
            
            # Cargar con el controller
            if self.controller.cargar_excel(file_path):
                self.file_label.setText(f"✓ {Path(file_path).name}")
                self.file_label.setStyleSheet("color: #27ae60;")
                self.btn_ejecutar.setEnabled(True)
                self.status_label.setText(f"Archivo cargado: {Path(file_path).name}")
            else:
                QMessageBox.warning(
                    self,
                    "Error",
                    "No se pudo cargar el archivo. Verifica el formato."
                )
                self.status_label.setText("Error al cargar el archivo")
        
        except Exception as e:
            QMessageBox.critical(
                self,
                "Error",
                f"Error al cargar archivo: {str(e)}"
            )
            self.status_label.setText(f"Error: {str(e)}")
    
    def ejecutar_conciliacion(self):
        """Ejecuta la conciliación en un thread separado"""
        if not hasattr(self.controller, 'df_cfdi') or self.controller.df_cfdi is None:
            QMessageBox.warning(self, "Error", "Carga un archivo primero")
            return
        
        # Obtener parámetros
        fecha = self.date_edit.date().toPyDate()
        monto_tarjetas = self.spin_tarjetas.value()
        monto_efectivo = self.spin_efectivo.value()
        monto_transferencias = self.spin_transferencias.value()
        
        # Validar
        if monto_tarjetas <= 0 and monto_efectivo <= 0 and monto_transferencias <= 0:
            QMessageBox.warning(self, "Error", "Ingresa al menos un monto")
            return
        
        # Deshabilitar controles
        self.btn_ejecutar.setEnabled(False)
        self.btn_exportar.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(50)
        
        # Crear y iniciar worker
        self.worker = ConciliacionWorker(
            self.controller,
            fecha,
            monto_tarjetas,
            monto_efectivo,
            monto_transferencias
        )
        self.worker.progress.connect(self.actualizar_estado)
        self.worker.error.connect(self.mostrar_error)
        self.worker.finished.connect(self.conciliacion_completada)
        self.worker.start()
    
    def actualizar_estado(self, mensaje: str):
        """Actualiza el estado de la ejecución"""
        self.status_label.setText(f"Estado: {mensaje}")
    
    def mostrar_error(self, error: str):
        """Muestra un error"""
        QMessageBox.critical(self, "Error", error)
        self.status_label.setText(f"Error: {error}")
    
    def conciliacion_completada(self):
        """Callback cuando la conciliación termina"""
        self.progress_bar.setValue(100)
        
        try:
            # Mostrar resultados
            if hasattr(self.controller, 'df_resultado') and self.controller.df_resultado is not None:
                self.mostrar_resultados()
                self.btn_exportar.setEnabled(True)
                self.status_label.setText("✓ Conciliación completada exitosamente")
            else:
                self.status_label.setText("Conciliación completada sin resultados")
        
        except Exception as e:
            self.status_label.setText(f"Error al mostrar resultados: {str(e)}")
        
        finally:
            self.btn_ejecutar.setEnabled(True)
            self.progress_bar.setVisible(False)
    
    def mostrar_resultados(self):
        """Muestra los resultados en la tabla"""
        try:
            df = self.controller.df_resultado
            
            # Limpiar tabla
            self.results_table.setRowCount(0)
            
            # Llenar tabla
            for idx, row in df.iterrows():
                row_pos = self.results_table.rowCount()
                self.results_table.insertRow(row_pos)
                
                # CFDI
                item_cfdi = QTableWidgetItem(str(row.get('CFDI', '')))
                self.results_table.setItem(row_pos, 0, item_cfdi)
                
                # Monto
                item_monto = QTableWidgetItem(f"${row.get('Monto', 0):,.2f}")
                self.results_table.setItem(row_pos, 1, item_monto)
                
                # Estado
                estado = str(row.get('Estado_Conciliacion', ''))
                item_estado = QTableWidgetItem(estado)
                if 'Conciliado' in estado:
                    item_estado.setBackground(QColor('#d5f4e6'))
                elif 'Parcial' in estado:
                    item_estado.setBackground(QColor('#fdeaa8'))
                else:
                    item_estado.setBackground(QColor('#fadbd8'))
                self.results_table.setItem(row_pos, 2, item_estado)
                
                # Conciliado
                item_conc = QTableWidgetItem(f"${row.get('Monto_Conciliado', 0):,.2f}")
                self.results_table.setItem(row_pos, 3, item_conc)
                
                # Pendiente
                item_pend = QTableWidgetItem(f"${row.get('Monto_Pendiente', 0):,.2f}")
                self.results_table.setItem(row_pos, 4, item_pend)
                
                # Observaciones
                item_obs = QTableWidgetItem(str(row.get('Observaciones', '')))
                self.results_table.setItem(row_pos, 5, item_obs)
            
            self.results_table.setVisible(True)
            
            # Mostrar resumen
            if hasattr(self.controller, 'resumen') and self.controller.resumen:
                resumen_text = self._generar_texto_resumen(self.controller.resumen)
                self.resumen_text.setText(resumen_text)
                self.resumen_text.setVisible(True)
        
        except Exception as e:
            self.status_label.setText(f"Error al mostrar resultados: {str(e)}")
    
    def _generar_texto_resumen(self, resumen: dict) -> str:
        """Genera texto del resumen"""
        texto = "📊 RESUMEN DE CONCILIACIÓN\n"
        texto += "=" * 50 + "\n\n"
        
        if 'total_cfdi' in resumen:
            texto += f"Total CFDI: ${resumen['total_cfdi']:,.2f}\n"
        if 'total_conciliado' in resumen:
            texto += f"Total Conciliado: ${resumen['total_conciliado']:,.2f}\n"
        if 'total_pendiente' in resumen:
            texto += f"Total Pendiente: ${resumen['total_pendiente']:,.2f}\n"
        if 'porcentaje_conciliacion' in resumen:
            texto += f"% Conciliación: {resumen['porcentaje_conciliacion']:.2f}%\n"
        
        if 'registros_conciliados' in resumen:
            texto += f"\nRegistros Conciliados: {resumen['registros_conciliados']}\n"
        if 'registros_parciales' in resumen:
            texto += f"Registros Parciales: {resumen['registros_parciales']}\n"
        if 'registros_pendientes' in resumen:
            texto += f"Registros Pendientes: {resumen['registros_pendientes']}\n"
        
        return texto
    
    def exportar_resultados(self):
        """Exporta los resultados a Excel"""
        try:
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Guardar resultados",
                f"Conciliacion_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                "Excel Files (*.xlsx);;All Files (*)"
            )
            
            if file_path:
                self.status_label.setText("Exportando resultados...")
                self.controller.exportar_resultado(file_path)
                self.status_label.setText(f"✓ Resultados exportados: {Path(file_path).name}")
                QMessageBox.information(self, "Éxito", f"Archivo guardado:\n{file_path}")
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error al exportar: {str(e)}")
            self.status_label.setText(f"Error al exportar: {str(e)}")


if __name__ == '__main__':
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv)
    widget = ConciliacionWidget()
    widget.show()
    sys.exit(app.exec_())
