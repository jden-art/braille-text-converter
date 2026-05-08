# ═══════════════════════════════════════════════════════════════
# FILE: braille_reader/src/core/speech_engine.py
# Braille Reader - Text-to-Speech Engine
# Cross-platform compatible (Windows 10 & Raspberry Pi OS)
# ═══════════════════════════════════════════════════════════════

"""
Speech Engine Module
Provides text-to-speech functionality using pyttsx3.
Supports adjustable speech rate, volume, and works on both
Windows (SAPI5) and Raspberry Pi (espeak).
"""

import sys
from pathlib import Path
from typing import Optional, List, Callable
from threading import Thread, Event, Lock
from queue import Queue, Empty
import time

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

try:
    import pyttsx3
except ImportError:
    print("ERROR: pyttsx3 not installed. Run: pip install pyttsx3")
    sys.exit(1)

from src.utils.logger import get_logger
from src.utils.config import get_config


class SpeechEngine:
    """
    Text-to-Speech engine for the Braille Reader application.
    Provides thread-safe speech synthesis with queue support.
    """
    
    # Speech rate limits
    MIN_RATE = 50
    MAX_RATE = 300
    DEFAULT_RATE = 150
    
    # Volume limits (0.0 to 1.0)
    MIN_VOLUME = 0.0
    MAX_VOLUME = 1.0
    DEFAULT_VOLUME = 1.0
    
    def __init__(self):
        """Initialize the speech engine."""
        self.logger = get_logger()
        self.config = get_config()
        
        # Engine state
        self._engine: Optional[pyttsx3.Engine] = None
        self._is_speaking = False
        self._is_initialized = False
        
        # Threading
        self._speech_thread: Optional[Thread] = None
        self._speech_queue: Queue = Queue()
        self._stop_event = Event()
        self._pause_event = Event()
        self._lock = Lock()
        
        # Settings
        self._rate = self.config.get("speech_rate", self.DEFAULT_RATE)
        self._volume = self.config.get("speech_volume", self.DEFAULT_VOLUME)
        
        # Callbacks
        self._on_start_callback: Optional[Callable[[str], None]] = None
        self._on_end_callback: Optional[Callable[[str], None]] = None
        self._on_error_callback: Optional[Callable[[str], None]] = None
        
        # Initialize engine
        self._initialize_engine()
        
        self.logger.info("SpeechEngine initialized")
    
    def _initialize_engine(self) -> bool:
        """
        Initialize the pyttsx3 engine.
        
        Returns:
            True if initialization successful, False otherwise.
        """
        try:
            self._engine = pyttsx3.init()
            
            # Set initial properties
            self._engine.setProperty('rate', self._rate)
            self._engine.setProperty('volume', self._volume)
            
            # Get available voices
            voices = self._engine.getProperty('voices')
            if voices:
                self.logger.debug(f"Available voices: {len(voices)}")
                for i, voice in enumerate(voices[:3]):  # Log first 3 voices
                    self.logger.debug(f"  Voice {i}: {voice.name}")
            
            # Connect callbacks
            self._engine.connect('started-utterance', self._on_utterance_start)
            self._engine.connect('finished-utterance', self._on_utterance_end)
            
            self._is_initialized = True
            self.logger.success("Speech engine initialized successfully")
            
            # Log engine info
            current_rate = self._engine.getProperty('rate')
            current_volume = self._engine.getProperty('volume')
            self.logger.info(f"Speech rate: {current_rate} WPM, Volume: {current_volume}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize speech engine: {e}")
            self._is_initialized = False
            return False
    
    def _on_utterance_start(self, name: str) -> None:
        """Callback when utterance starts."""
        self._is_speaking = True
        if self._on_start_callback:
            try:
                self._on_start_callback(name)
            except Exception as e:
                self.logger.debug(f"Start callback error: {e}")
    
    def _on_utterance_end(self, name: str, completed: bool) -> None:
        """Callback when utterance ends."""
        self._is_speaking = False
        if self._on_end_callback:
            try:
                self._on_end_callback(name)
            except Exception as e:
                self.logger.debug(f"End callback error: {e}")
    
    def speak(self, text: str, block: bool = False) -> bool:
        """
        Speak the given text.
        
        Args:
            text: Text to speak.
            block: If True, block until speech is complete.
            
        Returns:
            True if speech started successfully, False otherwise.
        """
        if not self._is_initialized or not self._engine:
            self.logger.error("Speech engine not initialized")
            return False
        
        if not text or not text.strip():
            self.logger.warning("Empty text provided for speech")
            return False
        
        text = text.strip()
        self.logger.info(f"Speaking: \"{text[:50]}{'...' if len(text) > 50 else ''}\"")
        
        try:
            with self._lock:
                # Stop any current speech
                self.stop()
                
                # Update rate from config
                current_rate = self.config.get_speech_rate()
                if current_rate != self._rate:
                    self._rate = current_rate
                    self._engine.setProperty('rate', self._rate)
                
                # Speak
                self._engine.say(text)
                
                if block:
                    self._is_speaking = True
                    self._engine.runAndWait()
                    self._is_speaking = False
                else:
                    # Run in background thread
                    self._speech_thread = Thread(target=self._run_speech, daemon=True)
                    self._speech_thread.start()
                
                return True
                
        except Exception as e:
            self.logger.error(f"Speech error: {e}")
            if self._on_error_callback:
                self._on_error_callback(str(e))
            return False
    
    def _run_speech(self) -> None:
        """Run speech synthesis in background thread."""
        try:
            self._is_speaking = True
            self._engine.runAndWait()
        except Exception as e:
            self.logger.debug(f"Speech thread error: {e}")
        finally:
            self._is_speaking = False
    
    def speak_async(self, text: str) -> bool:
        """
        Speak text asynchronously (non-blocking).
        
        Args:
            text: Text to speak.
            
        Returns:
            True if speech started, False otherwise.
        """
        return self.speak(text, block=False)
    
    def speak_sync(self, text: str) -> bool:
        """
        Speak text synchronously (blocking).
        
        Args:
            text: Text to speak.
            
        Returns:
            True if speech completed, False otherwise.
        """
        return self.speak(text, block=True)
    
    def stop(self) -> None:
        """Stop any current speech."""
        if self._engine and self._is_speaking:
            try:
                self._engine.stop()
                self._is_speaking = False
                self.logger.debug("Speech stopped")
            except Exception as e:
                self.logger.debug(f"Error stopping speech: {e}")
    
    def is_speaking(self) -> bool:
        """Check if speech is currently in progress."""
        return self._is_speaking
    
    def set_rate(self, rate: int) -> None:
        """
        Set the speech rate.
        
        Args:
            rate: Speech rate in words per minute (50-300).
        """
        # Clamp to valid range
        rate = max(self.MIN_RATE, min(self.MAX_RATE, rate))
        
        self._rate = rate
        
        if self._engine:
            try:
                self._engine.setProperty('rate', rate)
                self.logger.debug(f"Speech rate set to {rate} WPM")
            except Exception as e:
                self.logger.error(f"Failed to set speech rate: {e}")
    
    def get_rate(self) -> int:
        """Get the current speech rate."""
        return self._rate
    
    def set_volume(self, volume: float) -> None:
        """
        Set the speech volume.
        
        Args:
            volume: Volume level (0.0 to 1.0).
        """
        # Clamp to valid range
        volume = max(self.MIN_VOLUME, min(self.MAX_VOLUME, volume))
        
        self._volume = volume
        
        if self._engine:
            try:
                self._engine.setProperty('volume', volume)
                self.logger.debug(f"Speech volume set to {volume}")
            except Exception as e:
                self.logger.error(f"Failed to set speech volume: {e}")
    
    def get_volume(self) -> float:
        """Get the current speech volume."""
        return self._volume
    
    def get_voices(self) -> List[dict]:
        """
        Get list of available voices.
        
        Returns:
            List of voice dictionaries with 'id' and 'name' keys.
        """
        voices = []
        
        if self._engine:
            try:
                engine_voices = self._engine.getProperty('voices')
                for voice in engine_voices:
                    voices.append({
                        'id': voice.id,
                        'name': voice.name,
                        'languages': getattr(voice, 'languages', []),
                        'gender': getattr(voice, 'gender', 'unknown'),
                    })
            except Exception as e:
                self.logger.error(f"Failed to get voices: {e}")
        
        return voices
    
    def set_voice(self, voice_id: str) -> bool:
        """
        Set the voice by ID.
        
        Args:
            voice_id: Voice identifier.
            
        Returns:
            True if voice was set successfully.
        """
        if self._engine:
            try:
                self._engine.setProperty('voice', voice_id)
                self.logger.info(f"Voice set to: {voice_id}")
                return True
            except Exception as e:
                self.logger.error(f"Failed to set voice: {e}")
        
        return False
    
    def set_callbacks(self,
                      on_start: Optional[Callable[[str], None]] = None,
                      on_end: Optional[Callable[[str], None]] = None,
                      on_error: Optional[Callable[[str], None]] = None) -> None:
        """
        Set callback functions for speech events.
        
        Args:
            on_start: Called when speech starts.
            on_end: Called when speech ends.
            on_error: Called when an error occurs.
        """
        self._on_start_callback = on_start
        self._on_end_callback = on_end
        self._on_error_callback = on_error
    
    def is_available(self) -> bool:
        """Check if speech engine is available and initialized."""
        return self._is_initialized and self._engine is not None
    
    def get_info(self) -> dict:
        """
        Get speech engine information.
        
        Returns:
            Dictionary with engine information.
        """
        info = {
            'initialized': self._is_initialized,
            'speaking': self._is_speaking,
            'rate': self._rate,
            'volume': self._volume,
            'voices_count': 0,
        }
        
        if self._engine:
            try:
                voices = self._engine.getProperty('voices')
                info['voices_count'] = len(voices) if voices else 0
                info['current_rate'] = self._engine.getProperty('rate')
                info['current_volume'] = self._engine.getProperty('volume')
            except Exception:
                pass
        
        return info
    
    def cleanup(self) -> None:
        """Clean up resources."""
        self.stop()
        
        if self._engine:
            try:
                self._engine.stop()
            except Exception:
                pass
            self._engine = None
        
        self._is_initialized = False
        self.logger.info("Speech engine cleaned up")
    
    def __del__(self):
        """Destructor."""
        self.cleanup()


