# ═══════════════════════════════════════════════════════════════
# FILE: braille_reader/src/gui/main_window.py
# Braille Reader - Main GUI Window (RESPONSIVE & DYNAMIC)
# Cross-platform compatible (Windows 10 & Raspberry Pi OS)
# ═══════════════════════════════════════════════════════════════

"""
Main Window Module - FULLY RESPONSIVE VERSION
Features:
- Dynamic UI that adapts to screen resolution
- No overlapping or cramped elements at any size
- DETECT BRAILLE button on RIGHT panel (top of RHS)
- Working Dark/Light theme toggle
- Animated, visually appealing About/Info dialog (shows once on first boot)
- Visually appealing Help guide
- Test runner that finds test_all.py relative to project
- Zoom controls with scroll bars
- White background for image preview
- Fit-to-height default zoom
- No emojis (text labels only)
- No glitchy lines on images
"""

import sys
import os
import json
import subprocess
from pathlib import Path
from typing import Optional, List, Dict, Any
import numpy as np

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QStatusBar, QMenuBar,
    QMenu, QAction, QMessageBox, QSplitter, QTextEdit,
    QGroupBox, QSlider, QSpinBox, QApplication, QFileDialog,
    QProgressBar, QGridLayout, QScrollArea, QSizePolicy,
    QSpacerItem, QDialog, QCheckBox, QToolButton, QGraphicsOpacityEffect
)
from PyQt5.QtCore import (
    Qt, QSize, QThread, pyqtSignal, QTimer, QRectF, 
    QProcess, QPropertyAnimation, QEasingCurve, QSequentialAnimationGroup,
    QParallelAnimationGroup, QPoint, QAbstractAnimation
)
from PyQt5.QtGui import (
    QFont, QIcon, QPalette, QColor, QDesktopServices, 
    QPixmap, QImage, QPainter, QWheelEvent, QLinearGradient,
    QBrush, QPen
)
from PyQt5.QtCore import QUrl

from src.utils.logger import get_logger
from src.utils.config import get_config
from src.utils.export_handler import get_export_handler
from src.gui.camera_widget import ImageDisplayWidget
from src.gui.speech_worker import SpeechController
from src.gui.batch_dialog import BatchDialog
from src.gui.settings_dialog import SettingsDialog
from src.core.image_processor import ImageProcessor
from src.core.braille_decoder import BrailleDecoder, BrailleDetectionResult, DecoderStats
from src.core.camera_handler import CameraHandler


# ═══════════════════════════════════════════════════════════════
# HELPER: Get project root directory
# ═══════════════════════════════════════════════════════════════

def get_project_root() -> Path:
    """Get the project root directory (where test_all.py is located)."""
    # This file is in: braille_reader/src/gui/main_window.py
    # Project root is: braille_reader/
    return Path(__file__).resolve().parent.parent.parent


def get_first_run_flag_path() -> Path:
    """Get path to the first run flag file."""
    return get_project_root() / ".first_run_complete"


def is_first_run() -> bool:
    """Check if this is the first run of the application."""
    return not get_first_run_flag_path().exists()


def mark_first_run_complete():
    """Mark that first run is complete."""
    try:
        get_first_run_flag_path().touch()
    except Exception:
        pass


# ═══════════════════════════════════════════════════════════════
# THEME DEFINITIONS
# ═══════════════════════════════════════════════════════════════

class ThemeColors:
    """Color schemes for dark and light themes."""
    
    DARK = {
        'window_bg': '#1a1a2e',
        'panel_bg': '#16213e',
        'card_bg': '#1e2a3a',
        'border': '#2a3a4a',
        'border_light': '#3a4a5a',
        'text_primary': '#ffffff',
        'text_secondary': '#cccccc',
        'text_muted': '#888888',
        'accent': '#4fc3f7',
        'accent_green': '#4CAF50',
        'accent_red': '#f44336',
        'accent_blue': '#2196F3',
        'accent_orange': '#FF9800',
        'accent_purple': '#9C27B0',
        'accent_gold': '#ffd700',
        'input_bg': '#0a0a1a',
        'button_bg': '#3a4a5a',
        'button_hover': '#4a5a6a',
        'scrollbar_bg': '#1a1a2e',
        'scrollbar_handle': '#4a5a6a',
        'status_bar_bg': '#0f1525',
        'menu_bg': '#16213e',
        'menu_hover': '#1f4068',
    }
    
    LIGHT = {
        'window_bg': '#f0f2f5',
        'panel_bg': '#ffffff',
        'card_bg': '#f8f9fa',
        'border': '#e0e0e0',
        'border_light': '#d0d0d0',
        'text_primary': '#212121',
        'text_secondary': '#555555',
        'text_muted': '#888888',
        'accent': '#1976D2',
        'accent_green': '#388E3C',
        'accent_red': '#D32F2F',
        'accent_blue': '#1976D2',
        'accent_orange': '#F57C00',
        'accent_purple': '#7B1FA2',
        'accent_gold': '#FFA000',
        'input_bg': '#ffffff',
        'button_bg': '#e3e3e3',
        'button_hover': '#d5d5d5',
        'scrollbar_bg': '#f0f0f0',
        'scrollbar_handle': '#c0c0c0',
        'status_bar_bg': '#e8e8e8',
        'menu_bg': '#ffffff',
        'menu_hover': '#e3f2fd',
    }


# ═══════════════════════════════════════════════════════════════
# ANIMATED INFO DIALOG (Shows once on first boot)
# ═══════════════════════════════════════════════════════════════

