# ═══════════════════════════════════════════════════════════════
# FILE: braille_reader/src/main.py
# Braille Reader - Main Entry Point
# Cross-platform compatible (Windows 10 & Raspberry Pi OS)
# ═══════════════════════════════════════════════════════════════

"""
Main Entry Point
Launches the Braille Reader GUI application.
"""

import sys
import os
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

from src.utils.logger import get_logger
from src.utils.config import get_config
from src.gui.main_window import MainWindow


def main():
    """Main function to start the Braille Reader application."""
    
    # Initialize logger
    logger = get_logger()
    
    logger.section("BRAILLE READER APPLICATION STARTING")
    
    # Initialize config
    config = get_config()
    logger.info(f"Platform: {config.get_platform()}")
    logger.info(f"Is Raspberry Pi: {config.is_raspberry_pi()}")
    
    # Enable High DPI scaling for Windows
    if hasattr(Qt, 'AA_EnableHighDpiScaling'):
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, 'AA_UseHighDpiPixmaps'):
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    # Create Qt application
    app = QApplication(sys.argv)
    app.setApplicationName(config.get("app_name"))
    app.setApplicationVersion(config.get("version"))
    
    # Set application style
    app.setStyle("Fusion")
    
    logger.info("Qt application created")
    
    # Create and show main window
    logger.subsection("Creating Main Window")
    window = MainWindow()
    window.show()
    
    logger.success("Main window displayed")
    logger.section("APPLICATION READY")
    
    # Run the application
    exit_code = app.exec_()
    
    logger.info(f"Application exited with code: {exit_code}")
    
    return exit_code


if __name__ == "__main__":
    sys.exit(main())

# ═══════════════════════════════════════════════════════════════
# END OF FILE: braille_reader/src/main.py
# ═══════════════════════════════════════════════════════════════ 
