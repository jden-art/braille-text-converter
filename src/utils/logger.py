# ═══════════════════════════════════════════════════════════════
# FILE: braille_reader/src/utils/logger.py
# Braille Reader - Logging Utility with Color Support
# Cross-platform compatible (Windows 10 & Raspberry Pi OS)
# ═══════════════════════════════════════════════════════════════

"""
Logger Module
Provides formatted console logging with COLOR support and file logging.
All logs are displayed in the terminal with timestamps, log levels, and colors.
"""

import logging
import os
import sys
from datetime import datetime
from pathlib import Path

# Import colorama for cross-platform color support
try:
    from colorama import init, Fore, Back, Style
    # Initialize colorama (required for Windows CMD)
    init(autoreset=True)
    COLORAMA_AVAILABLE = True
except ImportError:
    COLORAMA_AVAILABLE = False
    print("Warning: colorama not installed. Colors disabled. Run: pip install colorama")


class ColoredFormatter(logging.Formatter):
    """
    Custom formatter that adds colors to log messages.
    Works on both Windows CMD and Linux terminals.
    """
    
    # Color mappings for different log levels
    if COLORAMA_AVAILABLE:
        LEVEL_COLORS = {
            logging.DEBUG: Fore.CYAN,
            logging.INFO: Fore.WHITE,
            logging.WARNING: Fore.YELLOW,
            logging.ERROR: Fore.RED,
            logging.CRITICAL: Fore.WHITE + Back.RED,
        }
        
        # Special colors for custom messages
        SUCCESS_COLOR = Fore.GREEN + Style.BRIGHT
        SECTION_COLOR = Fore.MAGENTA + Style.BRIGHT
        STEP_COLOR = Fore.CYAN + Style.BRIGHT
        RESET = Style.RESET_ALL
    else:
        LEVEL_COLORS = {}
        SUCCESS_COLOR = ""
        SECTION_COLOR = ""
        STEP_COLOR = ""
        RESET = ""
    
    def __init__(self, fmt: str, datefmt: str = None):
        """Initialize the colored formatter."""
        super().__init__(fmt, datefmt)
    
    def format(self, record: logging.LogRecord) -> str:
        """Format the log record with colors."""
        # Save original values
        original_msg = record.msg
        original_levelname = record.levelname
        
        # Get color for this level
        if COLORAMA_AVAILABLE:
            color = self.LEVEL_COLORS.get(record.levelno, Fore.WHITE)
            
            # Check for special message types
            msg_str = str(record.msg)
            
            if "SUCCESS" in msg_str or "✓" in msg_str or "✅" in msg_str:
                color = self.SUCCESS_COLOR
            elif "═══" in msg_str or "───" in msg_str:
                color = self.SECTION_COLOR
            elif msg_str.startswith("[Step"):
                color = self.STEP_COLOR
            
            # Apply color to level name
            level_color = self.LEVEL_COLORS.get(record.levelno, Fore.WHITE)
            record.levelname = f"{level_color}{record.levelname}{self.RESET}"
            
            # Apply color to message
            record.msg = f"{color}{record.msg}{self.RESET}"
        
        # Format the record
        formatted = super().format(record)
        
        # Restore original values
        record.msg = original_msg
        record.levelname = original_levelname
        
        return formatted


