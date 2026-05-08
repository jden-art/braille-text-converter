# ═══════════════════════════════════════════════════════════════
# FILE: braille_reader/src/core/camera_handler.py
# Braille Reader - Cross-Platform Camera Handler
# Cross-platform compatible (Windows 10 & Raspberry Pi OS)
# ═══════════════════════════════════════════════════════════════

"""
Camera Handler Module
Provides cross-platform camera access for Windows and Raspberry Pi.
Uses OpenCV as the primary backend, with fallback support for PiCamera.
"""

import sys
import time
from pathlib import Path
from typing import Optional, Tuple, Callable
from threading import Thread, Event
from queue import Queue, Empty
import numpy as np

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

try:
    import cv2
except ImportError:
    print("ERROR: OpenCV not installed. Run: pip install opencv-python")
    sys.exit(1)

from src.utils.logger import get_logger
from src.utils.config import get_config


class CameraHandler:
    """
    Cross-platform camera handler.
    Provides unified interface for camera access on Windows and Raspberry Pi.
    """
    
    def __init__(self, camera_index: int = 0):
        """
        Initialize the camera handler.
        
        Args:
            camera_index: Camera device index (default: 0 for primary camera).
        """
        self.logger = get_logger()
        self.config = get_config()
        
        # Camera settings
        self.camera_index = camera_index
        self.resolution = (
            self.config.get("camera_resolution_width", 640),
            self.config.get("camera_resolution_height", 480)
        )
        self.fps = self.config.get("camera_fps", 30)
        
        # Camera state
        self.camera: Optional[cv2.VideoCapture] = None
        self.is_running = False
        self.is_raspberry_pi = self.config.is_raspberry_pi()
        
        # Threading
        self._capture_thread: Optional[Thread] = None
        self._stop_event = Event()
        self._frame_queue: Queue = Queue(maxsize=2)
        
        # Callbacks
        self._frame_callback: Optional[Callable[[np.ndarray], None]] = None
        
        # Last captured frame
        self._last_frame: Optional[np.ndarray] = None
        
        self.logger.info(f"CameraHandler initialized (index={camera_index})")
    
    def start(self) -> bool:
        """
        Start the camera capture.
        
        Returns:
            True if camera started successfully, False otherwise.
        """
        if self.is_running:
            self.logger.warning("Camera is already running")
            return True
        
        self.logger.info("Starting camera...")
        
        try:
            # Try to open camera with OpenCV
            self.camera = cv2.VideoCapture(self.camera_index)
            
            if not self.camera.isOpened():
                # Try alternative camera backends
                self.logger.warning("Default backend failed, trying alternatives...")
                
                # Try DirectShow on Windows
                if sys.platform == "win32":
                    self.camera = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
                
                # Try V4L2 on Linux
                elif sys.platform.startswith("linux"):
                    self.camera = cv2.VideoCapture(self.camera_index, cv2.CAP_V4L2)
                
                if not self.camera.isOpened():
                    self.logger.error("Failed to open camera")
                    return False
            
            # Set camera properties
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
            self.camera.set(cv2.CAP_PROP_FPS, self.fps)
            
            # Verify settings
            actual_width = int(self.camera.get(cv2.CAP_PROP_FRAME_WIDTH))
            actual_height = int(self.camera.get(cv2.CAP_PROP_FRAME_HEIGHT))
            actual_fps = int(self.camera.get(cv2.CAP_PROP_FPS))
            
            self.logger.info(f"Camera opened: {actual_width}x{actual_height} @ {actual_fps}fps")
            
            # Start capture thread
            self._stop_event.clear()
            self._capture_thread = Thread(target=self._capture_loop, daemon=True)
            self._capture_thread.start()
            
            self.is_running = True
            self.logger.success("Camera started successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start camera: {e}")
            self._cleanup_camera()
            return False
    
    def stop(self) -> None:
        """Stop the camera capture."""
        if not self.is_running:
            return
        
        self.logger.info("Stopping camera...")
        
        # Signal thread to stop
        self._stop_event.set()
        
        # Wait for thread to finish
        if self._capture_thread and self._capture_thread.is_alive():
            self._capture_thread.join(timeout=2.0)
        
        # Cleanup camera
        self._cleanup_camera()
        
        self.is_running = False
        self.logger.success("Camera stopped")
    
    def _cleanup_camera(self) -> None:
        """Release camera resources."""
        if self.camera:
            try:
                self.camera.release()
            except Exception as e:
                self.logger.debug(f"Error releasing camera: {e}")
            self.camera = None
        
        # Clear frame queue
        while not self._frame_queue.empty():
            try:
                self._frame_queue.get_nowait()
            except Empty:
                break
    
    def _capture_loop(self) -> None:
        """Background thread for continuous frame capture."""
        self.logger.debug("Capture thread started")
        
        frame_count = 0
        last_log_time = time.time()
        
        while not self._stop_event.is_set():
            if self.camera is None or not self.camera.isOpened():
                break
            
            try:
                ret, frame = self.camera.read()
                
                if ret and frame is not None:
                    # Store frame
                    self._last_frame = frame.copy()
                    
                    # Put frame in queue (drop old frames if queue is full)
                    if self._frame_queue.full():
                        try:
                            self._frame_queue.get_nowait()
                        except Empty:
                            pass
                    
                    self._frame_queue.put(frame)
                    
                    # Call callback if registered
                    if self._frame_callback:
                        try:
                            self._frame_callback(frame)
                        except Exception as e:
                            self.logger.debug(f"Frame callback error: {e}")
                    
                    frame_count += 1
                    
                    # Log FPS periodically
                    current_time = time.time()
                    if current_time - last_log_time >= 5.0:
                        fps = frame_count / (current_time - last_log_time)
                        self.logger.debug(f"Camera FPS: {fps:.1f}")
                        frame_count = 0
                        last_log_time = current_time
                else:
                    # Failed to read frame
                    time.sleep(0.01)
                    
            except Exception as e:
                self.logger.debug(f"Capture error: {e}")
                time.sleep(0.01)
        
        self.logger.debug("Capture thread stopped")
    
    def get_frame(self) -> Optional[np.ndarray]:
        """
        Get the latest captured frame.
        
        Returns:
            Latest frame as numpy array, or None if no frame available.
        """
        try:
            return self._frame_queue.get_nowait()
        except Empty:
            return self._last_frame
    
    def capture_frame(self) -> Optional[np.ndarray]:
        """
        Capture a single frame (useful when camera is running).
        
        Returns:
            Captured frame as numpy array, or None on failure.
        """
        if self.is_running and self._last_frame is not None:
            return self._last_frame.copy()
        
        # If camera not running, try to capture single frame
        if not self.is_running:
            try:
                camera = cv2.VideoCapture(self.camera_index)
                if camera.isOpened():
                    ret, frame = camera.read()
                    camera.release()
                    if ret and frame is not None:
                        return frame
            except Exception as e:
                self.logger.error(f"Single frame capture failed: {e}")
        
        return None
    
    def set_frame_callback(self, callback: Optional[Callable[[np.ndarray], None]]) -> None:
        """
        Set a callback function to be called for each new frame.
        
        Args:
            callback: Function that takes a numpy array (frame) as argument.
        """
        self._frame_callback = callback
    
    def set_resolution(self, width: int, height: int) -> bool:
        """
        Set camera resolution.
        
        Args:
            width: Frame width in pixels.
            height: Frame height in pixels.
            
        Returns:
            True if resolution was set successfully.
        """
        self.resolution = (width, height)
        
        if self.camera and self.camera.isOpened():
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            
            # Verify
            actual_width = int(self.camera.get(cv2.CAP_PROP_FRAME_WIDTH))
            actual_height = int(self.camera.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            self.logger.info(f"Resolution set to {actual_width}x{actual_height}")
            return actual_width == width and actual_height == height
        
        return True
    
    def get_camera_info(self) -> dict:
        """
        Get information about the camera.
        
        Returns:
            Dictionary with camera information.
        """
        info = {
            "index": self.camera_index,
            "is_running": self.is_running,
            "resolution": self.resolution,
            "fps": self.fps,
            "is_raspberry_pi": self.is_raspberry_pi,
        }
        
        if self.camera and self.camera.isOpened():
            info["actual_width"] = int(self.camera.get(cv2.CAP_PROP_FRAME_WIDTH))
            info["actual_height"] = int(self.camera.get(cv2.CAP_PROP_FRAME_HEIGHT))
            info["actual_fps"] = int(self.camera.get(cv2.CAP_PROP_FPS))
            info["backend"] = self.camera.getBackendName()
        
        return info
    
    @staticmethod
    def list_available_cameras(max_cameras: int = 5) -> list:
        """
        List available camera devices.
        
        Args:
            max_cameras: Maximum number of cameras to check.
            
        Returns:
            List of available camera indices.
        """
        available = []
        
        for i in range(max_cameras):
            try:
                camera = cv2.VideoCapture(i)
                if camera.isOpened():
                    ret, _ = camera.read()
                    if ret:
                        available.append(i)
                camera.release()
            except Exception:
                pass
        
        return available
    
    def __del__(self):
        """Destructor to ensure camera is released."""
        self.stop()


class CameraPreviewThread(Thread):
    """
    Dedicated thread for camera preview updates.
    Emits frames at a controlled rate for GUI display.
    """
    
    def __init__(self, camera_handler: CameraHandler,
                 frame_callback: Callable[[np.ndarray], None],
                 target_fps: int = 30):
        """
        Initialize the preview thread.
        
        Args:
            camera_handler: CameraHandler instance.
            frame_callback: Callback for each frame (called in this thread).
            target_fps: Target frame rate for preview.
        """
        super().__init__(daemon=True)
        self.camera_handler = camera_handler
        self.frame_callback = frame_callback
        self.target_fps = target_fps
        self._stop_event = Event()
        self.logger = get_logger()
    
    def run(self) -> None:
        """Run the preview loop."""
        frame_interval = 1.0 / self.target_fps
        
        while not self._stop_event.is_set():
            start_time = time.time()
            
            frame = self.camera_handler.get_frame()
            if frame is not None:
                try:
                    self.frame_callback(frame)
                except Exception as e:
                    self.logger.debug(f"Preview callback error: {e}")
            
            # Maintain target FPS
            elapsed = time.time() - start_time
            sleep_time = frame_interval - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)
    
    def stop(self) -> None:
        """Stop the preview thread."""
        self._stop_event.set()


