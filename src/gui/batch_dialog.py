# ═══════════════════════════════════════════════════════════════
# FILE: braille_reader/src/gui/batch_dialog.py
# Braille Reader - Batch Processing Dialog
# Cross-platform compatible (Windows 10 & Raspberry Pi OS)
# ═══════════════════════════════════════════════════════════════

"""
Batch Processing Dialog Module
Provides a dialog for processing multiple Braille images at once.
"""

import sys
from pathlib import Path
from typing import List, Optional
from dataclasses import dataclass

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QProgressBar, QGroupBox,
    QFileDialog, QMessageBox, QCheckBox, QComboBox, QTextEdit,
    QAbstractItemView, QSplitter, QWidget
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

from src.utils.logger import get_logger
from src.utils.config import get_config
from src.utils.export_handler import get_export_handler
from src.core.image_processor import ImageProcessor
from src.core.braille_decoder import BrailleDecoder

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None
    np = None


@dataclass
class BatchItem:
    """Represents a single item in batch processing."""
    file_path: str
    file_name: str
    status: str  # 'pending', 'processing', 'done', 'error'
    detected_text: str
    error_message: str
    confidence: float


class BatchWorker(QThread):
    """Worker thread for batch processing."""
    
    progress = pyqtSignal(int, str, str)  # index, status, text/error
    finished = pyqtSignal(list)  # List of BatchItem results
    
    def __init__(self, file_paths: List[str]):
        super().__init__()
        self.file_paths = file_paths
        self.logger = get_logger()
        self._should_stop = False
    
    def run(self):
        """Process all files."""
        results = []
        
        image_processor = ImageProcessor()
        decoder = BrailleDecoder()
        
        for i, file_path in enumerate(self.file_paths):
            if self._should_stop:
                break
            
            file_name = Path(file_path).name
            
            try:
                # Load image
                if image_processor.load_image(file_path):
                    image_processor.process_image()
                    processed = image_processor.get_grayscale_image()
                    
                    if processed is None:
                        processed = image_processor.get_original_image()
                    
                    # Detect Braille
                    result = decoder.decode_image(processed, debug=False)
                    
                    if result.text:
                        self.progress.emit(i, 'done', result.text)
                        results.append(BatchItem(
                            file_path=file_path,
                            file_name=file_name,
                            status='done',
                            detected_text=result.text,
                            error_message='',
                            confidence=result.confidence
                        ))
                    else:
                        self.progress.emit(i, 'done', '(No text detected)')
                        results.append(BatchItem(
                            file_path=file_path,
                            file_name=file_name,
                            status='done',
                            detected_text='',
                            error_message='No Braille text detected',
                            confidence=0.0
                        ))
                else:
                    self.progress.emit(i, 'error', 'Failed to load image')
                    results.append(BatchItem(
                        file_path=file_path,
                        file_name=file_name,
                        status='error',
                        detected_text='',
                        error_message='Failed to load image',
                        confidence=0.0
                    ))
                    
            except Exception as e:
                self.progress.emit(i, 'error', str(e))
                results.append(BatchItem(
                    file_path=file_path,
                    file_name=file_name,
                    status='error',
                    detected_text='',
                    error_message=str(e),
                    confidence=0.0
                ))
        
        self.finished.emit(results)
    
    def stop(self):
        """Stop processing."""
        self._should_stop = True