class BrailleLogger:
    """
    Custom logger class for the Braille Reader application.
    Outputs colored logs to terminal and plain logs to file.
    """
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        """Singleton pattern to ensure only one logger instance."""
        if cls._instance is None:
            cls._instance = super(BrailleLogger, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize the logger with console and file handlers."""
        if BrailleLogger._initialized:
            return
        
        BrailleLogger._initialized = True
        
        # Create logger
        self.logger = logging.getLogger("BrailleReader")
        self.logger.setLevel(logging.DEBUG)
        self.logger.handlers = []  # Clear any existing handlers
        
        # Create formatters
        # Colored formatter for console
        console_format = ColoredFormatter(
            fmt="%(asctime)s │ %(levelname)-8s │ %(message)s",
            datefmt="%H:%M:%S"
        )
        
        # Plain formatter for file
        file_format = logging.Formatter(
            fmt="%(asctime)s │ %(levelname)-8s │ %(filename)s:%(lineno)d │ %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        
        # Console handler (terminal output with colors)
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.DEBUG)
        console_handler.setFormatter(console_format)
        self.logger.addHandler(console_handler)
        
        # File handler (plain text)
        log_dir = self._get_log_directory()
        log_filename = f"braille_reader_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        log_path = log_dir / log_filename
        
        try:
            file_handler = logging.FileHandler(log_path, encoding='utf-8')
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(file_format)
            self.logger.addHandler(file_handler)
            self.log_file_path = log_path
        except Exception as e:
            self.logger.warning(f"Could not create log file: {e}")
            self.log_file_path = None
    
    def _get_log_directory(self) -> Path:
        """Get or create the logs directory."""
        # Get the project root directory
        current_file = Path(__file__).resolve()
        project_root = current_file.parent.parent.parent.parent
        log_dir = project_root / "logs"
        
        # Create logs directory if it doesn't exist
        log_dir.mkdir(parents=True, exist_ok=True)
        
        return log_dir
    
    def debug(self, message: str) -> None:
        """Log a debug message."""
        self.logger.debug(message)
    
    def info(self, message: str) -> None:
        """Log an info message."""
        self.logger.info(message)
    
    def warning(self, message: str) -> None:
        """Log a warning message."""
        self.logger.warning(f"⚠️  {message}")
    
    def error(self, message: str) -> None:
        """Log an error message."""
        self.logger.error(f"❌ {message}")
    
    def critical(self, message: str) -> None:
        """Log a critical message."""
        self.logger.critical(f"� CRITICAL: {message}")
    
    def section(self, title: str) -> None:
        """Log a section header for visual separation."""
        separator = "═" * 60
        self.logger.info(separator)
        self.logger.info(f"  {title.upper()}")
        self.logger.info(separator)
    
    def subsection(self, title: str) -> None:
        """Log a subsection header."""
        self.logger.info(f"── {title} ──")
    
    def success(self, message: str) -> None:
        """Log a success message (using INFO level with prefix)."""
        self.logger.info(f"✅ SUCCESS: {message}")
    
    def step(self, step_number: int, message: str) -> None:
        """Log a numbered step."""
        self.logger.info(f"[Step {step_number}] {message}")
    
    def progress(self, current: int, total: int, message: str = "") -> None:
        """Log a progress indicator."""
        percentage = (current / total) * 100 if total > 0 else 0
        bar_length = 20
        filled_length = int(bar_length * current // total) if total > 0 else 0
        bar = "█" * filled_length + "░" * (bar_length - filled_length)
        self.logger.info(f"[{bar}] {percentage:5.1f}% {message}")
    
    def result(self, label: str, value: str) -> None:
        """Log a result with label and value."""
        self.logger.info(f"� {label}: {value}")


# Global logger instance
_logger_instance = None


def get_logger() -> BrailleLogger:
    """
    Get the global logger instance.
    
    Returns:
        BrailleLogger: The singleton logger instance.
    """
    global _logger_instance
    if _logger_instance is None:
        _logger_instance = BrailleLogger()
    return _logger_instance


# Convenience functions for quick logging
def log_debug(message: str) -> None:
    """Quick debug log."""
    get_logger().debug(message)


def log_info(message: str) -> None:
    """Quick info log."""
    get_logger().info(message)


def log_warning(message: str) -> None:
    """Quick warning log."""
    get_logger().warning(message)


def log_error(message: str) -> None:
    """Quick error log."""
    get_logger().error(message)


def log_critical(message: str) -> None:
    """Quick critical log."""
    get_logger().critical(message)


# Test function
def test_logger() -> None:
    """Test the logger functionality with colors."""
    logger = get_logger()
    
    logger.section("Logger Test Started")
    
    logger.debug("This is a DEBUG message (cyan)")
    logger.info("This is an INFO message (white)")
    logger.warning("This is a WARNING message (yellow)")
    logger.error("This is an ERROR message (red)")
    
    logger.subsection("Testing Special Formats")
    
    logger.step(1, "This is step 1")
    logger.step(2, "This is step 2")
    logger.step(3, "This is step 3")
    
    logger.success("This is a SUCCESS message (green)")
    
    logger.subsection("Testing Progress Bar")
    
    for i in range(0, 101, 25):
        logger.progress(i, 100, f"Processing...")
    
    logger.result("Total Items", "42")
    logger.result("Success Rate", "98.5%")
    
    logger.section("Logger Test Complete")
    
    print(f"\n� Log file created at: {logger.log_file_path}")
    print(f"� Color support: {'ENABLED' if COLORAMA_AVAILABLE else 'DISABLED'}")


if __name__ == "__main__":
    test_logger()

# ═══════════════════════════════════════════════════════════════
# END OF FILE: braille_reader/src/utils/logger.py
# ═══════════════════════════════════════════════════════════════