def test_camera_handler() -> None:
    """Test the camera handler functionality."""
    logger = get_logger()
    
    logger.section("CAMERA HANDLER TEST")
    
    # List available cameras
    logger.info("Scanning for available cameras...")
    available_cameras = CameraHandler.list_available_cameras()
    
    if not available_cameras:
        logger.warning("No cameras found! Please connect a camera.")
        logger.info("Test will continue with simulated frames...")
        
        # Create a test pattern image
        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(test_frame, "No Camera - Test Pattern", (150, 240),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        
        # Save test frame
        test_path = Path("test_images/camera_test_no_camera.png")
        test_path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(test_path), test_frame)
        logger.info(f"Test pattern saved: {test_path}")
        
        logger.section("CAMERA HANDLER TEST COMPLETE (NO CAMERA)")
        return
    
    logger.success(f"Found {len(available_cameras)} camera(s): {available_cameras}")
    
    # Create camera handler
    handler = CameraHandler(camera_index=available_cameras[0])
    
    # Get camera info
    info = handler.get_camera_info()
    logger.info(f"Camera info: {info}")
    
    # Start camera
    logger.subsection("Starting Camera")
    if handler.start():
        logger.success("Camera started")
        
        # Capture a few frames
        logger.info("Capturing test frames...")
        time.sleep(1)  # Wait for camera to warm up
        
        frames_captured = 0
        for i in range(5):
            frame = handler.get_frame()
            if frame is not None:
                frames_captured += 1
                logger.debug(f"Frame {i+1}: shape={frame.shape}")
            time.sleep(0.1)
        
        logger.info(f"Captured {frames_captured} frames")
        
        # Save last frame
        last_frame = handler.capture_frame()
        if last_frame is not None:
            test_path = Path("test_images/camera_test_frame.png")
            test_path.parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(test_path), last_frame)
            logger.success(f"Test frame saved: {test_path}")
        
        # Get updated info
        info = handler.get_camera_info()
        logger.info(f"Camera info (running): {info}")
        
        # Stop camera
        logger.subsection("Stopping Camera")
        handler.stop()
        logger.success("Camera stopped")
    else:
        logger.error("Failed to start camera")
    
    logger.section("CAMERA HANDLER TEST COMPLETE")


if __name__ == "__main__":
    test_camera_handler()

# ═══════════════════════════════════════════════════════════════
# END OF FILE: braille_reader/src/core/camera_handler.py
# ═══════════════════════════════════════════════════════════════