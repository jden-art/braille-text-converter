# ═══════════════════════════════════════════════════════════════
# FILE: braille_reader/src/gui/speech_worker.py
# Braille Reader - Speech Worker Thread for GUI (FIXED)
# Cross-platform compatible (Windows 10 & Raspberry Pi OS)
# ═══════════════════════════════════════════════════════════════

"""
Speech Worker Module (FIXED)
Provides Qt-compatible thread worker for speech synthesis.
FIX: Recreates engine for each speech request to avoid pyttsx3 bug.
"""

import sys
from pathlib import Path
from typing import Optional
import time

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from PyQt5.QtCore import QObject, QThread, pyqtSignal, pyqtSlot, QMutex, QWaitCondition

try:
    import pyttsx3
except ImportError:
    print("ERROR: pyttsx3 not installed. Run: pip install pyttsx3")
    pyttsx3 = None

from src.utils.logger import get_logger
from src.utils.config import get_config


class SpeechWorker(QObject):
    """
    Speech worker that runs in a separate thread.
    FIXED: Creates a fresh engine for each speech request.
    """
    
    # Signals
    started = pyqtSignal()
    finished = pyqtSignal()
    error = pyqtSignal(str)
    progress = pyqtSignal(str)
    
    def __init__(self):
        """Initialize the speech worker."""
        super().__init__()
        
        self.logger = get_logger()
        self.config = get_config()
        
        self._is_speaking = False
        self._should_stop = False
        self._current_text = ""
        self._mutex = QMutex()
    
    def _create_engine(self) -> Optional[pyttsx3.Engine]:
        """
        Create a fresh speech engine instance.
        This fixes the pyttsx3 bug where engine stops working after first use.
        
        Returns:
            New pyttsx3 engine or None on failure.
        """
        try:
            engine = pyttsx3.init()
            
            # Set properties from config
            rate = self.config.get_speech_rate()
            volume = self.config.get("speech_volume", 1.0)
            
            engine.setProperty('rate', rate)
            engine.setProperty('volume', volume)
            
            self.logger.debug(f"Speech engine created: rate={rate}, volume={volume}")
            return engine
            
        except Exception as e:
            self.logger.error(f"Failed to create speech engine: {e}")
            return None
    
    @pyqtSlot(str)
    def speak(self, text: str) -> None:
        """
        Speak the given text.
        Creates a fresh engine each time to avoid pyttsx3 issues.
        
        Args:
            text: Text to speak.
        """
        if not text or not text.strip():
            self.finished.emit()
            return
        
        text = text.strip()
        
        self._mutex.lock()
        self._should_stop = False
        self._current_text = text
        self._is_speaking = True
        self._mutex.unlock()
        
        # Create fresh engine for this speech request
        engine = self._create_engine()
        
        if engine is None:
            self.error.emit("Speech engine not available")
            self._is_speaking = False
            self.finished.emit()
            return
        
        try:
            self.started.emit()
            self.progress.emit(f"Speaking: {text[:30]}...")
            
            self.logger.info(f"� Speaking: \"{text[:50]}{'...' if len(text) > 50 else ''}\"")
            
            # Speak the text
            engine.say(text)
            engine.runAndWait()
            
            # Check if we were asked to stop
            self._mutex.lock()
            was_stopped = self._should_stop
            self._mutex.unlock()
            
            if not was_stopped:
                self.logger.debug("Speech completed normally")
            else:
                self.logger.debug("Speech was stopped")
            
        except Exception as e:
            self.logger.error(f"Speech error: {e}")
            self.error.emit(str(e))
        
        finally:
            # Always cleanup engine
            try:
                engine.stop()
            except Exception:
                pass
            
            del engine
            
            self._is_speaking = False
            self.finished.emit()
    
    @pyqtSlot()
    def stop(self) -> None:
        """Stop current speech."""
        self._mutex.lock()
        self._should_stop = True
        self._mutex.unlock()
        
        self._is_speaking = False
        self.logger.debug("Speech stop requested")
    
    def is_speaking(self) -> bool:
        """Check if currently speaking."""
        return self._is_speaking
    
    def cleanup(self) -> None:
        """Clean up resources."""
        self.stop()