class AnimatedInfoDialog(QDialog):
    """
    Animated, visually appealing Info/About dialog.
    Shows GitHub profile and contribution streak.
    Features smooth fade-in animations.
    """
    
    def __init__(self, parent=None, auto_close_seconds: int = 0):
        super().__init__(parent)
        self.setWindowTitle("Welcome to Braille Reader")
        self.setModal(True)
        
        # Calculate size based on screen
        screen = QApplication.primaryScreen()
        if screen:
            screen_size = screen.availableGeometry()
            width = min(550, int(screen_size.width() * 0.4))
            height = min(700, int(screen_size.height() * 0.75))
        else:
            width = 500
            height = 650
        
        self.setFixedSize(width, height)
        self.auto_close_seconds = auto_close_seconds
        
        # Set up UI
        self._setup_ui()
        
        # Start animations after dialog is shown
        QTimer.singleShot(100, self._start_animations)
        
        # Auto close timer if specified
        if auto_close_seconds > 0:
            QTimer.singleShot(auto_close_seconds * 1000, self.accept)
    
    def _setup_ui(self):
        """Set up the dialog UI."""
        # Main gradient background
        self.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #1a1a2e, stop:0.5 #16213e, stop:1 #0f0f1a);
                border-radius: 15px;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)
        
        # ═══════════════════════════════════════════════════════
        # App Icon / Logo Area
        # ═══════════════════════════════════════════════════════
        self.logo_label = QLabel("BRAILLE READER")
        self.logo_label.setAlignment(Qt.AlignCenter)
        self.logo_label.setFont(QFont("Arial", 24, QFont.Bold))
        self.logo_label.setStyleSheet("""
            color: #4fc3f7;
            background: transparent;
            padding: 10px;
        """)
        layout.addWidget(self.logo_label)
        
        # Subtitle
        self.subtitle_label = QLabel("Decode Braille from Images")
        self.subtitle_label.setAlignment(Qt.AlignCenter)
        self.subtitle_label.setFont(QFont("Arial", 12))
        self.subtitle_label.setStyleSheet("color: #aaa; background: transparent;")
        layout.addWidget(self.subtitle_label)
        
        # Version
        self.version_label = QLabel("Version 1.0.0")
        self.version_label.setAlignment(Qt.AlignCenter)
        self.version_label.setStyleSheet("color: #666; font-size: 10px; background: transparent;")
        layout.addWidget(self.version_label)
        
        layout.addSpacing(10)
        
        # ═══════════════════════════════════════════════════════
        # Separator with glow effect
        # ═══════════════════════════════════════════════════════
        separator = QFrame()
        separator.setFixedHeight(2)
        separator.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 transparent, stop:0.2 #4fc3f7, stop:0.8 #4fc3f7, stop:1 transparent);
        """)
        layout.addWidget(separator)
        
        layout.addSpacing(10)
        
        # ═══════════════════════════════════════════════════════
        # Developer Section
        # ═══════════════════════════════════════════════════════
        dev_title = QLabel("Developer")
        dev_title.setAlignment(Qt.AlignCenter)
        dev_title.setFont(QFont("Arial", 14, QFont.Bold))
        dev_title.setStyleSheet("color: #ce93d8; background: transparent;")
        layout.addWidget(dev_title)
        
        # GitHub profile card
        self.profile_card = QFrame()
        self.profile_card.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2a3a4a, stop:1 #1e2a3a);
                border: 1px solid #3a4a5a;
                border-radius: 12px;
                padding: 15px;
            }
        """)
        profile_layout = QVBoxLayout(self.profile_card)
        profile_layout.setSpacing(10)
        
        # Profile picture
        self.profile_pic = QLabel()
        self.profile_pic.setFixedSize(80, 80)
        self.profile_pic.setAlignment(Qt.AlignCenter)
        self.profile_pic.setStyleSheet("""
            QLabel {
                background-color: #3a4a5a;
                border: 3px solid #4fc3f7;
                border-radius: 40px;
            }
        """)
        self.profile_pic.setText("IMG")
        
        # Try to load profile image
        profile_path = get_project_root() / "src" / "resources" / "icons" / "github_profile.png"
        if profile_path.exists():
            pixmap = QPixmap(str(profile_path))
            if not pixmap.isNull():
                # Scale and make circular
                scaled = pixmap.scaled(80, 80, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                self.profile_pic.setPixmap(scaled)
                self.profile_pic.setText("")
                self.profile_pic.setScaledContents(True)
        
        profile_layout.addWidget(self.profile_pic, alignment=Qt.AlignCenter)
        
        # GitHub username - EDIT THIS LINE WITH YOUR USERNAME
        self.github_username = "AnuraagSun"  # <-- CHANGE THIS
        self.github_url = f"https://github.com/{self.github_username}"  # <-- URL auto-generated
        
        username_label = QLabel(f"@{self.github_username}")
        username_label.setAlignment(Qt.AlignCenter)
        username_label.setFont(QFont("Arial", 12, QFont.Bold))
        username_label.setStyleSheet("color: #fff; background: transparent;")
        profile_layout.addWidget(username_label)
        
        # GitHub button
        github_btn = QPushButton("View GitHub Profile")
        github_btn.setCursor(Qt.PointingHandCursor)
        github_btn.setStyleSheet("""
            QPushButton {
                background-color: #238636;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #2ea043;
            }
            QPushButton:pressed {
                background-color: #1a7f37;
            }
        """)
        github_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(self.github_url)))
        profile_layout.addWidget(github_btn, alignment=Qt.AlignCenter)
        
        layout.addWidget(self.profile_card)
        
        # ═══════════════════════════════════════════════════════
        # GitHub Streak Section
        # ═══════════════════════════════════════════════════════
        streak_title = QLabel("Contribution Streak")
        streak_title.setAlignment(Qt.AlignCenter)
        streak_title.setFont(QFont("Arial", 11, QFont.Bold))
        streak_title.setStyleSheet("color: #81c784; background: transparent;")
        layout.addWidget(streak_title)
        
        # Streak image container
        self.streak_container = QFrame()
        self.streak_container.setStyleSheet("""
            QFrame {
                background-color: #0d1117;
                border: 1px solid #30363d;
                border-radius: 8px;
            }
        """)
        self.streak_container.setMinimumHeight(120)
        streak_layout = QVBoxLayout(self.streak_container)
        streak_layout.setContentsMargins(5, 5, 5, 5)
        
        self.streak_image = QLabel()
        self.streak_image.setAlignment(Qt.AlignCenter)
        self.streak_image.setStyleSheet("background: transparent;")
        
        # Try to load streak image
        streak_path = get_project_root() / "src" / "resources" / "icons" / "github_streak.png"
        if streak_path.exists():
            pixmap = QPixmap(str(streak_path))
            if not pixmap.isNull():
                # Scale to fit container width while maintaining aspect ratio
                max_width = self.width() - 80
                if pixmap.width() > max_width:
                    scaled = pixmap.scaledToWidth(max_width, Qt.SmoothTransformation)
                else:
                    scaled = pixmap
                self.streak_image.setPixmap(scaled)
            else:
                self.streak_image.setText("Streak image not found")
                self.streak_image.setStyleSheet("color: #666; font-style: italic; background: transparent;")
        else:
            self.streak_image.setText("Place github_streak.png in\nsrc/resources/icons/")
            self.streak_image.setStyleSheet("color: #666; font-style: italic; background: transparent;")
        
        streak_layout.addWidget(self.streak_image)
        layout.addWidget(self.streak_container)
        
        layout.addStretch()
        
        # ═══════════════════════════════════════════════════════
        # Close Button
        # ═══════════════════════════════════════════════════════
        self.close_btn = QPushButton("Get Started")
        self.close_btn.setMinimumHeight(45)
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.setFont(QFont("Arial", 13, QFont.Bold))
        self.close_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #E91E63, stop:1 #9C27B0);
                color: white;
                border: none;
                border-radius: 10px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #C2185B, stop:1 #7B1FA2);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #AD1457, stop:1 #6A1B9A);
            }
        """)
        self.close_btn.clicked.connect(self.accept)
        layout.addWidget(self.close_btn)
        
        # Set up opacity effects for animation
        self._setup_opacity_effects()
    
    def _setup_opacity_effects(self):
        """Set up opacity effects for widgets to animate."""
        self.effects = []
        
        widgets_to_animate = [
            self.logo_label,
            self.subtitle_label,
            self.version_label,
            self.profile_card,
            self.streak_container,
            self.close_btn
        ]
        
        for widget in widgets_to_animate:
            effect = QGraphicsOpacityEffect(widget)
            effect.setOpacity(0.0)
            widget.setGraphicsEffect(effect)
            self.effects.append(effect)
    
    def _start_animations(self):
        """Start fade-in animations for all elements."""
        self.animation_group = QSequentialAnimationGroup(self)
        
        for i, effect in enumerate(self.effects):
            anim = QPropertyAnimation(effect, b"opacity")
            anim.setDuration(300)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.OutCubic)
            self.animation_group.addAnimation(anim)
        
        self.animation_group.start()


# ═══════════════════════════════════════════════════════════════
# VISUALLY APPEALING HELP GUIDE DIALOG
# ═══════════════════════════════════════════════════════════════

class HelpGuideDialog(QDialog):
    """Visually appealing help guide dialog with step cards."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("How to Use Braille Reader")
        
        # Dynamic sizing
        screen = QApplication.primaryScreen()
        if screen:
            screen_size = screen.availableGeometry()
            width = min(650, int(screen_size.width() * 0.5))
            height = min(600, int(screen_size.height() * 0.7))
        else:
            width = 600
            height = 550
        
        self.setMinimumSize(width, height)
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Set up the help dialog UI."""
        self.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1976D2, stop:0.3 #1565C0, stop:1 #0D47A1);
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)
        
        # Header
        header = QLabel("Quick Start Guide")
        header.setAlignment(Qt.AlignCenter)
        header.setFont(QFont("Arial", 20, QFont.Bold))
        header.setStyleSheet("color: white; background: transparent;")
        layout.addWidget(header)
        
        subtitle = QLabel("Learn how to use Braille Reader in 5 simple steps")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color: rgba(255,255,255,0.8); background: transparent; font-size: 12px;")
        layout.addWidget(subtitle)
        
        layout.addSpacing(10)
        
        # Scroll area for steps
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("""
            QScrollArea {
                background: transparent;
                border: none;
            }
            QScrollBar:vertical {
                background: rgba(255,255,255,0.1);
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: rgba(255,255,255,0.3);
                border-radius: 4px;
                min-height: 30px;
            }
            QScrollBar::handle:vertical:hover {
                background: rgba(255,255,255,0.5);
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
        content = QWidget()
        content.setStyleSheet("background: transparent;")
        content_layout = QVBoxLayout(content)
        content_layout.setSpacing(12)
        
        # Step cards with icons
        steps = [
            ("1", "Load an Image", 
             "Click 'Load Image' button or go to File > Open Image.\n"
             "Alternatively, use the camera to capture a photo.", 
             "#4CAF50"),
            
            ("2", "Detect Braille", 
             "Click the 'DETECT BRAILLE' button at the top of the panel.\n"
             "The app will analyze and decode all Braille cells.", 
             "#FF9800"),
            
            ("3", "View Results", 
             "Decoded text appears in the 'Detected Text' box.\n"
             "Statistics show dots, cells, and words found.", 
             "#2196F3"),
            
            ("4", "Listen to Text", 
             "Click 'Speak' to hear the decoded text read aloud.\n"
             "Adjust the speech speed with the slider.", 
             "#9C27B0"),
            
            ("5", "Export Results", 
             "Save your results as TXT, PDF, or CSV format.\n"
             "Use the export buttons or File > Export menu.", 
             "#E91E63"),
        ]
        
        for num, title, desc, color in steps:
            card = self._create_step_card(num, title, desc, color)
            content_layout.addWidget(card)
        
        content_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll, stretch=1)
        
        # Tips section
        tips_frame = QFrame()
        tips_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(255, 255, 255, 0.15);
                border-radius: 10px;
                padding: 10px;
            }
        """)
        tips_layout = QVBoxLayout(tips_frame)
        tips_layout.setSpacing(5)
        
        tips_title = QLabel("Pro Tips")
        tips_title.setFont(QFont("Arial", 11, QFont.Bold))
        tips_title.setStyleSheet("color: #ffd700; background: transparent;")
        tips_layout.addWidget(tips_title)
        
        tips = [
            "Use Ctrl+Mouse Wheel to zoom in/out on images",
            "For best results, use clear images with good contrast",
            "Toggle dark/light theme with the theme button",
        ]
        
        for tip in tips:
            tip_label = QLabel(f"  * {tip}")
            tip_label.setStyleSheet("color: rgba(255,255,255,0.9); background: transparent; font-size: 11px;")
            tip_label.setWordWrap(True)
            tips_layout.addWidget(tip_label)
        
        layout.addWidget(tips_frame)
        
        # Close button
        close_btn = QPushButton("Got it!")
        close_btn.setMinimumHeight(45)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setFont(QFont("Arial", 13, QFont.Bold))
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: white;
                color: #1976D2;
                border: none;
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: #f5f5f5;
            }
            QPushButton:pressed {
                background-color: #e0e0e0;
            }
        """)
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
    
    def _create_step_card(self, number: str, title: str, description: str, color: str) -> QFrame:
        """Create a styled step card."""
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: rgba(255, 255, 255, 0.95);
                border-radius: 10px;
                border-left: 5px solid {color};
            }}
        """)
        
        card_layout = QHBoxLayout(card)
        card_layout.setContentsMargins(15, 12, 15, 12)
        card_layout.setSpacing(12)
        
        # Number circle
        num_label = QLabel(number)
        num_label.setFixedSize(36, 36)
        num_label.setAlignment(Qt.AlignCenter)
        num_label.setFont(QFont("Arial", 14, QFont.Bold))
        num_label.setStyleSheet(f"""
            QLabel {{
                background-color: {color};
                color: white;
                border-radius: 18px;
            }}
        """)
        card_layout.addWidget(num_label)
        
        # Text content
        text_widget = QWidget()
        text_widget.setStyleSheet("background: transparent;")
        text_layout = QVBoxLayout(text_widget)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(3)
        
        title_label = QLabel(title)
        title_label.setFont(QFont("Arial", 12, QFont.Bold))
        title_label.setStyleSheet(f"color: {color}; background: transparent;")
        text_layout.addWidget(title_label)
        
        desc_label = QLabel(description)
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("color: #555; background: transparent; font-size: 11px;")
        text_layout.addWidget(desc_label)
        
        card_layout.addWidget(text_widget, stretch=1)
        
        return card
# ═══════════════════════════════════════════════════════════════
# TEST RUNNER DIALOG
# ═══════════════════════════════════════════════════════════════

class TestRunnerDialog(QDialog):
    """Dialog to run test_all.py and show results."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Test Runner")
        
        # Dynamic sizing
        screen = QApplication.primaryScreen()
        if screen:
            screen_size = screen.availableGeometry()
            width = min(750, int(screen_size.width() * 0.55))
            height = min(550, int(screen_size.height() * 0.6))
        else:
            width = 700
            height = 500
        
        self.setMinimumSize(width, height)
        
        self.process = None
        self._setup_ui()
    
    def _setup_ui(self):
        """Set up the test runner UI."""
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e2e;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)
        
        # Header
        header_layout = QHBoxLayout()
        
        title = QLabel("Test Runner")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        title.setStyleSheet("color: #4fc3f7;")
        header_layout.addWidget(title)
        
        header_layout.addStretch()
        
        # Status indicator
        self.status_label = QLabel("[Ready]")
        self.status_label.setStyleSheet("color: #81c784; font-weight: bold;")
        header_layout.addWidget(self.status_label)
        
        layout.addLayout(header_layout)
        
        # Test file info
        test_file_path = get_project_root() / "test_all.py"
        path_label = QLabel(f"Test file: {test_file_path}")
        path_label.setStyleSheet("color: #888; font-size: 10px;")
        path_label.setWordWrap(True)
        layout.addWidget(path_label)
        
        # Output area
        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.output_text.setFont(QFont("Consolas", 10))
        self.output_text.setStyleSheet("""
            QTextEdit {
                background-color: #0d1117;
                color: #c9d1d9;
                border: 1px solid #30363d;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        self.output_text.setPlaceholderText("Test output will appear here...")
        layout.addWidget(self.output_text, stretch=1)
        
        # Button row
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        
        self.run_btn = QPushButton("[>] Run Tests")
        self.run_btn.setMinimumHeight(40)
        self.run_btn.setCursor(Qt.PointingHandCursor)
        self.run_btn.setStyleSheet("""
            QPushButton {
                background-color: #238636;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
                padding: 10px 25px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #2ea043;
            }
            QPushButton:disabled {
                background-color: #484f58;
                color: #8b949e;
            }
        """)
        self.run_btn.clicked.connect(self.run_tests)
        btn_layout.addWidget(self.run_btn)
        
        self.stop_btn = QPushButton("[X] Stop")
        self.stop_btn.setMinimumHeight(40)
        self.stop_btn.setEnabled(False)
        self.stop_btn.setCursor(Qt.PointingHandCursor)
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #da3633;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
                padding: 10px 25px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #f85149;
            }
            QPushButton:disabled {
                background-color: #484f58;
                color: #8b949e;
            }
        """)
        self.stop_btn.clicked.connect(self.stop_tests)
        btn_layout.addWidget(self.stop_btn)
        
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.setMinimumHeight(40)
        self.clear_btn.setCursor(Qt.PointingHandCursor)
        self.clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #30363d;
                color: #c9d1d9;
                border: none;
                border-radius: 8px;
                font-weight: bold;
                padding: 10px 25px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #484f58;
            }
        """)
        self.clear_btn.clicked.connect(lambda: self.output_text.clear())
        btn_layout.addWidget(self.clear_btn)
        
        btn_layout.addStretch()
        
        close_btn = QPushButton("Close")
        close_btn.setMinimumHeight(40)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #6e7681;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
                padding: 10px 25px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #8b949e;
            }
        """)
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)
        
        layout.addLayout(btn_layout)
    
    def run_tests(self):
        """Run the test_all.py script."""
        self.output_text.clear()
        
        # Find test_all.py relative to project root
        project_root = get_project_root()
        test_file = project_root / "test_all.py"
        
        self.output_text.append(f"Project root: {project_root}")
        self.output_text.append(f"Looking for: {test_file}")
        self.output_text.append("=" * 60 + "\n")
        
        if not test_file.exists():
            self.output_text.append(f"[ERROR] test_all.py not found!")
            self.output_text.append(f"\nExpected location:\n{test_file}")
            self.output_text.append(f"\nPlease ensure test_all.py exists in the braille_reader folder.")
            self.status_label.setText("[Error]")
            self.status_label.setStyleSheet("color: #f85149; font-weight: bold;")
            return
        
        self.output_text.append("[INFO] Starting tests...\n")
        
        self.run_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.status_label.setText("[Running...]")
        self.status_label.setStyleSheet("color: #f0883e; font-weight: bold;")
        
        # Run using QProcess
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(project_root))
        self.process.readyReadStandardOutput.connect(self.handle_stdout)
        self.process.readyReadStandardError.connect(self.handle_stderr)
        self.process.finished.connect(self.process_finished)
        
        # Use the same python executable that's running this script
        python_exe = sys.executable
        self.process.start(python_exe, [str(test_file)])
    
    def handle_stdout(self):
        """Handle standard output from process."""
        if self.process:
            data = self.process.readAllStandardOutput()
            text = bytes(data).decode('utf-8', errors='replace')
            self.output_text.append(text.rstrip())
    
    def handle_stderr(self):
        """Handle standard error from process."""
        if self.process:
            data = self.process.readAllStandardError()
            text = bytes(data).decode('utf-8', errors='replace')
            # Color errors red
            self.output_text.append(f'<span style="color: #f85149;">{text.rstrip()}</span>')
    
    def process_finished(self, exit_code, exit_status):
        """Handle process completion."""
        self.output_text.append("\n" + "=" * 60)
        
        if exit_code == 0:
            self.output_text.append("[SUCCESS] All tests completed successfully!")
            self.status_label.setText("[Passed]")
            self.status_label.setStyleSheet("color: #3fb950; font-weight: bold;")
        else:
            self.output_text.append(f"[FINISHED] Tests completed with exit code: {exit_code}")
            self.status_label.setText("[Failed]")
            self.status_label.setStyleSheet("color: #f85149; font-weight: bold;")
        
        self.run_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.process = None
    
    def stop_tests(self):
        """Stop running tests."""
        if self.process:
            self.process.kill()
            self.output_text.append("\n[STOPPED] Tests stopped by user.")
            self.status_label.setText("[Stopped]")
            self.status_label.setStyleSheet("color: #f0883e; font-weight: bold;")
    
    def closeEvent(self, event):
        """Handle dialog close."""
        if self.process:
            self.process.kill()
            self.process.waitForFinished(1000)
        event.accept()