# Global speech engine instance
_speech_engine_instance: Optional[SpeechEngine] = None


def get_speech_engine() -> SpeechEngine:
    """
    Get the global speech engine instance.
    
    Returns:
        SpeechEngine: The singleton speech engine instance.
    """
    global _speech_engine_instance
    if _speech_engine_instance is None:
        _speech_engine_instance = SpeechEngine()
    return _speech_engine_instance


def test_speech_engine() -> None:
    """Test the speech engine functionality."""
    logger = get_logger()
    
    logger.section("SPEECH ENGINE TEST")
    
    # Get speech engine
    engine = get_speech_engine()
    
    # Check if available
    if not engine.is_available():
        logger.error("Speech engine is not available!")
        logger.info("Please check audio output and pyttsx3 installation.")
        return
    
    # Get engine info
    info = engine.get_info()
    logger.info(f"Engine info: {info}")
    
    # List voices
    voices = engine.get_voices()
    logger.subsection(f"Available Voices ({len(voices)})")
    for i, voice in enumerate(voices[:5]):  # Show first 5
        logger.info(f"  [{i}] {voice['name']}")
    
    # Test different speech rates
    logger.subsection("Testing Speech Rates")
    
    test_text = "Hello. This is a test of the Braille Reader speech system."
    
    # Test slow speed
    logger.info("Testing slow speed (80 WPM)...")
    engine.set_rate(80)
    engine.speak_sync("Slow speed test.")
    
    # Test normal speed
    logger.info("Testing normal speed (150 WPM)...")
    engine.set_rate(150)
    engine.speak_sync("Normal speed test.")
    
    # Test fast speed
    logger.info("Testing fast speed (220 WPM)...")
    engine.set_rate(220)
    engine.speak_sync("Fast speed test.")
    
    # Reset to default
    engine.set_rate(150)
    
    # Test full text
    logger.subsection("Testing Full Speech")
    logger.info(f"Speaking: \"{test_text}\"")
    engine.speak_sync(test_text)
    
    # Test async speech
    logger.subsection("Testing Async Speech")
    engine.speak_async("This is asynchronous speech. The program continues running.")
    
    # Wait a bit while speaking
    time.sleep(1)
    logger.info(f"Is speaking: {engine.is_speaking()}")
    
    # Wait for speech to complete
    while engine.is_speaking():
        time.sleep(0.1)
    
    logger.success("Speech test completed!")
    
    # Final info
    logger.result("Engine Status", "Available" if engine.is_available() else "Unavailable")
    logger.result("Speech Rate", f"{engine.get_rate()} WPM")
    logger.result("Volume", f"{engine.get_volume() * 100:.0f}%")
    
    logger.section("SPEECH ENGINE TEST COMPLETE")


if __name__ == "__main__":
    test_speech_engine()

# ═══════════════════════════════════════════════════════════════
# END OF FILE: braille_reader/src/core/speech_engine.py
# ═══════════════════════════════════════════════════════════════