class SpeechController(QObject):
    """
    Controller for managing speech in the main GUI thread.
    Handles thread creation and communication.
    """
    
    # Signals for GUI updates
    speech_started = pyqtSignal()
    speech_finished = pyqtSignal()
    speech_error = pyqtSignal(str)
    speech_progress = pyqtSignal(str)
    
    def __init__(self, parent=None):
        """Initialize the speech controller."""
        super().__init__(parent)
        
        self.logger = get_logger()
        self.config = get_config()
        
        # Create worker and thread
        self._thread: Optional[QThread] = None
        self._worker: Optional[SpeechWorker] = None
        self._is_speaking = False
        
        self._setup_worker()
        
        self.logger.debug("SpeechController initialized")
    
    def _setup_worker(self) -> None:
        """Setup the worker thread."""
        self._thread = QThread()
        self._worker = SpeechWorker()
        
        # Move worker to thread
        self._worker.moveToThread(self._thread)
        
        # Connect signals
        self._worker.started.connect(self._on_started)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.progress.connect(self._on_progress)
        
        # Start thread
        self._thread.start()
    
    def speak(self, text: str) -> None:
        """
        Speak the given text.
        
        Args:
            text: Text to speak.
        """
        if not text:
            return
        
        if self._is_speaking:
            self.stop()
            # Wait a moment for the previous speech to stop
            time.sleep(0.1)
        
        # Use QMetaObject.invokeMethod for thread-safe call
        from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
        QMetaObject.invokeMethod(
            self._worker, "speak",
            Qt.QueuedConnection,
            Q_ARG(str, text)
        )
    
    def stop(self) -> None:
        """Stop current speech."""
        if self._worker:
            from PyQt5.QtCore import QMetaObject, Qt
            QMetaObject.invokeMethod(
                self._worker, "stop",
                Qt.QueuedConnection
            )
        self._is_speaking = False
    
    def set_rate(self, rate: int) -> None:
        """
        Set speech rate (will apply to next speech).
        
        Args:
            rate: Speech rate in words per minute (50-300).
        """
        # Rate is read from config when engine is created
        self.config.set_speech_rate(rate)
    
    def set_volume(self, volume: float) -> None:
        """
        Set speech volume (will apply to next speech).
        
        Args:
            volume: Volume level (0.0 to 1.0).
        """
        self.config.set("speech_volume", max(0.0, min(1.0, volume)))
    
    def is_speaking(self) -> bool:
        """Check if currently speaking."""
        return self._is_speaking
    
    def _on_started(self) -> None:
        """Handle speech started."""
        self._is_speaking = True
        self.speech_started.emit()
    
    def _on_finished(self) -> None:
        """Handle speech finished."""
        self._is_speaking = False
        self.speech_finished.emit()
    
    def _on_error(self, error_msg: str) -> None:
        """Handle speech error."""
        self._is_speaking = False
        self.speech_error.emit(error_msg)
    
    def _on_progress(self, message: str) -> None:
        """Handle speech progress."""
        self.speech_progress.emit(message)
    
    def cleanup(self) -> None:
        """Clean up resources."""
        self.stop()
        
        if self._worker:
            self._worker.cleanup()
        
        if self._thread:
            self._thread.quit()
            self._thread.wait(2000)
        
        self.logger.debug("SpeechController cleaned up")
    
    def __del__(self):
        """Destructor."""
        try:
            self.cleanup()
        except Exception:
            pass


def test_speech_worker() -> None:
    """Test the speech worker functionality."""
    from PyQt5.QtWidgets import QApplication, QPushButton, QVBoxLayout, QWidget, QLabel
    from PyQt5.QtCore import QTimer
    
    logger = get_logger()
    
    logger.section("SPEECH WORKER TEST (FIXED)")
    
    app = QApplication(sys.argv)
    
    # Create test window
    window = QWidget()
    window.setWindowTitle("Speech Test")
    window.setMinimumSize(400, 200)
    
    layout = QVBoxLayout(window)
    
    status_label = QLabel("Click buttons to test speech")
    status_label.setStyleSheet("font-size: 14px; padding: 10px;")
    layout.addWidget(status_label)
    
    # Create controller
    controller = SpeechController()
    
    def on_started():
        status_label.setText("� Speaking...")
        status_label.setStyleSheet("font-size: 14px; padding: 10px; color: green;")
    
    def on_finished():
        status_label.setText("✅ Finished - Click again to test")
        status_label.setStyleSheet("font-size: 14px; padding: 10px; color: blue;")
    
    def on_error(msg):
        status_label.setText(f"❌ Error: {msg}")
        status_label.setStyleSheet("font-size: 14px; padding: 10px; color: red;")
    
    controller.speech_started.connect(on_started)
    controller.speech_finished.connect(on_finished)
    controller.speech_error.connect(on_error)
    
    # Test buttons
    btn1 = QPushButton("� Say 'Hello World'")
    btn1.clicked.connect(lambda: controller.speak("Hello World"))
    layout.addWidget(btn1)
    
    btn2 = QPushButton("� Say 'Testing 1 2 3'")
    btn2.clicked.connect(lambda: controller.speak("Testing 1 2 3"))
    layout.addWidget(btn2)
    
    btn3 = QPushButton("� Say 'Braille Reader is working'")
    btn3.clicked.connect(lambda: controller.speak("Braille Reader is working"))
    layout.addWidget(btn3)
    
    btn_stop = QPushButton("⏹ Stop Speech")
    btn_stop.clicked.connect(controller.stop)
    layout.addWidget(btn_stop)
    
    window.show()
    
    logger.info("Speech test window opened")
    logger.info("Click the buttons multiple times to test speech works repeatedly")
    
    exit_code = app.exec_()
    
    controller.cleanup()
    
    logger.section("SPEECH WORKER TEST COMPLETE")
    
    sys.exit(exit_code)


if __name__ == "__main__":
    test_speech_worker()

# ═══════════════════════════════════════════════════════════════
# END OF FILE: braille_reader/src/gui/speech_worker.py
# ═══════════════════════════════════════════════════════════════