# ═══════════════════════════════════════════════════════════════
# ZOOMABLE IMAGE WIDGET WITH SCROLL BARS
# ═══════════════════════════════════════════════════════════════

class ZoomableImageWidget(QScrollArea):
    """
    A scrollable, zoomable image display widget.
    Features:
    - Zoom in/out with buttons or mouse wheel
    - Horizontal and vertical scroll bars
    - White background
    - Fit-to-height default zoom for horizontal images
    - No glitchy lines (proper image scaling)
    """
    
    # Zoom level constants
    MIN_ZOOM = 0.1  # 10%
    MAX_ZOOM = 5.0  # 500%
    ZOOM_STEP = 0.1  # 10% per step
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Current state
        self._current_image: Optional[np.ndarray] = None
        self._current_pixmap: Optional[QPixmap] = None
        self._zoom_level: float = 1.0
        self._is_camera_active: bool = False
        self._camera_handler: Optional[CameraHandler] = None
        self._camera_timer: Optional[QTimer] = None
        
        # Setup scroll area
        self.setWidgetResizable(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setAlignment(Qt.AlignCenter)
        
        # White background with styled scrollbars
        self.setStyleSheet("""
            QScrollArea {
                background-color: #FFFFFF;
                border: 2px solid #cccccc;
                border-radius: 8px;
            }
            QScrollBar:horizontal {
                background: #f0f0f0;
                height: 12px;
                border-radius: 6px;
                margin: 2px;
            }
            QScrollBar::handle:horizontal {
                background: #888888;
                border-radius: 5px;
                min-width: 30px;
            }
            QScrollBar::handle:horizontal:hover {
                background: #666666;
            }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                width: 0px;
            }
            QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
                background: transparent;
            }
            QScrollBar:vertical {
                background: #f0f0f0;
                width: 12px;
                border-radius: 6px;
                margin: 2px;
            }
            QScrollBar::handle:vertical {
                background: #888888;
                border-radius: 5px;
                min-height: 30px;
            }
            QScrollBar::handle:vertical:hover {
                background: #666666;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """)
        
        # Image label inside scroll area
        self._image_label = QLabel()
        self._image_label.setAlignment(Qt.AlignCenter)
        self._image_label.setStyleSheet("background-color: #FFFFFF;")
        self._image_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        
        # Set placeholder
        self._image_label.setText("No image loaded")
        self._image_label.setStyleSheet("""
            QLabel {
                background-color: #FFFFFF;
                color: #888888;
                font-size: 14px;
                font-style: italic;
            }
        """)
        
        self.setWidget(self._image_label)
        
        # Enable mouse wheel zoom
        self.setFocusPolicy(Qt.StrongFocus)
    
    def wheelEvent(self, event: QWheelEvent):
        """Handle mouse wheel for zooming when Ctrl is pressed."""
        if event.modifiers() == Qt.ControlModifier:
            delta = event.angleDelta().y()
            if delta > 0:
                self.zoom_in()
            elif delta < 0:
                self.zoom_out()
            event.accept()
        else:
            super().wheelEvent(event)
    
    def set_image_from_numpy(self, image: np.ndarray, fit_to_height: bool = True):
        """
        Set image from numpy array with proper scaling (no glitchy lines).
        """
        if image is None:
            self.clear_image()
            return
        
        # Make a proper copy to avoid memory issues
        self._current_image = image.copy()
        
        # Convert numpy array to QImage properly
        if len(image.shape) == 2:
            # Grayscale
            height, width = image.shape
            # Ensure contiguous array
            img_data = np.ascontiguousarray(image)
            bytes_per_line = width
            q_image = QImage(img_data.data, width, height, bytes_per_line, QImage.Format_Grayscale8)
        else:
            # Color (BGR to RGB)
            height, width, channels = image.shape
            if channels == 3:
                # Convert BGR to RGB and ensure contiguous
                rgb_image = np.ascontiguousarray(image[:, :, ::-1])
                bytes_per_line = 3 * width
                q_image = QImage(rgb_image.data, width, height, bytes_per_line, QImage.Format_RGB888)
            elif channels == 4:
                # BGRA to RGBA
                rgba_image = np.ascontiguousarray(image[:, :, [2, 1, 0, 3]])
                bytes_per_line = 4 * width
                q_image = QImage(rgba_image.data, width, height, bytes_per_line, QImage.Format_RGBA8888)
            else:
                self.clear_image()
                return
        
        # Create pixmap from QImage (make a copy to ensure data persistence)
        self._current_pixmap = QPixmap.fromImage(q_image.copy())
        
        # Calculate fit-to-height zoom level
        if fit_to_height and self._current_pixmap and not self._current_pixmap.isNull():
            available_height = self.viewport().height() - 4
            image_height = self._current_pixmap.height()
            
            if image_height > 0 and available_height > 0:
                self._zoom_level = available_height / image_height
                self._zoom_level = max(self.MIN_ZOOM, min(self.MAX_ZOOM, self._zoom_level))
            else:
                self._zoom_level = 1.0
        
        self._update_display()
    
    def set_image_from_file(self, file_path: str, fit_to_height: bool = True):
        """Load and display image from file path."""
        pixmap = QPixmap(file_path)
        if not pixmap.isNull():
            image = self._pixmap_to_numpy(pixmap)
            if image is not None:
                self.set_image_from_numpy(image, fit_to_height)
    
    def _pixmap_to_numpy(self, pixmap: QPixmap) -> Optional[np.ndarray]:
        """Convert QPixmap to numpy array."""
        if pixmap.isNull():
            return None
        
        image = pixmap.toImage()
        image = image.convertToFormat(QImage.Format_RGB888)
        
        width = image.width()
        height = image.height()
        
        ptr = image.bits()
        ptr.setsize(height * width * 3)
        
        arr = np.array(ptr).reshape(height, width, 3)
        return arr[:, :, ::-1].copy()  # RGB to BGR
    
    def clear_image(self):
        """Clear the displayed image."""
        self._current_image = None
        self._current_pixmap = None
        self._zoom_level = 1.0
        
        self._image_label.setPixmap(QPixmap())
        self._image_label.setText("No image loaded")
        self._image_label.setStyleSheet("""
            QLabel {
                background-color: #FFFFFF;
                color: #888888;
                font-size: 14px;
                font-style: italic;
            }
        """)
        self._image_label.adjustSize()
    
    def _update_display(self):
        """Update the display with current zoom level (high quality scaling)."""
        if self._current_pixmap is None or self._current_pixmap.isNull():
            return
        
        # Calculate scaled size
        scaled_width = int(self._current_pixmap.width() * self._zoom_level)
        scaled_height = int(self._current_pixmap.height() * self._zoom_level)
        
        # Use high-quality smooth scaling to avoid glitchy lines
        scaled_pixmap = self._current_pixmap.scaled(
            scaled_width, scaled_height,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        
        # Update label
        self._image_label.setPixmap(scaled_pixmap)
        self._image_label.setStyleSheet("background-color: #FFFFFF;")
        self._image_label.adjustSize()
    
    def zoom_in(self):
        """Zoom in by one step."""
        if self._current_pixmap is None:
            return
        new_zoom = self._zoom_level + self.ZOOM_STEP
        self.set_zoom(new_zoom)
    
    def zoom_out(self):
        """Zoom out by one step."""
        if self._current_pixmap is None:
            return
        new_zoom = self._zoom_level - self.ZOOM_STEP
        self.set_zoom(new_zoom)
    
    def set_zoom(self, zoom_level: float):
        """Set specific zoom level."""
        if self._current_pixmap is None:
            return
        self._zoom_level = max(self.MIN_ZOOM, min(self.MAX_ZOOM, zoom_level))
        self._update_display()
    
    def get_zoom(self) -> float:
        """Get current zoom level."""
        return self._zoom_level
    
    def get_zoom_percent(self) -> int:
        """Get current zoom level as percentage."""
        return int(self._zoom_level * 100)
    
    def fit_to_height(self):
        """Zoom to fit image height to widget height."""
        if self._current_pixmap is None or self._current_pixmap.isNull():
            return
        
        available_height = self.viewport().height() - 4
        image_height = self._current_pixmap.height()
        
        if image_height > 0 and available_height > 0:
            self._zoom_level = available_height / image_height
            self._zoom_level = max(self.MIN_ZOOM, min(self.MAX_ZOOM, self._zoom_level))
            self._update_display()
    
    def fit_to_width(self):
        """Zoom to fit image width to widget width."""
        if self._current_pixmap is None or self._current_pixmap.isNull():
            return
        
        available_width = self.viewport().width() - 4
        image_width = self._current_pixmap.width()
        
        if image_width > 0 and available_width > 0:
            self._zoom_level = available_width / image_width
            self._zoom_level = max(self.MIN_ZOOM, min(self.MAX_ZOOM, self._zoom_level))
            self._update_display()
    
    def fit_to_window(self):
        """Zoom to fit entire image in widget."""
        if self._current_pixmap is None or self._current_pixmap.isNull():
            return
        
        available_width = self.viewport().width() - 4
        available_height = self.viewport().height() - 4
        image_width = self._current_pixmap.width()
        image_height = self._current_pixmap.height()
        
        if image_width > 0 and image_height > 0:
            zoom_w = available_width / image_width
            zoom_h = available_height / image_height
            self._zoom_level = min(zoom_w, zoom_h)
            self._zoom_level = max(self.MIN_ZOOM, min(self.MAX_ZOOM, self._zoom_level))
            self._update_display()
    
    def reset_zoom(self):
        """Reset zoom to 100%."""
        self._zoom_level = 1.0
        self._update_display()
    
    def get_current_image(self) -> Optional[np.ndarray]:
        """Get the current image as numpy array."""
        return self._current_image
    
    def has_image(self) -> bool:
        """Check if an image is loaded."""
        return self._current_pixmap is not None and not self._current_pixmap.isNull()
    
    # ═══════════════════════════════════════════════════════════
    # CAMERA FUNCTIONALITY
    # ═══════════════════════════════════════════════════════════
    
    def start_camera(self, camera_index: int = 0) -> bool:
        """Start camera capture."""
        try:
            if self._camera_handler is None:
                self._camera_handler = CameraHandler()
            
            if self._camera_handler.open_camera(camera_index):
                self._is_camera_active = True
                
                self._camera_timer = QTimer()
                self._camera_timer.timeout.connect(self._update_camera_frame)
                self._camera_timer.start(33)  # ~30 FPS
                
                return True
            return False
        except Exception:
            return False
    
    def stop_camera(self):
        """Stop camera capture."""
        self._is_camera_active = False
        
        if self._camera_timer:
            self._camera_timer.stop()
            self._camera_timer = None
        
        if self._camera_handler:
            self._camera_handler.release()
    
    def _update_camera_frame(self):
        """Update display with current camera frame."""
        if not self._is_camera_active or self._camera_handler is None:
            return
        
        frame = self._camera_handler.read_frame()
        if frame is not None:
            self._current_image = frame.copy()
            
            # Convert to pixmap with proper handling
            if len(frame.shape) == 2:
                height, width = frame.shape
                img_data = np.ascontiguousarray(frame)
                bytes_per_line = width
                q_image = QImage(img_data.data, width, height, bytes_per_line, QImage.Format_Grayscale8)
            else:
                height, width, _ = frame.shape
                rgb_image = np.ascontiguousarray(frame[:, :, ::-1])
                bytes_per_line = 3 * width
                q_image = QImage(rgb_image.data, width, height, bytes_per_line, QImage.Format_RGB888)
            
            self._current_pixmap = QPixmap.fromImage(q_image.copy())
            
            # Fit to window for camera
            if self._current_pixmap and not self._current_pixmap.isNull():
                available_width = self.viewport().width() - 4
                available_height = self.viewport().height() - 4
                image_width = self._current_pixmap.width()
                image_height = self._current_pixmap.height()
                
                if image_width > 0 and image_height > 0:
                    zoom_w = available_width / image_width
                    zoom_h = available_height / image_height
                    self._zoom_level = min(zoom_w, zoom_h)
                    self._zoom_level = max(self.MIN_ZOOM, min(self.MAX_ZOOM, self._zoom_level))
            
            self._update_display()
    
    def is_camera_active(self) -> bool:
        """Check if camera is currently active."""
        return self._is_camera_active
    
    def capture_current_frame(self) -> Optional[np.ndarray]:
        """Capture and return current camera frame."""
        if self._is_camera_active and self._current_image is not None:
            return self._current_image.copy()
        return None
# ═══════════════════════════════════════════════════════════════
# RESPONSIVE STAT CARD WIDGET
# ═══════════════════════════════════════════════════════════════

class StatCard(QFrame):
    """A responsive statistics card widget that adapts to available space."""
    
    def __init__(self, label: str, initial_value: str = "0", 
                 value_color: str = "#4fc3f7", parent=None):
        super().__init__(parent)
        
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        self._value_color = value_color
        self._label_text = label
        
        # Dynamic sizing
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setMinimumSize(70, 55)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(2)
        layout.setAlignment(Qt.AlignCenter)
        
        # Value label
        self.value_label = QLabel(initial_value)
        self.value_label.setAlignment(Qt.AlignCenter)
        self.value_label.setFont(QFont("Arial", 14, QFont.Bold))
        self.value_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        layout.addWidget(self.value_label)
        
        # Description label
        self.desc_label = QLabel(label)
        self.desc_label.setAlignment(Qt.AlignCenter)
        self.desc_label.setFont(QFont("Arial", 7))
        self.desc_label.setWordWrap(True)
        self.desc_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        layout.addWidget(self.desc_label)
        
        self._apply_style()
    
    def _apply_style(self, is_dark: bool = True):
        """Apply theme-appropriate styling."""
        if is_dark:
            self.setStyleSheet(f"""
                StatCard {{
                    background-color: rgba(255, 255, 255, 0.08);
                    border: 1px solid #444;
                    border-radius: 8px;
                }}
            """)
            self.value_label.setStyleSheet(f"color: {self._value_color}; background: transparent;")
            self.desc_label.setStyleSheet("color: #aaa; background: transparent;")
        else:
            self.setStyleSheet(f"""
                StatCard {{
                    background-color: #f8f9fa;
                    border: 1px solid #dee2e6;
                    border-radius: 8px;
                }}
            """)
            self.value_label.setStyleSheet(f"color: {self._value_color}; background: transparent;")
            self.desc_label.setStyleSheet("color: #666; background: transparent;")
    
    def set_value(self, value: str):
        """Update the displayed value."""
        self.value_label.setText(value)
    
    def set_color(self, color: str):
        """Update the value color."""
        self._value_color = color
        self.value_label.setStyleSheet(f"color: {color}; background: transparent;")
    
    def apply_theme(self, is_dark: bool):
        """Apply theme colors."""
        self._apply_style(is_dark)


# ═══════════════════════════════════════════════════════════════
# LEGEND ITEM WIDGET
# ═══════════════════════════════════════════════════════════════

class LegendItem(QWidget):
    """A single legend item with color indicator and label."""
    
    def __init__(self, color: str, label: str, is_outline: bool = False, parent=None):
        super().__init__(parent)
        
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self._color = color
        self._is_outline = is_outline
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        
        # Color indicator
        self.color_widget = QLabel()
        self.color_widget.setFixedSize(10, 10)
        layout.addWidget(self.color_widget)
        
        # Label
        self.text_label = QLabel(label)
        self.text_label.setFont(QFont("Arial", 8))
        layout.addWidget(self.text_label)
        
        self._apply_style(True)
    
    def _apply_style(self, is_dark: bool):
        """Apply styling."""
        if self._is_outline:
            self.color_widget.setStyleSheet(f"""
                background-color: transparent;
                border: 2px solid {self._color};
                border-radius: 5px;
            """)
        else:
            self.color_widget.setStyleSheet(f"""
                background-color: {self._color};
                border-radius: 5px;
            """)
        
        text_color = "#bbb" if is_dark else "#666"
        self.text_label.setStyleSheet(f"color: {text_color};")
    
    def apply_theme(self, is_dark: bool):
        """Apply theme."""
        self._apply_style(is_dark)


# ═══════════════════════════════════════════════════════════════
# RESPONSIVE STATISTICS PANEL
# ═══════════════════════════════════════════════════════════════

class StatisticsPanel(QFrame):
    """Responsive statistics panel showing decoder information."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self._is_dark = True
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(6)
        
        # Header
        self.header = QLabel("[Stats] Detection Statistics")
        self.header.setFont(QFont("Arial", 10, QFont.Bold))
        self.header.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.header)
        
        # Stats grid - 3 columns, 2 rows
        stats_grid = QGridLayout()
        stats_grid.setSpacing(5)
        stats_grid.setContentsMargins(0, 0, 0, 0)
        
        # Create stat cards
        self.stat_dots = StatCard("Dots\nDetected", "0", "#4fc3f7")
        self.stat_cells = StatCard("Cells\nFound", "0", "#81c784")
        self.stat_words = StatCard("Words\nDetected", "0", "#ce93d8")
        self.stat_diameter = StatCard("Ref.\nDiameter", "0", "#ffb74d")
        self.stat_spacing = StatCard("Dot\nSpacing", "0", "#4fc3f7")
        self.stat_word_gap = StatCard("Word Gap\nThresh", "0", "#f48fb1")
        
        self.stat_cards = [
            self.stat_dots, self.stat_cells, self.stat_words,
            self.stat_diameter, self.stat_spacing, self.stat_word_gap
        ]
        
        # Add to grid
        stats_grid.addWidget(self.stat_dots, 0, 0)
        stats_grid.addWidget(self.stat_cells, 0, 1)
        stats_grid.addWidget(self.stat_words, 0, 2)
        stats_grid.addWidget(self.stat_diameter, 1, 0)
        stats_grid.addWidget(self.stat_spacing, 1, 1)
        stats_grid.addWidget(self.stat_word_gap, 1, 2)
        
        for i in range(3):
            stats_grid.setColumnStretch(i, 1)
        
        main_layout.addLayout(stats_grid)
        
        # Separator
        self.separator = QFrame()
        self.separator.setFrameShape(QFrame.HLine)
        self.separator.setFixedHeight(1)
        main_layout.addWidget(self.separator)
        
        # Legend section
        legend_widget = QWidget()
        legend_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        legend_layout = QHBoxLayout(legend_widget)
        legend_layout.setContentsMargins(0, 0, 0, 0)
        legend_layout.setSpacing(10)
        
        self.legend_items = [
            LegendItem("#27ae60", "Dot"),
            LegendItem("#95a5a6", "Empty"),
            LegendItem("#3498db", "Cell", is_outline=True),
            LegendItem("#9b59b6", "Gap")
        ]
        
        for item in self.legend_items:
            legend_layout.addWidget(item)
        legend_layout.addStretch()
        
        main_layout.addWidget(legend_widget)
        
        self._apply_style()
    
    def _apply_style(self):
        """Apply theme styling."""
        if self._is_dark:
            self.setStyleSheet("""
                StatisticsPanel {
                    background-color: #1e2a3a;
                    border: 1px solid #3a4a5a;
                    border-radius: 8px;
                }
            """)
            self.header.setStyleSheet("color: #4fc3f7; background: transparent;")
            self.separator.setStyleSheet("background-color: #3a4a5a;")
        else:
            self.setStyleSheet("""
                StatisticsPanel {
                    background-color: #ffffff;
                    border: 1px solid #dee2e6;
                    border-radius: 8px;
                }
            """)
            self.header.setStyleSheet("color: #1976D2; background: transparent;")
            self.separator.setStyleSheet("background-color: #dee2e6;")
        
        for card in self.stat_cards:
            card.apply_theme(self._is_dark)
        for item in self.legend_items:
            item.apply_theme(self._is_dark)
    
    def apply_theme(self, is_dark: bool):
        """Apply theme to panel and children."""
        self._is_dark = is_dark
        self._apply_style()
    
    def update_stats(self, stats: Optional[DecoderStats]):
        """Update all statistics from decoder stats object."""
        if stats is None:
            self.clear_stats()
            return
        
        self.stat_dots.set_value(str(stats.dots_detected))
        self.stat_cells.set_value(str(stats.cells_found))
        self.stat_words.set_value(str(stats.words_detected))
        self.stat_diameter.set_value(f"{stats.reference_diameter:.1f}")
        self.stat_spacing.set_value(f"{stats.dot_spacing:.1f}")
        self.stat_word_gap.set_value(f"{stats.word_gap_threshold:.1f}")
        
        if stats.cells_found > 0:
            self.stat_cells.set_color("#81c784")
        else:
            self.stat_cells.set_color("#e57373")
    
    def clear_stats(self):
        """Clear all statistics to default values."""
        self.stat_dots.set_value("0")
        self.stat_cells.set_value("0")
        self.stat_words.set_value("0")
        self.stat_diameter.set_value("0")
        self.stat_spacing.set_value("0")
        self.stat_word_gap.set_value("0")
        self.stat_cells.set_color("#81c784")


# ═══════════════════════════════════════════════════════════════
# CELL DISPLAY WIDGET (Horizontal Scroll)
# ═══════════════════════════════════════════════════════════════

class CellDisplayWidget(QFrame):
    """Widget to display individual Braille cells with their matrices."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self._is_dark = True
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(95)
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(0)
        
        # Header
        self.header = QLabel("[Cells] Detected Cells")
        self.header.setFont(QFont("Arial", 9, QFont.Bold))
        main_layout.addWidget(self.header)
        
        # Scroll area for cells
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        # Container widget
        self.container = QWidget()
        self.container_layout = QHBoxLayout(self.container)
        self.container_layout.setContentsMargins(0, 0, 0, 0)
        self.container_layout.setSpacing(5)
        self.container_layout.setAlignment(Qt.AlignLeft)
        
        # Placeholder label
        self.placeholder = QLabel("No cells detected yet")
        self.placeholder.setAlignment(Qt.AlignCenter)
        self.container_layout.addWidget(self.placeholder)
        
        self.scroll_area.setWidget(self.container)
        main_layout.addWidget(self.scroll_area)
        
        self._apply_style()
    
    def _apply_style(self):
        """Apply theme styling."""
        if self._is_dark:
            self.setStyleSheet("""
                CellDisplayWidget {
                    background-color: #1a1a2a;
                    border: 1px solid #3a4a5a;
                    border-radius: 6px;
                }
            """)
            self.header.setStyleSheet("color: #aaa; background: transparent;")
            self.scroll_area.setStyleSheet("""
                QScrollArea { background: transparent; border: none; }
                QScrollBar:horizontal {
                    height: 6px; background: #2a2a3a; border-radius: 3px;
                }
                QScrollBar::handle:horizontal {
                    background: #555; border-radius: 3px; min-width: 20px;
                }
            """)
            self.container.setStyleSheet("background: transparent;")
            if self.placeholder.parent():
                self.placeholder.setStyleSheet("color: #666; font-style: italic;")
        else:
            self.setStyleSheet("""
                CellDisplayWidget {
                    background-color: #f8f9fa;
                    border: 1px solid #dee2e6;
                    border-radius: 6px;
                }
            """)
            self.header.setStyleSheet("color: #666; background: transparent;")
            self.scroll_area.setStyleSheet("""
                QScrollArea { background: transparent; border: none; }
                QScrollBar:horizontal {
                    height: 6px; background: #e9ecef; border-radius: 3px;
                }
                QScrollBar::handle:horizontal {
                    background: #adb5bd; border-radius: 3px; min-width: 20px;
                }
            """)
            self.container.setStyleSheet("background: transparent;")
            if self.placeholder.parent():
                self.placeholder.setStyleSheet("color: #999; font-style: italic;")
    
    def apply_theme(self, is_dark: bool):
        """Apply theme."""
        self._is_dark = is_dark
        self._apply_style()
    
    def clear_cells(self):
        """Clear all cell displays."""
        while self.container_layout.count() > 0:
            item = self.container_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        self.placeholder = QLabel("No cells detected yet")
        self.placeholder.setStyleSheet(
            "color: #666; font-style: italic;" if self._is_dark else "color: #999; font-style: italic;"
        )
        self.placeholder.setAlignment(Qt.AlignCenter)
        self.container_layout.addWidget(self.placeholder)
    
    def add_cell(self, character: str, pattern: str, dots: tuple):
        """Add a cell display."""
        if self.placeholder and self.placeholder.parent():
            self.placeholder.deleteLater()
            self.placeholder = None
        
        cell_frame = QFrame()
        cell_frame.setFixedSize(50, 65)
        
        if self._is_dark:
            cell_frame.setStyleSheet("""
                QFrame {
                    background-color: #2a2a3a;
                    border: 1px solid #444;
                    border-radius: 5px;
                }
            """)
        else:
            cell_frame.setStyleSheet("""
                QFrame {
                    background-color: #ffffff;
                    border: 1px solid #dee2e6;
                    border-radius: 5px;
                }
            """)
        
        layout = QVBoxLayout(cell_frame)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(1)
        layout.setAlignment(Qt.AlignCenter)
        
        # Matrix display (3 rows x 2 cols)
        matrix_widget = QWidget()
        matrix_widget.setStyleSheet("background: transparent;")
        matrix_layout = QGridLayout(matrix_widget)
        matrix_layout.setSpacing(1)
        matrix_layout.setContentsMargins(0, 0, 0, 0)
        
        for i, char in enumerate(pattern):
            row = i % 3
            col = i // 3
            
            dot_label = QLabel("o")
            dot_label.setAlignment(Qt.AlignCenter)
            dot_label.setFont(QFont("Arial", 9, QFont.Bold))
            color = "#27ae60" if char == '1' else ("#444" if self._is_dark else "#ccc")
            dot_label.setStyleSheet(f"color: {color}; background: transparent;")
            matrix_layout.addWidget(dot_label, row, col)
        
        layout.addWidget(matrix_widget)
        
        # Character display
        char_display = character if not character.startswith('[') else character[1:-1]
        char_label = QLabel(char_display)
        char_label.setAlignment(Qt.AlignCenter)
        char_label.setFont(QFont("Arial", 10, QFont.Bold))
        char_label.setFixedHeight(18)
        char_label.setStyleSheet("""
            color: #000;
            background-color: #ffd700;
            border-radius: 3px;
            padding: 1px 3px;
        """)
        layout.addWidget(char_label, alignment=Qt.AlignCenter)
        
        self.container_layout.addWidget(cell_frame)
    
    def update_from_result(self, result: BrailleDetectionResult):
        """Update display from detection result."""
        self.clear_cells()
        
        if not result or not result.cells:
            return
        
        if self.placeholder and self.placeholder.parent():
            self.placeholder.deleteLater()
            self.placeholder = None
        
        for cell in result.cells:
            pattern = "".join("1" if i+1 in cell.dots else "0" for i in range(6))
            self.add_cell(cell.character, pattern, cell.dots)


# ═══════════════════════════════════════════════════════════════
# DETECTION WORKER THREAD
# ═══════════════════════════════════════════════════════════════

class DetectionWorker(QThread):
    """Worker thread for Braille detection to keep GUI responsive."""
    finished = pyqtSignal(object)
    error = pyqtSignal(str)
    progress = pyqtSignal(str)
    
    def __init__(self, decoder: BrailleDecoder, image: np.ndarray):
        super().__init__()
        self.decoder = decoder
        self.image = image
    
    def run(self):
        """Run detection in background thread."""
        try:
            self.progress.emit("Processing image...")
            result = self.decoder.decode_image(self.image, debug=True)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


# ═══════════════════════════════════════════════════════════════
# MAIN WINDOW CLASS
# ═══════════════════════════════════════════════════════════════

class MainWindow(QMainWindow):
    """
    Main application window for the Braille Reader.
    FULLY RESPONSIVE with dynamic UI that adapts to screen resolution.
    
    Features:
    - DETECT BRAILLE button at top of RIGHT panel
    - Working Dark/Light theme toggle
    - Animated About dialog (shows once on first boot)
    - Visually appealing Help guide
    - Test runner for test_all.py
    - Zoom controls with scroll bars
    - White background for image preview
    - Fit-to-height default zoom
    - No emojis (text labels only)
    - No overlapping elements at any screen size
    """
    
    SUPPORTED_IMAGE_FORMATS = "Images (*.png *.jpg *.jpeg *.bmp *.tiff *.tif *.gif *.webp)"
    
    def __init__(self):
        """Initialize the main window."""
        super().__init__()
        
        self.logger = get_logger()
        self.config = get_config()
        
        self.logger.section("Initializing Main Window")
        
        # Theme state
        self._is_dark_theme = self.config.get("dark_theme", True)
        
        # Initialize components
        self.image_processor = ImageProcessor()
        self.braille_decoder = BrailleDecoder()
        self.speech_controller = SpeechController(self)
        self.export_handler = get_export_handler()
        
        # State variables
        self.current_image_path: Optional[str] = None
        self.current_image: Optional[np.ndarray] = None
        self.last_detection_result: Optional[BrailleDetectionResult] = None
        self.detection_worker: Optional[DetectionWorker] = None
        self._camera_active = False
        self._is_speaking = False
        
        # Collect themeable widgets
        self._themeable_widgets = []
        
        # Setup
        self._setup_window()
        self._create_menu_bar()
        self._create_central_widget()
        self._create_status_bar()
        self._connect_signals()
        self._apply_theme()
        self._update_button_states()
        
        self.logger.success("Main window initialized successfully")
        
        # Show welcome dialog on first run (after window is shown)
        QTimer.singleShot(500, self._check_first_run)
    
    def _check_first_run(self):
        """Check if this is first run and show welcome dialog."""
        if is_first_run():
            dialog = AnimatedInfoDialog(self)
            dialog.exec_()
            mark_first_run_complete()
    
    def _setup_window(self) -> None:
        """Configure the main window properties with dynamic sizing."""
        self.setWindowTitle(f"{self.config.get('app_name')} v{self.config.get('version')}")
        
        # Get screen info for responsive sizing
        screen = QApplication.primaryScreen()
        if screen:
            screen_size = screen.availableGeometry()
            screen_width = screen_size.width()
            screen_height = screen_size.height()
            
            # Calculate responsive window size (80% of screen, with min/max)
            width = max(900, min(1400, int(screen_width * 0.8)))
            height = max(600, min(900, int(screen_height * 0.85)))
        else:
            width = 1200
            height = 800
        
        # Get saved size or use calculated defaults
        width = self.config.get("window_width", width)
        height = self.config.get("window_height", height)
        
        # Set minimum size based on screen
        min_width = max(800, int(screen_width * 0.5)) if screen else 800
        min_height = max(500, int(screen_height * 0.5)) if screen else 500
        self.setMinimumSize(min_width, min_height)
        
        self.resize(width, height)
        self._center_window()
        
        self.logger.info(f"Window size set to {width}x{height}")
    
    def _center_window(self) -> None:
        """Center the window on the screen."""
        screen = QApplication.primaryScreen()
        if screen:
            screen_geometry = screen.availableGeometry()
            window_geometry = self.frameGeometry()
            center_point = screen_geometry.center()
            window_geometry.moveCenter(center_point)
            self.move(window_geometry.topLeft())
    
    def _get_theme_colors(self) -> dict:
        """Get current theme colors."""
        return ThemeColors.DARK if self._is_dark_theme else ThemeColors.LIGHT
    
    def _apply_theme(self) -> None:
        """Apply current theme to all widgets."""
        colors = self._get_theme_colors()
        
        # Main window style
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: {colors['window_bg']};
            }}
            QToolTip {{
                background-color: {colors['panel_bg']};
                color: {colors['text_primary']};
                border: 1px solid {colors['border']};
                padding: 4px;
                border-radius: 4px;
            }}
        """)
        
        # Menu bar
        self.menuBar().setStyleSheet(f"""
            QMenuBar {{
                background-color: {colors['menu_bg']};
                color: {colors['text_primary']};
                padding: 2px;
                border-bottom: 1px solid {colors['border']};
            }}
            QMenuBar::item {{
                padding: 4px 8px;
                border-radius: 4px;
            }}
            QMenuBar::item:selected {{
                background-color: {colors['menu_hover']};
            }}
            QMenu {{
                background-color: {colors['panel_bg']};
                color: {colors['text_primary']};
                border: 1px solid {colors['border']};
            }}
            QMenu::item {{
                padding: 6px 20px;
            }}
            QMenu::item:selected {{
                background-color: {colors['menu_hover']};
            }}
        """)
        
        # Status bar
        self.status_bar.setStyleSheet(f"""
            QStatusBar {{
                background-color: {colors['status_bar_bg']};
                color: {colors['text_secondary']};
                border-top: 1px solid {colors['border']};
            }}
        """)
        
        # Update theme button text
        if hasattr(self, 'theme_btn'):
            self.theme_btn.setText("Light" if self._is_dark_theme else "Dark")
            if self._is_dark_theme:
                self.theme_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #3a4a5a;
                        color: white;
                        border: none;
                        border-radius: 12px;
                        font-size: 10px;
                        font-weight: bold;
                    }
                    QPushButton:hover { background-color: #4a5a6a; }
                """)
            else:
                self.theme_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #e0e0e0;
                        color: #333;
                        border: none;
                        border-radius: 12px;
                        font-size: 10px;
                        font-weight: bold;
                    }
                    QPushButton:hover { background-color: #d0d0d0; }
                """)
        
        # Apply to panels
        self._apply_theme_to_left_panel(colors)
        self._apply_theme_to_right_panel(colors)
        
        # Apply to themeable widgets
        if hasattr(self, 'stats_panel'):
            self.stats_panel.apply_theme(self._is_dark_theme)
        if hasattr(self, 'cell_display'):
            self.cell_display.apply_theme(self._is_dark_theme)
    
    def _apply_theme_to_left_panel(self, colors: dict):
        """Apply theme to left panel."""
        if hasattr(self, 'left_panel'):
            self.left_panel.setStyleSheet(f"""
                QFrame#leftPanel {{
                    background-color: {colors['panel_bg']};
                    border: 1px solid {colors['border']};
                    border-radius: 10px;
                }}
            """)
        
        if hasattr(self, 'left_header'):
            self.left_header.setStyleSheet(f"color: {colors['accent']}; background: transparent; border: none;")
        
        if hasattr(self, 'image_info_label'):
            self.image_info_label.setStyleSheet(f"color: {colors['text_muted']}; font-size: 10px; background: transparent; border: none;")
        
        if hasattr(self, 'zoom_label'):
            self.zoom_label.setStyleSheet(f"color: {colors['text_secondary']}; background: transparent; font-weight: bold;")
    
    def _apply_theme_to_right_panel(self, colors: dict):
        """Apply theme to right panel."""
        if hasattr(self, 'right_scroll_area'):
            self.right_scroll_area.setStyleSheet(f"""
                QScrollArea {{
                    background-color: {colors['panel_bg']};
                    border: 1px solid {colors['border']};
                    border-radius: 10px;
                }}
                QScrollBar:vertical {{
                    background: {colors['scrollbar_bg']};
                    width: 10px;
                    border-radius: 5px;
                    margin: 2px;
                }}
                QScrollBar::handle:vertical {{
                    background: {colors['scrollbar_handle']};
                    border-radius: 4px;
                    min-height: 30px;
                }}
                QScrollBar::handle:vertical:hover {{
                    background: {colors['button_hover']};
                }}
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                    height: 0px;
                }}
            """)
        
        if hasattr(self, 'right_content'):
            self.right_content.setStyleSheet(f"background-color: {colors['panel_bg']};")
    
    def _toggle_theme(self) -> None:
        """Toggle between dark and light theme."""
        self._is_dark_theme = not self._is_dark_theme
        self.config.set("dark_theme", self._is_dark_theme, save=True)
        self._apply_theme()
        
        theme_name = "Dark" if self._is_dark_theme else "Light"
        self.status_bar.showMessage(f"Theme changed to {theme_name} mode")
    
    def _create_menu_bar(self) -> None:
        """Create the application menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        
        self.open_action = QAction("&Open Image...", self)
        self.open_action.setShortcut("Ctrl+O")
        file_menu.addAction(self.open_action)
        
        file_menu.addSeparator()
        
        export_menu = file_menu.addMenu("&Export")
        self.export_txt_action = QAction("Export as &TXT...", self)
        self.export_pdf_action = QAction("Export as &PDF...", self)
        self.export_csv_action = QAction("Export as &CSV...", self)
        self.export_all_action = QAction("Export &All Formats...", self)
        
        export_menu.addAction(self.export_txt_action)
        export_menu.addAction(self.export_pdf_action)
        export_menu.addAction(self.export_csv_action)
        export_menu.addSeparator()
        export_menu.addAction(self.export_all_action)
        
        file_menu.addSeparator()
        
        self.open_output_action = QAction("Open &Output Folder", self)
        file_menu.addAction(self.open_output_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # View menu
        view_menu = menubar.addMenu("&View")
        
        self.zoom_in_action = QAction("Zoom &In", self)
        self.zoom_in_action.setShortcut("Ctrl++")
        view_menu.addAction(self.zoom_in_action)
        
        self.zoom_out_action = QAction("Zoom &Out", self)
        self.zoom_out_action.setShortcut("Ctrl+-")
        view_menu.addAction(self.zoom_out_action)
        
        self.zoom_reset_action = QAction("&Reset Zoom (100%)", self)
        self.zoom_reset_action.setShortcut("Ctrl+0")
        view_menu.addAction(self.zoom_reset_action)
        
        view_menu.addSeparator()
        
        self.fit_height_action = QAction("Fit to &Height", self)
        self.fit_height_action.setShortcut("Ctrl+H")
        view_menu.addAction(self.fit_height_action)
        
        self.fit_width_action = QAction("Fit to &Width", self)
        self.fit_width_action.setShortcut("Ctrl+W")
        view_menu.addAction(self.fit_width_action)
        
        self.fit_window_action = QAction("Fit to Wi&ndow", self)
        self.fit_window_action.setShortcut("Ctrl+F")
        view_menu.addAction(self.fit_window_action)
        
        view_menu.addSeparator()
        
        self.toggle_theme_action = QAction("Toggle &Theme", self)
        self.toggle_theme_action.setShortcut("Ctrl+T")
        view_menu.addAction(self.toggle_theme_action)
        
        # Camera menu
        camera_menu = menubar.addMenu("&Camera")
        
        self.start_camera_action = QAction("&Start Camera", self)
        self.start_camera_action.setShortcut("Ctrl+Shift+C")
        camera_menu.addAction(self.start_camera_action)
        
        self.stop_camera_action = QAction("S&top Camera", self)
        camera_menu.addAction(self.stop_camera_action)
        
        camera_menu.addSeparator()
        
        self.capture_action = QAction("&Capture Frame", self)
        self.capture_action.setShortcut("Space")
        camera_menu.addAction(self.capture_action)
        
        # Speech menu
        speech_menu = menubar.addMenu("&Speech")
        
        self.speak_action = QAction("&Speak Text", self)
        self.speak_action.setShortcut("Ctrl+P")
        speech_menu.addAction(self.speak_action)
        
        self.stop_speech_action = QAction("S&top Speech", self)
        self.stop_speech_action.setShortcut("Escape")
        speech_menu.addAction(self.stop_speech_action)
        
        # Tools menu
        tools_menu = menubar.addMenu("&Tools")
        
        self.batch_action = QAction("&Batch Processing...", self)
        self.batch_action.setShortcut("Ctrl+B")
        tools_menu.addAction(self.batch_action)
        
        tools_menu.addSeparator()
        
        self.settings_action = QAction("&Settings...", self)
        self.settings_action.setShortcut("Ctrl+,")
        tools_menu.addAction(self.settings_action)
        
        # Test menu
        test_menu = menubar.addMenu("&Test")
        
        self.run_tests_action = QAction("&Run All Tests...", self)
        self.run_tests_action.setShortcut("Ctrl+Shift+T")
        test_menu.addAction(self.run_tests_action)
        
        # Help menu
        help_menu = menubar.addMenu("&Help")
        
        self.help_guide_action = QAction("&How to Use...", self)
        self.help_guide_action.setShortcut("F1")
        help_menu.addAction(self.help_guide_action)
        
        help_menu.addSeparator()
        
        self.info_action = QAction("&About...", self)
        help_menu.addAction(self.info_action)
    
    def _create_status_bar(self) -> None:
        """Create the status bar."""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        platform = self.config.get_platform()
        if self.config.is_raspberry_pi():
            platform_text = "[Pi] Raspberry Pi"
        elif "win" in platform.lower():
            platform_text = "[Win] Windows"
        else:
            platform_text = f"[OS] {platform}"
        
        self.status_bar.showMessage(f"Ready | Platform: {platform_text}")
    def _create_central_widget(self) -> None:
        """Create the central widget with responsive layout."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main horizontal layout
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(8)
        
        # Create splitter for resizable panels
        splitter = QSplitter(Qt.Horizontal)
        splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #3a4a5a;
                width: 4px;
            }
            QSplitter::handle:hover {
                background-color: #4fc3f7;
            }
        """)
        splitter.setHandleWidth(5)
        
        # Left panel - Camera/Image preview
        self.left_panel = self._create_left_panel()
        splitter.addWidget(self.left_panel)
        
        # Right panel - Controls and output with DETECT button at top
        self.right_scroll_area = self._create_right_panel()
        splitter.addWidget(self.right_scroll_area)
        
        # Set initial splitter sizes (55% left, 45% right)
        splitter.setSizes([550, 450])
        splitter.setCollapsible(0, False)
        splitter.setCollapsible(1, False)
        
        main_layout.addWidget(splitter)
    
    def _create_left_panel(self) -> QFrame:
        """Create the left panel with camera preview and zoom controls."""
        panel = QFrame()
        panel.setObjectName("leftPanel")
        panel.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        panel.setMinimumWidth(300)
        
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        
        # Header row with title and theme toggle
        header_widget = QWidget()
        header_widget.setStyleSheet("background: transparent; border: none;")
        header_layout = QHBoxLayout(header_widget)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(10)
        
        self.left_header = QLabel("[Preview] Camera / Image")
        self.left_header.setFont(QFont("Arial", 11, QFont.Bold))
        header_layout.addWidget(self.left_header)
        
        header_layout.addStretch()
        
        # Theme toggle button
        self.theme_btn = QPushButton("Light")
        self.theme_btn.setFixedSize(55, 24)
        self.theme_btn.setCursor(Qt.PointingHandCursor)
        self.theme_btn.setToolTip("Toggle Dark/Light Theme (Ctrl+T)")
        header_layout.addWidget(self.theme_btn)
        
        layout.addWidget(header_widget)
        
        # Zoomable image display with white background
        self.image_display = ZoomableImageWidget()
        self.image_display.setMinimumSize(250, 180)
        self.image_display.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.image_display, stretch=1)
        
        # Zoom controls bar
        zoom_bar = QWidget()
        zoom_bar.setStyleSheet("background: transparent; border: none;")
        zoom_layout = QHBoxLayout(zoom_bar)
        zoom_layout.setContentsMargins(0, 0, 0, 0)
        zoom_layout.setSpacing(5)
        
        zoom_btn_style = """
            QPushButton {
                background-color: #3a4a5a;
                color: white;
                border: none;
                border-radius: 4px;
                font-size: 12px;
                font-weight: bold;
                padding: 4px 10px;
                min-height: 26px;
            }
            QPushButton:hover { background-color: #4a5a6a; }
            QPushButton:pressed { background-color: #2a3a4a; }
            QPushButton:disabled { background-color: #333; color: #666; }
        """
        
        self.btn_zoom_out = QPushButton("-")
        self.btn_zoom_out.setFixedWidth(32)
        self.btn_zoom_out.setStyleSheet(zoom_btn_style)
        self.btn_zoom_out.setToolTip("Zoom Out (Ctrl+-)")
        self.btn_zoom_out.setCursor(Qt.PointingHandCursor)
        zoom_layout.addWidget(self.btn_zoom_out)
        
        self.zoom_label = QLabel("100%")
        self.zoom_label.setAlignment(Qt.AlignCenter)
        self.zoom_label.setFixedWidth(45)
        zoom_layout.addWidget(self.zoom_label)
        
        self.btn_zoom_in = QPushButton("+")
        self.btn_zoom_in.setFixedWidth(32)
        self.btn_zoom_in.setStyleSheet(zoom_btn_style)
        self.btn_zoom_in.setToolTip("Zoom In (Ctrl++)")
        self.btn_zoom_in.setCursor(Qt.PointingHandCursor)
        zoom_layout.addWidget(self.btn_zoom_in)
        
        zoom_layout.addSpacing(8)
        
        self.btn_fit_height = QPushButton("Fit H")
        self.btn_fit_height.setStyleSheet(zoom_btn_style)
        self.btn_fit_height.setToolTip("Fit to Height (Ctrl+H)")
        self.btn_fit_height.setCursor(Qt.PointingHandCursor)
        zoom_layout.addWidget(self.btn_fit_height)
        
        self.btn_fit_window = QPushButton("Fit All")
        self.btn_fit_window.setStyleSheet(zoom_btn_style)
        self.btn_fit_window.setToolTip("Fit to Window (Ctrl+F)")
        self.btn_fit_window.setCursor(Qt.PointingHandCursor)
        zoom_layout.addWidget(self.btn_fit_window)
        
        self.btn_zoom_reset = QPushButton("100%")
        self.btn_zoom_reset.setStyleSheet(zoom_btn_style)
        self.btn_zoom_reset.setToolTip("Reset Zoom (Ctrl+0)")
        self.btn_zoom_reset.setCursor(Qt.PointingHandCursor)
        zoom_layout.addWidget(self.btn_zoom_reset)
        
        zoom_layout.addStretch()
        layout.addWidget(zoom_bar)
        
        # Image info label
        self.image_info_label = QLabel("No image loaded")
        self.image_info_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.image_info_label)
        
        # Camera control buttons - 2x2 grid
        button_widget = QWidget()
        button_widget.setStyleSheet("background: transparent; border: none;")
        button_layout = QGridLayout(button_widget)
        button_layout.setContentsMargins(0, 0, 0, 0)
        button_layout.setSpacing(5)
        
        cam_btn_style = """
            QPushButton {{
                background-color: {bg};
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 11px;
                font-weight: bold;
                padding: 8px;
                min-height: 30px;
            }}
            QPushButton:hover {{ background-color: {hover}; }}
            QPushButton:disabled {{ background-color: #444; color: #888; }}
        """
        
        self.btn_start_camera = QPushButton("[>] Start Camera")
        self.btn_start_camera.setStyleSheet(cam_btn_style.format(bg="#4CAF50", hover="#45a049"))
        self.btn_start_camera.setCursor(Qt.PointingHandCursor)
        
        self.btn_stop_camera = QPushButton("[X] Stop")
        self.btn_stop_camera.setStyleSheet(cam_btn_style.format(bg="#f44336", hover="#d32f2f"))
        self.btn_stop_camera.setCursor(Qt.PointingHandCursor)
        
        self.btn_capture = QPushButton("[O] Capture")
        self.btn_capture.setStyleSheet(cam_btn_style.format(bg="#2196F3", hover="#1976D2"))
        self.btn_capture.setCursor(Qt.PointingHandCursor)
        
        self.btn_load_image = QPushButton("[+] Load Image")
        self.btn_load_image.setStyleSheet(cam_btn_style.format(bg="#FF9800", hover="#F57C00"))
        self.btn_load_image.setCursor(Qt.PointingHandCursor)
        
        button_layout.addWidget(self.btn_start_camera, 0, 0)
        button_layout.addWidget(self.btn_stop_camera, 0, 1)
        button_layout.addWidget(self.btn_capture, 1, 0)
        button_layout.addWidget(self.btn_load_image, 1, 1)
        
        layout.addWidget(button_widget)
        
        return panel
    
    def _create_right_panel(self) -> QScrollArea:
        """Create the right panel with DETECT button at TOP."""
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setMinimumWidth(350)
        
        # Content widget inside scroll area
        self.right_content = QWidget()
        
        layout = QVBoxLayout(self.right_content)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        
        # ═══════════════════════════════════════════════════════
        # 1. DETECT BRAILLE BUTTON (TOP OF RIGHT PANEL)
        # ═══════════════════════════════════════════════════════
        self.btn_process = QPushButton(">>> DETECT BRAILLE <<<")
        self.btn_process.setMinimumHeight(50)
        self.btn_process.setCursor(Qt.PointingHandCursor)
        self.btn_process.setFont(QFont("Arial", 14, QFont.Bold))
        self.btn_process.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #E91E63, stop:1 #9C27B0);
                color: white;
                border: none;
                border-radius: 10px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #C2185B, stop:1 #7B1FA2);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #AD1457, stop:1 #6A1B9A);
            }
            QPushButton:disabled {
                background-color: #555;
                color: #999;
            }
        """)
        layout.addWidget(self.btn_process)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(0)
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedHeight(5)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: none;
                border-radius: 2px;
                background-color: #2a2a3a;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #E91E63, stop:1 #9C27B0);
                border-radius: 2px;
            }
        """)
        layout.addWidget(self.progress_bar)
        
        # ═══════════════════════════════════════════════════════
        # 2. STATISTICS PANEL
        # ═══════════════════════════════════════════════════════
        self.stats_panel = StatisticsPanel()
        layout.addWidget(self.stats_panel)
        
        # ═══════════════════════════════════════════════════════
        # 3. CELL DISPLAY
        # ═══════════════════════════════════════════════════════
        self.cell_display = CellDisplayWidget()
        layout.addWidget(self.cell_display)
        
        # ═══════════════════════════════════════════════════════
        # 4. DETECTED TEXT SECTION
        # ═══════════════════════════════════════════════════════
        text_frame = QFrame()
        text_frame.setStyleSheet("""
            QFrame {
                background-color: #1e2a3a;
                border: 2px solid #ffd700;
                border-radius: 8px;
            }
        """)
        text_layout = QVBoxLayout(text_frame)
        text_layout.setContentsMargins(10, 8, 10, 8)
        text_layout.setSpacing(4)
        
        text_header = QLabel("[Text] Detected Text")
        text_header.setFont(QFont("Arial", 10, QFont.Bold))
        text_header.setStyleSheet("color: #ffd700; background: transparent; border: none;")
        text_header.setAlignment(Qt.AlignCenter)
        text_layout.addWidget(text_header)
        
        self.text_output = QTextEdit()
        self.text_output.setReadOnly(True)
        self.text_output.setPlaceholderText("Decoded Braille text will appear here...")
        self.text_output.setFont(QFont("Consolas", 12))
        self.text_output.setMinimumHeight(50)
        self.text_output.setMaximumHeight(90)
        self.text_output.setStyleSheet("""
            QTextEdit {
                background-color: #0a0a1a;
                color: #4CAF50;
                border: 1px solid #333;
                border-radius: 5px;
                padding: 6px;
            }
        """)
        text_layout.addWidget(self.text_output)
        
        self.detection_info_label = QLabel("")
        self.detection_info_label.setAlignment(Qt.AlignCenter)
        self.detection_info_label.setStyleSheet("color: #888; font-size: 9px; background: transparent; border: none;")
        text_layout.addWidget(self.detection_info_label)
        
        layout.addWidget(text_frame)
        
        # ═══════════════════════════════════════════════════════
        # 5. SPEECH CONTROL SECTION
        # ═══════════════════════════════════════════════════════
        speech_frame = QFrame()
        speech_frame.setStyleSheet("""
            QFrame {
                background-color: #1e2a3a;
                border: 1px solid #9C27B0;
                border-radius: 8px;
            }
        """)
        speech_layout = QVBoxLayout(speech_frame)
        speech_layout.setContentsMargins(10, 8, 10, 8)
        speech_layout.setSpacing(6)
        
        speech_header = QLabel("[Audio] Speech Control")
        speech_header.setFont(QFont("Arial", 10, QFont.Bold))
        speech_header.setStyleSheet("color: #ce93d8; background: transparent; border: none;")
        speech_layout.addWidget(speech_header)
        
        # Speed control row
        speed_row = QWidget()
        speed_row.setStyleSheet("background: transparent; border: none;")
        speed_layout_inner = QHBoxLayout(speed_row)
        speed_layout_inner.setContentsMargins(0, 0, 0, 0)
        speed_layout_inner.setSpacing(6)
        
        speed_label = QLabel("Speed:")
        speed_label.setStyleSheet("color: #ddd; background: transparent;")
        speed_label.setFixedWidth(42)
        speed_layout_inner.addWidget(speed_label)
        
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setMinimum(50)
        self.speed_slider.setMaximum(300)
        self.speed_slider.setValue(self.config.get_speech_rate())
        self.speed_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 5px;
                background: #333;
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: #9C27B0;
                width: 14px;
                margin: -4px 0;
                border-radius: 7px;
            }
            QSlider::sub-page:horizontal {
                background: #9C27B0;
                border-radius: 2px;
            }
        """)
        speed_layout_inner.addWidget(self.speed_slider, stretch=1)
        
        self.speed_spinbox = QSpinBox()
        self.speed_spinbox.setMinimum(50)
        self.speed_spinbox.setMaximum(300)
        self.speed_spinbox.setValue(self.config.get_speech_rate())
        self.speed_spinbox.setSuffix(" WPM")
        self.speed_spinbox.setFixedWidth(80)
        self.speed_spinbox.setStyleSheet("""
            QSpinBox {
                background-color: #2a2a3a;
                color: #ddd;
                border: 1px solid #555;
                border-radius: 4px;
                padding: 2px;
            }
        """)
        speed_layout_inner.addWidget(self.speed_spinbox)
        
        self.speed_slider.valueChanged.connect(self.speed_spinbox.setValue)
        self.speed_spinbox.valueChanged.connect(self.speed_slider.setValue)
        self.speed_slider.valueChanged.connect(self._on_speech_rate_changed)
        
        speech_layout.addWidget(speed_row)
        
        # Speech buttons row
        speech_btn_row = QWidget()
        speech_btn_row.setStyleSheet("background: transparent; border: none;")
        speech_btn_layout = QHBoxLayout(speech_btn_row)
        speech_btn_layout.setContentsMargins(0, 0, 0, 0)
        speech_btn_layout.setSpacing(6)
        
        self.btn_speak = QPushButton("[>] Speak")
        self.btn_speak.setMinimumHeight(30)
        self.btn_speak.setCursor(Qt.PointingHandCursor)
        self.btn_speak.setStyleSheet("""
            QPushButton {
                background-color: #9C27B0;
                color: white;
                border: none;
                border-radius: 5px;
                font-weight: bold;
                padding: 5px;
            }
            QPushButton:hover { background-color: #7B1FA2; }
            QPushButton:disabled { background-color: #444; color: #888; }
        """)
        speech_btn_layout.addWidget(self.btn_speak)
        
        self.btn_stop_speech = QPushButton("[X] Stop")
        self.btn_stop_speech.setMinimumHeight(30)
        self.btn_stop_speech.setEnabled(False)
        self.btn_stop_speech.setCursor(Qt.PointingHandCursor)
        self.btn_stop_speech.setStyleSheet("""
            QPushButton {
                background-color: #607D8B;
                color: white;
                border: none;
                border-radius: 5px;
                font-weight: bold;
                padding: 5px;
            }
            QPushButton:hover { background-color: #455A64; }
            QPushButton:disabled { background-color: #444; color: #888; }
        """)
        speech_btn_layout.addWidget(self.btn_stop_speech)
        
        speech_layout.addWidget(speech_btn_row)
        
        self.speech_status_label = QLabel("")
        self.speech_status_label.setAlignment(Qt.AlignCenter)
        self.speech_status_label.setStyleSheet("color: #888; font-size: 9px; background: transparent; border: none;")
        speech_layout.addWidget(self.speech_status_label)
        
        layout.addWidget(speech_frame)
        
        # ═══════════════════════════════════════════════════════
        # 6. EXPORT BUTTONS
        # ═══════════════════════════════════════════════════════
        export_frame = QFrame()
        export_frame.setStyleSheet("""
            QFrame {
                background-color: #1e2a3a;
                border: 1px solid #3a4a5a;
                border-radius: 8px;
            }
        """)
        export_layout = QVBoxLayout(export_frame)
        export_layout.setContentsMargins(10, 8, 10, 8)
        export_layout.setSpacing(6)
        
        export_header = QLabel("[Save] Export Options")
        export_header.setFont(QFont("Arial", 10, QFont.Bold))
        export_header.setStyleSheet("color: #aaa; background: transparent; border: none;")
        export_layout.addWidget(export_header)
        
        export_btn_row = QWidget()
        export_btn_row.setStyleSheet("background: transparent; border: none;")
        export_btn_layout = QHBoxLayout(export_btn_row)
        export_btn_layout.setContentsMargins(0, 0, 0, 0)
        export_btn_layout.setSpacing(6)
        
        export_btn_style = """
            QPushButton {
                background-color: #455A64;
                color: white;
                border: none;
                border-radius: 5px;
                font-weight: bold;
                padding: 7px;
                min-height: 26px;
            }
            QPushButton:hover { background-color: #546E7A; }
            QPushButton:disabled { background-color: #333; color: #666; }
        """
        
        self.btn_export_txt = QPushButton("TXT")
        self.btn_export_txt.setStyleSheet(export_btn_style)
        self.btn_export_txt.setCursor(Qt.PointingHandCursor)
        export_btn_layout.addWidget(self.btn_export_txt)
        
        self.btn_export_pdf = QPushButton("PDF")
        self.btn_export_pdf.setStyleSheet(export_btn_style)
        self.btn_export_pdf.setCursor(Qt.PointingHandCursor)
        export_btn_layout.addWidget(self.btn_export_pdf)
        
        self.btn_export_csv = QPushButton("CSV")
        self.btn_export_csv.setStyleSheet(export_btn_style)
        self.btn_export_csv.setCursor(Qt.PointingHandCursor)
        export_btn_layout.addWidget(self.btn_export_csv)
        
        export_layout.addWidget(export_btn_row)
        layout.addWidget(export_frame)
        
        # Add stretch to push everything up
        layout.addStretch()
        
        scroll_area.setWidget(self.right_content)
        return scroll_area
    
    def _connect_signals(self) -> None:
        """Connect all signal handlers."""
        # Menu actions
        self.open_action.triggered.connect(self._on_open_image)
        self.start_camera_action.triggered.connect(self._on_start_camera)
        self.stop_camera_action.triggered.connect(self._on_stop_camera)
        self.capture_action.triggered.connect(self._on_capture_frame)
        self.speak_action.triggered.connect(self._on_speak_text)
        self.stop_speech_action.triggered.connect(self._on_stop_speech)
        
        # Zoom menu actions
        self.zoom_in_action.triggered.connect(self._on_zoom_in)
        self.zoom_out_action.triggered.connect(self._on_zoom_out)
        self.zoom_reset_action.triggered.connect(self._on_zoom_reset)
        self.fit_height_action.triggered.connect(self._on_fit_height)
        self.fit_width_action.triggered.connect(self._on_fit_width)
        self.fit_window_action.triggered.connect(self._on_fit_window)
        self.toggle_theme_action.triggered.connect(self._toggle_theme)
        
        # Export actions
        self.export_txt_action.triggered.connect(lambda: self._on_export("txt"))
        self.export_pdf_action.triggered.connect(lambda: self._on_export("pdf"))
        self.export_csv_action.triggered.connect(lambda: self._on_export("csv"))
        self.export_all_action.triggered.connect(self._on_export_all)
        self.open_output_action.triggered.connect(self._on_open_output_folder)
        
        # Tools actions
        self.batch_action.triggered.connect(self._on_batch_processing)
        self.settings_action.triggered.connect(self._on_settings)
        
        # Test action
        self.run_tests_action.triggered.connect(self._on_run_tests)
        
        # Help actions
        self.help_guide_action.triggered.connect(self._on_show_help_guide)
        self.info_action.triggered.connect(self._on_show_info)
        
        # Buttons
        self.btn_load_image.clicked.connect(self._on_open_image)
        self.btn_start_camera.clicked.connect(self._on_start_camera)
        self.btn_stop_camera.clicked.connect(self._on_stop_camera)
        self.btn_capture.clicked.connect(self._on_capture_frame)
        self.btn_process.clicked.connect(self._on_process_image)
        self.btn_speak.clicked.connect(self._on_speak_text)
        self.btn_stop_speech.clicked.connect(self._on_stop_speech)
        self.btn_export_txt.clicked.connect(lambda: self._on_export("txt"))
        self.btn_export_pdf.clicked.connect(lambda: self._on_export("pdf"))
        self.btn_export_csv.clicked.connect(lambda: self._on_export("csv"))
        
        # Zoom buttons
        self.btn_zoom_in.clicked.connect(self._on_zoom_in)
        self.btn_zoom_out.clicked.connect(self._on_zoom_out)
        self.btn_zoom_reset.clicked.connect(self._on_zoom_reset)
        self.btn_fit_height.clicked.connect(self._on_fit_height)
        self.btn_fit_window.clicked.connect(self._on_fit_window)
        
        # Theme button
        self.theme_btn.clicked.connect(self._toggle_theme)
        
        # Speech controller signals
        self.speech_controller.speech_started.connect(self._on_speech_started)
        self.speech_controller.speech_finished.connect(self._on_speech_finished)
        self.speech_controller.speech_error.connect(self._on_speech_error)
    
    def _update_button_states(self) -> None:
        """Update all button states based on current application state."""
        camera_running = self.image_display.is_camera_active()
        self.btn_start_camera.setEnabled(not camera_running)
        self.btn_stop_camera.setEnabled(camera_running)
        self.btn_capture.setEnabled(camera_running)
        self.start_camera_action.setEnabled(not camera_running)
        self.stop_camera_action.setEnabled(camera_running)
        self.capture_action.setEnabled(camera_running)
        
        has_text = bool(self.text_output.toPlainText().strip())
        valid_text = has_text and self.text_output.toPlainText().strip() != "(No Braille text detected)"
        
        self.btn_speak.setEnabled(valid_text and not self._is_speaking)
        self.btn_stop_speech.setEnabled(self._is_speaking)
        self.speak_action.setEnabled(valid_text and not self._is_speaking)
        self.stop_speech_action.setEnabled(self._is_speaking)
        
        self.btn_export_txt.setEnabled(valid_text)
        self.btn_export_pdf.setEnabled(valid_text and self.export_handler.pdf_available)
        self.btn_export_csv.setEnabled(valid_text)
        self.export_txt_action.setEnabled(valid_text)
        self.export_pdf_action.setEnabled(valid_text and self.export_handler.pdf_available)
        self.export_csv_action.setEnabled(valid_text)
        self.export_all_action.setEnabled(valid_text)
        
        self._update_zoom_label()
    
    def _update_zoom_label(self) -> None:
        """Update the zoom percentage label."""
        zoom_percent = self.image_display.get_zoom_percent()
        self.zoom_label.setText(f"{zoom_percent}%")
    
    # ═══════════════════════════════════════════════════════════
    # ZOOM EVENT HANDLERS
    # ═══════════════════════════════════════════════════════════
    
    def _on_zoom_in(self) -> None:
        self.image_display.zoom_in()
        self._update_zoom_label()
    
    def _on_zoom_out(self) -> None:
        self.image_display.zoom_out()
        self._update_zoom_label()
    
    def _on_zoom_reset(self) -> None:
        self.image_display.reset_zoom()
        self._update_zoom_label()
    
    def _on_fit_height(self) -> None:
        self.image_display.fit_to_height()
        self._update_zoom_label()
    
    def _on_fit_width(self) -> None:
        self.image_display.fit_to_width()
        self._update_zoom_label()
    
    def _on_fit_window(self) -> None:
        self.image_display.fit_to_window()
        self._update_zoom_label()
    
    # ═══════════════════════════════════════════════════════════
    # HELP AND INFO HANDLERS
    # ═══════════════════════════════════════════════════════════
    
    def _on_show_help_guide(self) -> None:
        dialog = HelpGuideDialog(self)
        dialog.exec_()
    
    def _on_show_info(self) -> None:
        dialog = AnimatedInfoDialog(self)
        dialog.exec_()
    
    def _on_run_tests(self) -> None:
        dialog = TestRunnerDialog(self)
        dialog.exec_()
    
    # ═══════════════════════════════════════════════════════════
    # CAMERA AND IMAGE HANDLERS
    # ═══════════════════════════════════════════════════════════
    
    def _on_start_camera(self) -> None:
        self.logger.info("Starting camera...")
        self.status_bar.showMessage("Starting camera...")
        
        self.text_output.clear()
        self.detection_info_label.setText("")
        self.stats_panel.clear_stats()
        self.cell_display.clear_cells()
        self.current_image = None
        self.current_image_path = None
        
        camera_index = self.config.get("camera_index", 0)
        
        if self.image_display.start_camera(camera_index):
            self._camera_active = True
            self._update_button_states()
            self.image_info_label.setText("[CAM] Camera active - Live preview")
            self.image_info_label.setStyleSheet("color: #4CAF50; font-size: 10px; background: transparent; border: none;")
            self.status_bar.showMessage("Camera running - Press 'Capture' to take a photo")
        else:
            self.status_bar.showMessage("Failed to start camera")
            QMessageBox.warning(self, "Camera Error",
                "Failed to start camera.\n\nPlease check:\n"
                "- Camera is connected\n"
                "- Camera is not in use\n"
                "- Camera drivers are installed")
    
    def _on_stop_camera(self) -> None:
        self.image_display.stop_camera()
        self._camera_active = False
        self._update_button_states()
        self.image_info_label.setText("Camera stopped")
        colors = self._get_theme_colors()
        self.image_info_label.setStyleSheet(f"color: {colors['text_muted']}; font-size: 10px; background: transparent; border: none;")
        self.status_bar.showMessage("Camera stopped")
    
    def _on_capture_frame(self) -> None:
        frame = self.image_display.capture_current_frame()
        
        if frame is not None:
            self.current_image = frame.copy()
            self.current_image_path = None
            self._on_stop_camera()
            
            self.image_display.set_image_from_numpy(self.current_image, fit_to_height=True)
            self._update_zoom_label()
            
            h, w = self.current_image.shape[:2]
            self.image_info_label.setText(f"[IMG] Captured | {w} x {h}")
            self.image_info_label.setStyleSheet("color: #2196F3; font-size: 10px; background: transparent; border: none;")
            self.status_bar.showMessage("Frame captured - Ready for detection")
        else:
            self.status_bar.showMessage("Failed to capture frame")
    
    def _on_open_image(self) -> None:
        if self.image_display.is_camera_active():
            self._on_stop_camera()
        
        last_dir = self.config.get("last_image_directory", str(Path.cwd()))
        
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Braille Image", last_dir, self.SUPPORTED_IMAGE_FORMATS)
        
        if file_path:
            self._load_image(file_path)
    
    def _load_image(self, file_path: str) -> None:
        self.config.set("last_image_directory", str(Path(file_path).parent))
        
        if self.image_processor.load_image(file_path):
            self.current_image_path = file_path
            self.current_image = self.image_processor.get_original_image()
            
            self.image_display.set_image_from_numpy(self.current_image, fit_to_height=True)
            self._update_zoom_label()
            
            if self.current_image is not None:
                h, w = self.current_image.shape[:2]
                filename = Path(file_path).name
                if len(filename) > 20:
                    filename = filename[:17] + "..."
                self.image_info_label.setText(f"[FILE] {filename} | {w} x {h}")
                self.image_info_label.setStyleSheet("color: #4CAF50; font-size: 10px; background: transparent; border: none;")
            
            self.text_output.clear()
            self.detection_info_label.setText("")
            self.stats_panel.clear_stats()
            self.cell_display.clear_cells()
            self.last_detection_result = None
            self._update_button_states()
            self.status_bar.showMessage(f"Image loaded: {Path(file_path).name}")
        else:
            QMessageBox.warning(self, "Load Error", f"Failed to load image:\n{file_path}")
    
    # ═══════════════════════════════════════════════════════════
    # DETECTION HANDLERS
    # ═══════════════════════════════════════════════════════════
    
    def _on_process_image(self) -> None:
        if self.current_image is None:
            QMessageBox.information(self, "No Image",
                "Please load an image or capture from camera first.")
            return
        
        self.status_bar.showMessage("Detecting Braille patterns...")
        self.btn_process.setEnabled(False)
        self.progress_bar.setVisible(True)
        
        self.stats_panel.clear_stats()
        self.cell_display.clear_cells()
        
        self.image_processor.set_image(self.current_image)
        self.image_processor.process_image()
        processed_image = self.image_processor.get_grayscale_image()
        
        if processed_image is None:
            processed_image = self.current_image
        
        self.detection_worker = DetectionWorker(self.braille_decoder, processed_image)
        self.detection_worker.finished.connect(self._on_detection_finished)
        self.detection_worker.error.connect(self._on_detection_error)
        self.detection_worker.progress.connect(self._on_detection_progress)
        self.detection_worker.start()
    
    def _on_detection_progress(self, message: str) -> None:
        self.status_bar.showMessage(f"[...] {message}")
    
    def _on_detection_finished(self, result: BrailleDetectionResult) -> None:
        self.last_detection_result = result
        self.progress_bar.setVisible(False)
        self.btn_process.setEnabled(True)
        
        stats = self.braille_decoder.get_stats()
        self.stats_panel.update_stats(stats)
        self.cell_display.update_from_result(result)
        
        if result.text:
            self.text_output.setText(result.text)
            self.text_output.setStyleSheet("""
                QTextEdit {
                    background-color: #0a0a1a;
                    color: #4CAF50;
                    border: 2px solid #4CAF50;
                    border-radius: 5px;
                    padding: 6px;
                    font-size: 13px;
                }
            """)
        else:
            self.text_output.setText("(No Braille text detected)")
            self.text_output.setStyleSheet("""
                QTextEdit {
                    background-color: #0a0a1a;
                    color: #888;
                    font-style: italic;
                    border: 1px solid #444;
                    border-radius: 5px;
                    padding: 6px;
                }
            """)
        
        self.detection_info_label.setText(
            f"[OK] Cells: {result.total_cells} | "
            f"Confidence: {result.confidence * 100:.1f}% | "
            f"Time: {result.processing_time_ms:.0f}ms"
        )
        self.detection_info_label.setStyleSheet("color: #81c784; font-size: 9px; background: transparent; border: none;")
        
        debug_image = self.braille_decoder.get_debug_image()
        if debug_image is not None:
            self.image_display.set_image_from_numpy(debug_image, fit_to_height=True)
            self._update_zoom_label()
        
        self._update_button_states()
        
        if result.text:
            self.status_bar.showMessage(f"[OK] Found {result.total_cells} cells -> \"{result.text}\"")
        else:
            self.status_bar.showMessage("[!] No Braille patterns detected")
    
    def _on_detection_error(self, error_msg: str) -> None:
        self.progress_bar.setVisible(False)
        self.btn_process.setEnabled(True)
        self.stats_panel.clear_stats()
        self.status_bar.showMessage("[X] Detection failed")
        QMessageBox.critical(self, "Detection Error", f"Error:\n\n{error_msg}")
    
    # ═══════════════════════════════════════════════════════════
    # SPEECH HANDLERS
    # ═══════════════════════════════════════════════════════════
    
    def _on_speech_rate_changed(self, value: int) -> None:
        self.config.set_speech_rate(value)
        self.speech_controller.set_rate(value)
    
    def _on_speak_text(self) -> None:
        text = self.text_output.toPlainText().strip()
        if not text or text == "(No Braille text detected)":
            QMessageBox.information(self, "No Text", "No text to speak.")
            return
        
        self.speech_controller.set_rate(self.speed_slider.value())
        self.speech_controller.speak(text)
    
    def _on_stop_speech(self) -> None:
        self.speech_controller.stop()
    
    def _on_speech_started(self) -> None:
        self._is_speaking = True
        self._update_button_states()
        self.speech_status_label.setText("[>] Speaking...")
        self.speech_status_label.setStyleSheet("color: #ce93d8; font-size: 9px; background: transparent; border: none;")
        self.status_bar.showMessage("[>] Speaking text...")
    
    def _on_speech_finished(self) -> None:
        self._is_speaking = False
        self._update_button_states()
        self.speech_status_label.setText("")
        self.status_bar.showMessage("Speech complete")
    
    def _on_speech_error(self, error_msg: str) -> None:
        self._is_speaking = False
        self._update_button_states()
        self.speech_status_label.setText("[!] Error")
        self.speech_status_label.setStyleSheet("color: #e57373; font-size: 9px; background: transparent; border: none;")
    
    # ═══════════════════════════════════════════════════════════
    # EXPORT HANDLERS
    # ═══════════════════════════════════════════════════════════
    
    def _get_cells_data(self) -> Optional[List[Dict[str, Any]]]:
        if not self.last_detection_result:
            return None
        
        return [{
            'character': cell.character,
            'dots': cell.dots,
            'x': cell.x,
            'y': cell.y,
            'width': cell.width,
            'height': cell.height,
            'confidence': cell.confidence,
        } for cell in self.last_detection_result.cells]
    
    def _get_source_filename(self) -> str:
        if self.current_image_path:
            return Path(self.current_image_path).name
        return "Camera Capture"
    
    def _on_export(self, format_type: str) -> None:
        text = self.text_output.toPlainText().strip()
        if not text or text == "(No Braille text detected)":
            QMessageBox.information(self, "No Text", "No text to export.")
            return
        
        output_dir = str(self.export_handler.get_output_directory())
        default_name = f"braille_export.{format_type}"
        
        filter_map = {
            'txt': "Text Files (*.txt)",
            'pdf': "PDF Files (*.pdf)",
            'csv': "CSV Files (*.csv)",
        }
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, f"Export as {format_type.upper()}",
            str(Path(output_dir) / default_name),
            filter_map.get(format_type, "All Files (*)")
        )
        
        if not file_path:
            return
        
        source_file = self._get_source_filename()
        cells_data = self._get_cells_data()
        stats = self.braille_decoder.get_stats()
        
        try:
            if format_type == 'txt':
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write("=" * 60 + "\n")
                    f.write("BRAILLE READER - EXPORTED TEXT\n")
                    f.write("=" * 60 + "\n")
                    f.write(f"Source: {source_file}\n")
                    if stats:
                        f.write(f"Dots: {stats.dots_detected} | Cells: {stats.cells_found} | Words: {stats.words_detected}\n")
                    f.write("=" * 60 + "\n\n")
                    f.write(text + "\n")
                    
            elif format_type == 'pdf':
                from fpdf import FPDF
                from fpdf.enums import XPos, YPos
                
                pdf = FPDF()
                pdf.set_auto_page_break(auto=True, margin=15)
                pdf.add_page()
                pdf.set_font('Helvetica', 'B', 16)
                pdf.cell(0, 10, "Braille Reader Export", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C')
                pdf.ln(5)
                pdf.set_font('Helvetica', '', 10)
                pdf.cell(0, 6, f"Source: {source_file}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                if stats:
                    pdf.cell(0, 6, f"Dots: {stats.dots_detected} | Cells: {stats.cells_found}",
                             new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                pdf.ln(10)
                pdf.set_font('Courier', '', 12)
                for line in text.split('\n'):
                    pdf.multi_cell(0, 6, line if line else " ")
                pdf.output(file_path)
                
            elif format_type == 'csv':
                import csv
                with open(file_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(["# Braille Reader Export"])
                    writer.writerow(["# Source", source_file])
                    if stats:
                        writer.writerow(["# Dots", stats.dots_detected])
                        writer.writerow(["# Cells", stats.cells_found])
                    writer.writerow([])
                    writer.writerow(["FULL_TEXT"])
                    writer.writerow([text])
                    if cells_data:
                        writer.writerow([])
                        writer.writerow(["Cell", "Character", "Dots", "Confidence"])
                        for i, cell in enumerate(cells_data):
                            writer.writerow([i + 1, cell['character'], str(cell['dots']), f"{cell['confidence']*100:.1f}%"])
            
            self.status_bar.showMessage(f"[OK] Exported to {Path(file_path).name}")
            
            reply = QMessageBox.question(self, "Export Successful",
                f"Exported to:\n{file_path}\n\nOpen the file?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            
            if reply == QMessageBox.Yes:
                QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))
                
        except Exception as e:
            QMessageBox.warning(self, "Export Failed", f"Failed to export:\n{e}")
    
    def _on_export_all(self) -> None:
        text = self.text_output.toPlainText().strip()
        if not text or text == "(No Braille text detected)":
            QMessageBox.information(self, "No Text", "No text to export.")
            return
        
        source_file = self._get_source_filename()
        cells_data = self._get_cells_data()
        
        results = self.export_handler.export_all(
            text, cells_data=cells_data,
            base_filename="braille_export",
            source_file=source_file
        )
        
        success_list = [f"{'[OK]' if path else '[X]'} {fmt.upper()}: {Path(path).name if path else 'Failed'}"
                       for fmt, path in results.items()]
        
        QMessageBox.information(self, "Export Complete",
            "Export Results:\n\n" + "\n".join(success_list) +
            f"\n\nOutput folder:\n{self.export_handler.get_output_directory()}")
        self.status_bar.showMessage("[OK] Export complete")
    
    def _on_open_output_folder(self) -> None:
        output_dir = self.export_handler.get_output_directory()
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(output_dir)))
    
    # ═══════════════════════════════════════════════════════════
    # TOOLS HANDLERS
    # ═══════════════════════════════════════════════════════════
    
    def _on_batch_processing(self) -> None:
        dialog = BatchDialog(self)
        dialog.exec_()
    
    def _on_settings(self) -> None:
        dialog = SettingsDialog(self)
        if dialog.exec_():
            self.speed_slider.setValue(self.config.get_speech_rate())
            self.speed_spinbox.setValue(self.config.get_speech_rate())
    
    # ═══════════════════════════════════════════════════════════
    # WINDOW EVENTS
    # ═══════════════════════════════════════════════════════════
    
    def get_detected_text(self) -> str:
        if self.last_detection_result:
            return self.last_detection_result.text
        return ""
    
    def resizeEvent(self, event) -> None:
        """Handle window resize."""
        super().resizeEvent(event)
    
    def closeEvent(self, event) -> None:
        """Handle window close event."""
        if self._is_speaking:
            self.speech_controller.stop()
        self.speech_controller.cleanup()
        
        if self.image_display.is_camera_active():
            self.image_display.stop_camera()
        
        if self.detection_worker and self.detection_worker.isRunning():
            self.detection_worker.terminate()
            self.detection_worker.wait()
        
        self.config.set("window_width", self.width(), save=False)
        self.config.set("window_height", self.height(), save=True)
        
        event.accept()


# ═══════════════════════════════════════════════════════════════
# END OF FILE
# ═══════════════════════════════════════════════════════════════