# ═══════════════════════════════════════════════════════════════
# FILE: braille_reader/src/gui/settings_dialog.py
# Braille Reader - Settings Dialog
# Cross-platform compatible (Windows 10 & Raspberry Pi OS)
# ═══════════════════════════════════════════════════════════════

"""
Settings Dialog Module
Provides a dialog for configuring application settings.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTabWidget, QWidget, QGroupBox, QSlider, QSpinBox,
    QCheckBox, QComboBox, QLineEdit, QFileDialog, QMessageBox,
    QFormLayout, QFrame
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from src.utils.logger import get_logger
from src.utils.config import get_config
from src.core.camera_handler import CameraHandler


class SettingsDialog(QDialog):
    """
    Settings dialog for configuring application preferences.
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.logger = get_logger()
        self.config = get_config()
        
        # Store original values for cancel
        self._original_values = self.config.get_all().copy()
        
        self._setup_ui()
        self._load_settings()
        self._connect_signals()
        
        self.logger.info("SettingsDialog initialized")
    
    def _setup_ui(self):
        """Setup the dialog UI."""
        self.setWindowTitle("Settings")
        self.setMinimumSize(500, 450)
        self.resize(550, 500)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        
        # Title
        title_label = QLabel("⚙️ Application Settings")
        title_label.setFont(QFont("Arial", 16, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Tab widget
        self.tab_widget = QTabWidget()
        
        # Speech tab
        speech_tab = self._create_speech_tab()
        self.tab_widget.addTab(speech_tab, "� Speech")
        
        # Camera tab
        camera_tab = self._create_camera_tab()
        self.tab_widget.addTab(camera_tab, "� Camera")
        
        # Export tab
        export_tab = self._create_export_tab()
        self.tab_widget.addTab(export_tab, "� Export")
        
        # Detection tab
        detection_tab = self._create_detection_tab()
        self.tab_widget.addTab(detection_tab, "� Detection")
        
        layout.addWidget(self.tab_widget)
        
        # Separator
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setFrameShadow(QFrame.Sunken)
        layout.addWidget(separator)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.btn_reset = QPushButton("Reset to Defaults")
        self.btn_reset.setStyleSheet("""
            QPushButton { background-color: #FF9800; color: white; border: none; border-radius: 4px; padding: 8px 16px; }
            QPushButton:hover { background-color: #F57C00; }
        """)
        button_layout.addWidget(self.btn_reset)
        
        button_layout.addStretch()
        
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setMinimumWidth(80)
        button_layout.addWidget(self.btn_cancel)
        
        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setMinimumWidth(80)
        self.btn_apply.setStyleSheet("""
            QPushButton { background-color: #2196F3; color: white; border: none; border-radius: 4px; padding: 8px 16px; }
            QPushButton:hover { background-color: #1976D2; }
        """)
        button_layout.addWidget(self.btn_apply)
        
        self.btn_ok = QPushButton("OK")
        self.btn_ok.setMinimumWidth(80)
        self.btn_ok.setStyleSheet("""
            QPushButton { background-color: #4CAF50; color: white; border: none; border-radius: 4px; padding: 8px 16px; }
            QPushButton:hover { background-color: #388E3C; }
        """)
        button_layout.addWidget(self.btn_ok)
        
        layout.addLayout(button_layout)
    
    def _create_speech_tab(self) -> QWidget:
        """Create the speech settings tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Speech rate group
        rate_group = QGroupBox("Speech Rate")
        rate_layout = QVBoxLayout(rate_group)
        
        rate_row = QHBoxLayout()
        rate_row.addWidget(QLabel("Speed:"))
        
        self.speech_rate_slider = QSlider(Qt.Horizontal)
        self.speech_rate_slider.setMinimum(50)
        self.speech_rate_slider.setMaximum(300)
        self.speech_rate_slider.setTickPosition(QSlider.TicksBelow)
        self.speech_rate_slider.setTickInterval(50)
        rate_row.addWidget(self.speech_rate_slider)
        
        self.speech_rate_spinbox = QSpinBox()
        self.speech_rate_spinbox.setMinimum(50)
        self.speech_rate_spinbox.setMaximum(300)
        self.speech_rate_spinbox.setSuffix(" WPM")
        self.speech_rate_spinbox.setMinimumWidth(90)
        rate_row.addWidget(self.speech_rate_spinbox)
        
        rate_layout.addLayout(rate_row)
        
        # Connect slider and spinbox
        self.speech_rate_slider.valueChanged.connect(self.speech_rate_spinbox.setValue)
        self.speech_rate_spinbox.valueChanged.connect(self.speech_rate_slider.setValue)
        
        rate_hint = QLabel("� Lower values = slower speech (good for learning)")
        rate_hint.setStyleSheet("color: #666; font-size: 10px;")
        rate_layout.addWidget(rate_hint)
        
        layout.addWidget(rate_group)
        
        # Speech options group
        options_group = QGroupBox("Speech Options")
        options_layout = QVBoxLayout(options_group)
        
        self.speech_enabled_check = QCheckBox("Enable text-to-speech")
        options_layout.addWidget(self.speech_enabled_check)
        
        layout.addWidget(options_group)
        
        layout.addStretch()
        
        return tab
    
    def _create_camera_tab(self) -> QWidget:
        """Create the camera settings tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Camera selection group
        camera_group = QGroupBox("Camera Selection")
        camera_layout = QFormLayout(camera_group)
        
        self.camera_combo = QComboBox()
        self.camera_combo.addItem("Camera 0 (Default)", 0)
        self.camera_combo.addItem("Camera 1", 1)
        self.camera_combo.addItem("Camera 2", 2)
        camera_layout.addRow("Camera Device:", self.camera_combo)
        
        # Scan for cameras button
        self.btn_scan_cameras = QPushButton("� Scan for Cameras")
        self.btn_scan_cameras.clicked.connect(self._scan_cameras)
        camera_layout.addRow("", self.btn_scan_cameras)
        
        layout.addWidget(camera_group)
        
        # Resolution group
        resolution_group = QGroupBox("Resolution")
        resolution_layout = QFormLayout(resolution_group)
        
        self.resolution_combo = QComboBox()
        self.resolution_combo.addItem("640 x 480 (VGA)", (640, 480))
        self.resolution_combo.addItem("800 x 600 (SVGA)", (800, 600))
        self.resolution_combo.addItem("1280 x 720 (HD)", (1280, 720))
        self.resolution_combo.addItem("1920 x 1080 (Full HD)", (1920, 1080))
        resolution_layout.addRow("Resolution:", self.resolution_combo)
        
        self.fps_spinbox = QSpinBox()
        self.fps_spinbox.setMinimum(10)
        self.fps_spinbox.setMaximum(60)
        self.fps_spinbox.setSuffix(" FPS")
        resolution_layout.addRow("Frame Rate:", self.fps_spinbox)
        
        layout.addWidget(resolution_group)
        
        layout.addStretch()
        
        return tab
    
    def _create_export_tab(self) -> QWidget:
        """Create the export settings tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Output directory group
        output_group = QGroupBox("Output Directory")
        output_layout = QVBoxLayout(output_group)
        
        dir_row = QHBoxLayout()
        self.output_dir_edit = QLineEdit()
        self.output_dir_edit.setReadOnly(True)
        dir_row.addWidget(self.output_dir_edit)
        
        self.btn_browse_output = QPushButton("Browse...")
        self.btn_browse_output.clicked.connect(self._browse_output_dir)
        dir_row.addWidget(self.btn_browse_output)
        
        output_layout.addLayout(dir_row)
        
        layout.addWidget(output_group)
        
        # Export options group
        options_group = QGroupBox("Export Options")
        options_layout = QVBoxLayout(options_group)
        
        self.timestamp_check = QCheckBox("Include timestamp in filename")
        options_layout.addWidget(self.timestamp_check)
        
        format_row = QHBoxLayout()
        format_row.addWidget(QLabel("Default format:"))
        self.default_format_combo = QComboBox()
        self.default_format_combo.addItem("TXT", "txt")
        self.default_format_combo.addItem("PDF", "pdf")
        self.default_format_combo.addItem("CSV", "csv")
        format_row.addWidget(self.default_format_combo)
        format_row.addStretch()
        options_layout.addLayout(format_row)
        
        layout.addWidget(options_group)
        
        layout.addStretch()
        
        return tab
    
    def _create_detection_tab(self) -> QWidget:
        """Create the detection settings tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Image processing group
        processing_group = QGroupBox("Image Processing")
        processing_layout = QVBoxLayout(processing_group)
        
        self.auto_crop_check = QCheckBox("Enable auto-crop detection")
        processing_layout.addWidget(self.auto_crop_check)
        
        self.contrast_check = QCheckBox("Enable contrast enhancement")
        processing_layout.addWidget(self.contrast_check)
        
        self.noise_reduction_check = QCheckBox("Enable noise reduction")
        processing_layout.addWidget(self.noise_reduction_check)
        
        layout.addWidget(processing_group)
        
        # Detection info
        info_group = QGroupBox("Detection Information")
        info_layout = QVBoxLayout(info_group)
        
        info_text = QLabel(
            "The Braille decoder automatically detects:\n"
            "• Standard Grade 1 Braille (letters a-z)\n"
            "• Numbers (with number indicator)\n"
            "• Common punctuation marks\n"
            "• Both printed and embossed Braille"
        )
        info_text.setStyleSheet("color: #555;")
        info_layout.addWidget(info_text)
        
        layout.addWidget(info_group)
        
        layout.addStretch()
        
        return tab
    
    def _connect_signals(self):
        """Connect dialog signals."""
        self.btn_ok.clicked.connect(self._on_ok)
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_cancel.clicked.connect(self._on_cancel)
        self.btn_reset.clicked.connect(self._on_reset)
    
    def _load_settings(self):
        """Load current settings into UI."""
        # Speech settings
        self.speech_rate_slider.setValue(self.config.get("speech_rate", 150))
        self.speech_rate_spinbox.setValue(self.config.get("speech_rate", 150))
        self.speech_enabled_check.setChecked(self.config.get("speech_enabled", True))
        
        # Camera settings
        camera_index = self.config.get("camera_index", 0)
        index = self.camera_combo.findData(camera_index)
        if index >= 0:
            self.camera_combo.setCurrentIndex(index)
        
        width = self.config.get("camera_resolution_width", 640)
        height = self.config.get("camera_resolution_height", 480)
        for i in range(self.resolution_combo.count()):
            data = self.resolution_combo.itemData(i)
            if data == (width, height):
                self.resolution_combo.setCurrentIndex(i)
                break
        
        self.fps_spinbox.setValue(self.config.get("camera_fps", 30))
        
        # Export settings
        self.output_dir_edit.setText(str(self.config.get_output_directory()))
        self.timestamp_check.setChecked(self.config.get("include_timestamp_in_filename", True))
        
        default_format = self.config.get("default_export_format", "txt")
        index = self.default_format_combo.findData(default_format)
        if index >= 0:
            self.default_format_combo.setCurrentIndex(index)
        
        # Detection settings
        self.auto_crop_check.setChecked(self.config.get("auto_crop_enabled", True))
        self.contrast_check.setChecked(self.config.get("contrast_enhancement", True))
        self.noise_reduction_check.setChecked(self.config.get("noise_reduction", True))
    
    def _save_settings(self):
        """Save settings from UI to config."""
        # Speech settings
        self.config.set("speech_rate", self.speech_rate_spinbox.value(), save=False)
        self.config.set("speech_enabled", self.speech_enabled_check.isChecked(), save=False)
        
        # Camera settings
        self.config.set("camera_index", self.camera_combo.currentData(), save=False)
        
        resolution = self.resolution_combo.currentData()
        if resolution:
            self.config.set("camera_resolution_width", resolution[0], save=False)
            self.config.set("camera_resolution_height", resolution[1], save=False)
        
        self.config.set("camera_fps", self.fps_spinbox.value(), save=False)
        
        # Export settings
        self.config.set("include_timestamp_in_filename", self.timestamp_check.isChecked(), save=False)
        self.config.set("default_export_format", self.default_format_combo.currentData(), save=False)
        
        # Detection settings
        self.config.set("auto_crop_enabled", self.auto_crop_check.isChecked(), save=False)
        self.config.set("contrast_enhancement", self.contrast_check.isChecked(), save=False)
        self.config.set("noise_reduction", self.noise_reduction_check.isChecked(), save=False)
        
        # Save all at once
        self.config._save_config()
        
        self.logger.info("Settings saved")
    
    def _scan_cameras(self):
        """Scan for available cameras."""
        self.logger.info("Scanning for cameras...")
        self.btn_scan_cameras.setEnabled(False)
        self.btn_scan_cameras.setText("Scanning...")
        
        # Scan cameras
        available = CameraHandler.list_available_cameras(max_cameras=5)
        
        # Update combo box
        self.camera_combo.clear()
        
        if available:
            for cam_id in available:
                self.camera_combo.addItem(f"Camera {cam_id}", cam_id)
            self.logger.info(f"Found {len(available)} camera(s)")
        else:
            self.camera_combo.addItem("No cameras found", -1)
            self.logger.warning("No cameras found")
        
        self.btn_scan_cameras.setEnabled(True)
        self.btn_scan_cameras.setText("� Scan for Cameras")
    
    def _browse_output_dir(self):
        """Browse for output directory."""
        current_dir = self.output_dir_edit.text()
        
        new_dir = QFileDialog.getExistingDirectory(
            self,
            "Select Output Directory",
            current_dir
        )
        
        if new_dir:
            self.output_dir_edit.setText(new_dir)
            self.config.set("export_directory", new_dir)
    
    def _on_ok(self):
        """Handle OK button."""
        self._save_settings()
        self.accept()
    
    def _on_apply(self):
        """Handle Apply button."""
        self._save_settings()
        QMessageBox.information(self, "Settings", "Settings applied successfully.")
    
    def _on_cancel(self):
        """Handle Cancel button."""
        # Restore original values
        for key, value in self._original_values.items():
            self.config.config_data[key] = value
        self.reject()
    
    def _on_reset(self):
        """Handle Reset button."""
        reply = QMessageBox.question(
            self,
            "Reset Settings",
            "Are you sure you want to reset all settings to defaults?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.config.reset_to_defaults()
            self._load_settings()
            self.logger.info("Settings reset to defaults")


def test_settings_dialog():
    """Test the settings dialog."""
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    dialog = SettingsDialog()
    result = dialog.exec_()
    
    if result == QDialog.Accepted:
        print("Settings accepted")
    else:
        print("Settings cancelled")
    
    sys.exit(0)


if __name__ == "__main__":
    test_settings_dialog()

# ═══════════════════════════════════════════════════════════════
# END OF FILE: braille_reader/src/gui/settings_dialog.py
# ═══════════════════════════════════════════════════════════════