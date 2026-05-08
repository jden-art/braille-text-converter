# ═══════════════════════════════════════════════════════════════
# FILE: braille_reader/src/utils/config.py
# Braille Reader - Configuration Management
# Cross-platform compatible (Windows 10 & Raspberry Pi OS)
# ═══════════════════════════════════════════════════════════════

"""
Configuration Module
Manages application settings and configuration.
Settings are stored in a JSON file for persistence.
"""

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional


class Config:
    """
    Configuration manager for the Braille Reader application.
    Handles loading, saving, and accessing configuration values.
    """
    
    # Default configuration values
    DEFAULT_CONFIG: Dict[str, Any] = {
        # Application settings
        "app_name": "Braille Reader",
        "version": "1.0.0",
        
        # Speech settings
        "speech_rate": 150,          # Words per minute (50-300)
        "speech_rate_min": 50,
        "speech_rate_max": 300,
        "speech_volume": 1.0,        # Volume (0.0 - 1.0)
        "speech_enabled": True,
        
        # Camera settings
        "camera_index": 0,           # Default camera index
        "camera_resolution_width": 640,
        "camera_resolution_height": 480,
        "camera_fps": 30,
        
        # Image processing settings
        "auto_crop_enabled": True,
        "contrast_enhancement": True,
        "noise_reduction": True,
        "brightness_threshold": 127,
        
        # Export settings
        "default_export_format": "txt",
        "export_directory": "output",
        "include_timestamp_in_filename": True,
        
        # Batch processing settings
        "batch_mode_enabled": False,
        "batch_auto_save": True,
        
        # GUI settings
        "window_width": 1200,
        "window_height": 800,
        "theme": "default",
        
        # Platform detection (auto-set at runtime)
        "platform": "",
        "is_raspberry_pi": False,
    }
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        """Singleton pattern to ensure only one config instance."""
        if cls._instance is None:
            cls._instance = super(Config, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize the configuration manager."""
        if Config._initialized:
            return
        
        Config._initialized = True
        
        self.config_data: Dict[str, Any] = {}
        self.config_file_path: Path = self._get_config_path()
        
        # Detect platform
        self._detect_platform()
        
        # Load or create configuration
        self._load_config()
    
    def _get_config_path(self) -> Path:
        """Get the path to the configuration file."""
        current_file = Path(__file__).resolve()
        project_root = current_file.parent.parent.parent.parent
        config_path = project_root / "config.json"
        return config_path
    
    def _detect_platform(self) -> None:
        """Detect the current platform (Windows or Raspberry Pi)."""
        platform_name = sys.platform
        
        is_rpi = False
        if platform_name.startswith("linux"):
            # Check if running on Raspberry Pi
            try:
                with open("/proc/cpuinfo", "r") as f:
                    cpuinfo = f.read()
                    if "Raspberry Pi" in cpuinfo or "BCM" in cpuinfo:
                        is_rpi = True
                        platform_name = "raspberry_pi"
            except (FileNotFoundError, PermissionError):
                pass
        
        self.DEFAULT_CONFIG["platform"] = platform_name
        self.DEFAULT_CONFIG["is_raspberry_pi"] = is_rpi
    
    def _load_config(self) -> None:
        """Load configuration from file or create with defaults."""
        if self.config_file_path.exists():
            try:
                with open(self.config_file_path, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                
                # Merge with defaults (to add any new settings)
                self.config_data = {**self.DEFAULT_CONFIG, **loaded_config}
                
                # Update platform detection
                self.config_data["platform"] = self.DEFAULT_CONFIG["platform"]
                self.config_data["is_raspberry_pi"] = self.DEFAULT_CONFIG["is_raspberry_pi"]
                
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Could not load config file: {e}")
                self.config_data = self.DEFAULT_CONFIG.copy()
        else:
            self.config_data = self.DEFAULT_CONFIG.copy()
            self._save_config()
    
    def _save_config(self) -> None:
        """Save current configuration to file."""
        try:
            with open(self.config_file_path, 'w', encoding='utf-8') as f:
                json.dump(self.config_data, f, indent=4, ensure_ascii=False)
        except IOError as e:
            print(f"Warning: Could not save config file: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get a configuration value.
        
        Args:
            key: The configuration key to retrieve.
            default: Default value if key not found.
            
        Returns:
            The configuration value or default.
        """
        return self.config_data.get(key, default)
    
    def set(self, key: str, value: Any, save: bool = True) -> None:
        """
        Set a configuration value.
        
        Args:
            key: The configuration key to set.
            value: The value to set.
            save: Whether to save to file immediately.
        """
        self.config_data[key] = value
        if save:
            self._save_config()
    
    def get_all(self) -> Dict[str, Any]:
        """Get all configuration values as a dictionary."""
        return self.config_data.copy()
    
    def reset_to_defaults(self) -> None:
        """Reset all configuration to default values."""
        self.config_data = self.DEFAULT_CONFIG.copy()
        self._save_config()
    
    def get_output_directory(self) -> Path:
        """Get the output directory path."""
        current_file = Path(__file__).resolve()
        project_root = current_file.parent.parent.parent.parent
        output_dir = project_root / self.get("export_directory", "output")
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir
    
    def get_speech_rate(self) -> int:
        """Get the current speech rate."""
        return self.get("speech_rate", 150)
    
    def set_speech_rate(self, rate: int) -> None:
        """Set the speech rate (clamped to valid range)."""
        min_rate = self.get("speech_rate_min", 50)
        max_rate = self.get("speech_rate_max", 300)
        clamped_rate = max(min_rate, min(max_rate, rate))
        self.set("speech_rate", clamped_rate)
    
    def is_raspberry_pi(self) -> bool:
        """Check if running on Raspberry Pi."""
        return self.get("is_raspberry_pi", False)
    
    def get_platform(self) -> str:
        """Get the current platform name."""
        return self.get("platform", "unknown")


# Global config instance
_config_instance = None


def get_config() -> Config:
    """
    Get the global configuration instance.
    
    Returns:
        Config: The singleton configuration instance.
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = Config()
    return _config_instance


# Test function
def test_config() -> None:
    """Test the configuration functionality."""
    config = get_config()
    
    print("=" * 60)
    print("  CONFIGURATION TEST")
    print("=" * 60)
    print(f"\nPlatform: {config.get_platform()}")
    print(f"Is Raspberry Pi: {config.is_raspberry_pi()}")
    print(f"Config file: {config.config_file_path}")
    print(f"\nCurrent settings:")
    
    for key, value in config.get_all().items():
        print(f"  {key}: {value}")
    
    print("\n" + "=" * 60)
    print("  Configuration test complete!")
    print("=" * 60)


if __name__ == "__main__":
    test_config()

# ═══════════════════════════════════════════════════════════════
# END OF FILE: braille_reader/src/utils/config.py
# ═══════════════════════════════════════════════════════════════ 