class BatchDialog(QDialog):
    """
    Dialog for batch processing multiple Braille images.
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.logger = get_logger()
        self.config = get_config()
        self.export_handler = get_export_handler()
        
        self.file_paths: List[str] = []
        self.results: List[BatchItem] = []
        self.worker: Optional[BatchWorker] = None
        
        self._setup_ui()
        self._connect_signals()
        
        self.logger.info("BatchDialog initialized")
    
    def _setup_ui(self):
        """Setup the dialog UI."""
        self.setWindowTitle("Batch Processing")
        self.setMinimumSize(800, 600)
        self.resize(900, 650)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        
        # Title
        title_label = QLabel("⚡ Batch Braille Processing")
        title_label.setFont(QFont("Arial", 16, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Main splitter
        splitter = QSplitter(Qt.Horizontal)
        
        # Left panel - File list
        left_panel = self._create_file_list_panel()
        splitter.addWidget(left_panel)
        
        # Right panel - Results
        right_panel = self._create_results_panel()
        splitter.addWidget(right_panel)
        
        splitter.setSizes([400, 500])
        layout.addWidget(splitter)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Status label
        self.status_label = QLabel("Add images to process")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("color: #666;")
        layout.addWidget(self.status_label)
        
        # Bottom buttons
        button_layout = QHBoxLayout()
        
        self.btn_process = QPushButton("⚡ Process All")
        self.btn_process.setMinimumHeight(40)
        self.btn_process.setEnabled(False)
        self.btn_process.setStyleSheet("""
            QPushButton { background-color: #E91E63; color: white; border: none; border-radius: 5px; font-weight: bold; font-size: 13px; }
            QPushButton:hover { background-color: #C2185B; }
            QPushButton:disabled { background-color: #888; }
        """)
        button_layout.addWidget(self.btn_process)
        
        self.btn_export = QPushButton("� Export All Results")
        self.btn_export.setMinimumHeight(40)
        self.btn_export.setEnabled(False)
        self.btn_export.setStyleSheet("""
            QPushButton { background-color: #4CAF50; color: white; border: none; border-radius: 5px; font-weight: bold; font-size: 13px; }
            QPushButton:hover { background-color: #388E3C; }
            QPushButton:disabled { background-color: #888; }
        """)
        button_layout.addWidget(self.btn_export)
        
        self.btn_close = QPushButton("Close")
        self.btn_close.setMinimumHeight(40)
        button_layout.addWidget(self.btn_close)
        
        layout.addLayout(button_layout)
    
    def _create_file_list_panel(self) -> QWidget:
        """Create the file list panel."""
        panel = QGroupBox("� Image Files")
        panel.setFont(QFont("Arial", 11, QFont.Bold))
        layout = QVBoxLayout(panel)
        
        # File list
        self.file_list = QListWidget()
        self.file_list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.file_list.setAlternatingRowColors(True)
        layout.addWidget(self.file_list)
        
        # Buttons
        btn_layout = QHBoxLayout()
        
        self.btn_add_files = QPushButton("➕ Add Files")
        self.btn_add_files.setStyleSheet("""
            QPushButton { background-color: #2196F3; color: white; border: none; border-radius: 4px; padding: 8px; }
            QPushButton:hover { background-color: #1976D2; }
        """)
        btn_layout.addWidget(self.btn_add_files)
        
        self.btn_add_folder = QPushButton("� Add Folder")
        self.btn_add_folder.setStyleSheet("""
            QPushButton { background-color: #FF9800; color: white; border: none; border-radius: 4px; padding: 8px; }
            QPushButton:hover { background-color: #F57C00; }
        """)
        btn_layout.addWidget(self.btn_add_folder)
        
        self.btn_remove = QPushButton("� Remove")
        self.btn_remove.setStyleSheet("""
            QPushButton { background-color: #f44336; color: white; border: none; border-radius: 4px; padding: 8px; }
            QPushButton:hover { background-color: #d32f2f; }
        """)
        btn_layout.addWidget(self.btn_remove)
        
        self.btn_clear = QPushButton("Clear All")
        btn_layout.addWidget(self.btn_clear)
        
        layout.addLayout(btn_layout)
        
        return panel
    
    def _create_results_panel(self) -> QWidget:
        """Create the results panel."""
        panel = QGroupBox("� Results")
        panel.setFont(QFont("Arial", 11, QFont.Bold))
        layout = QVBoxLayout(panel)
        
        # Results text area
        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        self.results_text.setFont(QFont("Consolas", 10))
        self.results_text.setPlaceholderText("Processing results will appear here...")
        layout.addWidget(self.results_text)
        
        # Export options
        export_layout = QHBoxLayout()
        export_layout.addWidget(QLabel("Export format:"))
        
        self.export_format = QComboBox()
        self.export_format.addItems(["TXT", "CSV", "PDF", "All Formats"])
        export_layout.addWidget(self.export_format)
        
        export_layout.addStretch()
        
        layout.addLayout(export_layout)
        
        return panel
    
    def _connect_signals(self):
        """Connect signals."""
        self.btn_add_files.clicked.connect(self._on_add_files)
        self.btn_add_folder.clicked.connect(self._on_add_folder)
        self.btn_remove.clicked.connect(self._on_remove_selected)
        self.btn_clear.clicked.connect(self._on_clear_all)
        self.btn_process.clicked.connect(self._on_process)
        self.btn_export.clicked.connect(self._on_export)
        self.btn_close.clicked.connect(self.close)
    
    def _on_add_files(self):
        """Add files from dialog."""
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Braille Images",
            str(Path.cwd()),
            "Images (*.png *.jpg *.jpeg *.bmp *.tiff *.tif)"
        )
        
        if file_paths:
            for path in file_paths:
                if path not in self.file_paths:
                    self.file_paths.append(path)
                    item = QListWidgetItem(Path(path).name)
                    item.setData(Qt.UserRole, path)
                    self.file_list.addItem(item)
            
            self._update_status()
    
    def _on_add_folder(self):
        """Add all images from a folder."""
        folder = QFileDialog.getExistingDirectory(self, "Select Folder")
        
        if folder:
            folder_path = Path(folder)
            extensions = ['*.png', '*.jpg', '*.jpeg', '*.bmp', '*.tiff', '*.tif']
            
            for ext in extensions:
                for file_path in folder_path.glob(ext):
                    path_str = str(file_path)
                    if path_str not in self.file_paths:
                        self.file_paths.append(path_str)
                        item = QListWidgetItem(file_path.name)
                        item.setData(Qt.UserRole, path_str)
                        self.file_list.addItem(item)
            
            self._update_status()
    
    def _on_remove_selected(self):
        """Remove selected files."""
        for item in self.file_list.selectedItems():
            path = item.data(Qt.UserRole)
            if path in self.file_paths:
                self.file_paths.remove(path)
            self.file_list.takeItem(self.file_list.row(item))
        
        self._update_status()
    
    def _on_clear_all(self):
        """Clear all files."""
        self.file_list.clear()
        self.file_paths.clear()
        self.results.clear()
        self.results_text.clear()
        self._update_status()
    
    def _update_status(self):
        """Update status and button states."""
        count = len(self.file_paths)
        self.btn_process.setEnabled(count > 0)
        self.status_label.setText(f"{count} image(s) ready to process" if count > 0 else "Add images to process")
    
    def _on_process(self):
        """Start batch processing."""
        if not self.file_paths:
            return
        
        self.logger.info(f"Starting batch processing of {len(self.file_paths)} files...")
        
        # Disable buttons
        self.btn_process.setEnabled(False)
        self.btn_add_files.setEnabled(False)
        self.btn_add_folder.setEnabled(False)
        
        # Setup progress bar
        self.progress_bar.setMaximum(len(self.file_paths))
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        
        # Clear results
        self.results_text.clear()
        self.results.clear()
        
        # Start worker
        self.worker = BatchWorker(self.file_paths)
        self.worker.progress.connect(self._on_worker_progress)
        self.worker.finished.connect(self._on_worker_finished)
        self.worker.start()
    
    def _on_worker_progress(self, index: int, status: str, text: str):
        """Handle worker progress."""
        self.progress_bar.setValue(index + 1)
        
        file_name = Path(self.file_paths[index]).name
        
        # Update list item
        item = self.file_list.item(index)
        if item:
            if status == 'done':
                item.setText(f"✅ {file_name}")
            elif status == 'error':
                item.setText(f"❌ {file_name}")
        
        # Update results text
        if status == 'done':
            self.results_text.append(f"� {file_name}:")
            self.results_text.append(f"   {text}\n")
        else:
            self.results_text.append(f"❌ {file_name}: {text}\n")
        
        self.status_label.setText(f"Processing {index + 1}/{len(self.file_paths)}...")
    
    def _on_worker_finished(self, results: List[BatchItem]):
        """Handle worker completion."""
        self.results = results
        
        # Re-enable buttons
        self.btn_process.setEnabled(True)
        self.btn_add_files.setEnabled(True)
        self.btn_add_folder.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        # Count results
        success_count = sum(1 for r in results if r.status == 'done' and r.detected_text)
        error_count = sum(1 for r in results if r.status == 'error')
        empty_count = sum(1 for r in results if r.status == 'done' and not r.detected_text)
        
        self.status_label.setText(
            f"Complete: {success_count} success, {empty_count} empty, {error_count} errors"
        )
        
        self.btn_export.setEnabled(success_count > 0)
        
        self.logger.success(f"Batch processing complete: {success_count} success, {error_count} errors")
    
    def _on_export(self):
        """Export all results."""
        if not self.results:
            return
        
        format_type = self.export_format.currentText().lower()
        
        # Get output directory
        output_dir = QFileDialog.getExistingDirectory(
            self,
            "Select Output Directory",
            str(self.export_handler.get_output_directory())
        )
        
        if not output_dir:
            return
        
        self.logger.info(f"Exporting batch results to {output_dir}...")
        
        export_count = 0
        
        for result in self.results:
            if result.status == 'done' and result.detected_text:
                base_name = Path(result.file_path).stem
                
                if format_type == 'all formats':
                    # Export all formats
                    for fmt in ['txt', 'csv', 'pdf']:
                        self._export_single(output_dir, base_name, result.detected_text, fmt)
                    export_count += 1
                else:
                    # Export single format
                    self._export_single(output_dir, base_name, result.detected_text, format_type)
                    export_count += 1
        
        QMessageBox.information(
            self,
            "Export Complete",
            f"Exported {export_count} file(s) to:\n{output_dir}"
        )
        
        self.logger.success(f"Exported {export_count} files to {output_dir}")
    
    def _export_single(self, output_dir: str, base_name: str, text: str, fmt: str):
        """Export a single result."""
        try:
            output_path = Path(output_dir) / f"{base_name}.{fmt}"
            
            if fmt == 'txt':
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(text)
            elif fmt == 'csv':
                import csv
                with open(output_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(["Text"])
                    writer.writerow([text])
            elif fmt == 'pdf':
                from fpdf import FPDF
                pdf = FPDF()
                pdf.add_page()
                pdf.set_font('Helvetica', '', 12)
                pdf.multi_cell(0, 10, text)
                pdf.output(str(output_path))
                
        except Exception as e:
            self.logger.error(f"Failed to export {base_name}.{fmt}: {e}")
    
    def closeEvent(self, event):
        """Handle close event."""
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait()
        event.accept()


# ═══════════════════════════════════════════════════════════════
# END OF FILE: braille_reader/src/gui/batch_dialog.py
# ═══════════════════════════════════════════════════════════════