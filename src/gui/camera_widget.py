# ═══════════════════════════════════════════════════════════════
# FILE: braille_reader/src/gui/camera_widget.py
# Braille Reader - Camera/Image Display Widget with Live Preview
# Cross-platform compatible (Windows 10 & Raspberry Pi OS)
# ═══════════════════════════════════════════════════════════════

"""
Camera Widget Module
Custom widget for displaying camera preview and loaded images.
Handles image scaling, live camera feed, and display within the GUI.
"""

import sys
from pathlib import Path
from typing import Optional
import numpy as np

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from PyQt5.QtWidgets import QWidget, QLabel, QVBoxLayout, QSizePolicy
from PyQt5.QtCore import Qt, QSize, pyqtSignal, QTimer, QThread, pyqtSlot
from PyQt5.QtGui import QImage, QPixmap, QPainter, QColor, QFont

from src.utils.logger import get_logger
from src.core.camera_handler import CameraHandler


class FrameWorker(QThread):
    """
    Worker thread for fetching camera frames.
    Emits frames as Qt signals for thread-safe GUI updates.
    """
    frame_ready = pyqtSignal(np.ndarray)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, camera_handler: CameraHandler, target_fps: int = 30):
        """
        Initialize the frame worker.
        
        Args:
            camera_handler: CameraHandler instance to get frames from.
            target_fps: Target frame rate for GUI updates.
        """
        super().__init__()
        self.camera_handler = camera_handler
        self.target_fps = target_fps
        self._running = False
        self.logger = get_logger()
    
    def run(self) -> None:
        """Run the frame fetching loop."""
        import time
        
        self._running = True
        frame_interval = 1.0 / self.target_fps
        
        self.logger.debug("FrameWorker started")
        
        while self._running:
            start_time = time.time()
            
            try:
                if self.camera_handler.is_running:
                    frame = self.camera_handler.get_frame()
                    if frame is not None:
                        self.frame_ready.emit(frame)
            except Exception as e:
                self.error_occurred.emit(str(e))
            
            # Maintain target FPS
            elapsed = time.time() - start_time
            sleep_time = frame_interval - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)
        
        self.logger.debug("FrameWorker stopped")
    
    def stop(self) -> None:
        """Stop the frame worker."""
        self._running = False
        self.wait(2000)  # Wait up to 2 seconds


class ImageDisplayWidget(QWidget):
    """
    Widget for displaying images (camera frames or loaded images).
    Automatically scales images to fit while maintaining aspect ratio.
    Supports live camera preview with thread-safe updates.
    """
    
    # Signal emitted when image is clicked
    image_clicked = pyqtSignal()
    
    # Signal emitted when a new frame is displayed
    frame_updated = pyqtSignal()
    
    def __init__(self, parent=None):
        """Initialize the image display widget."""
        super().__init__(parent)
        
        self.logger = get_logger()
        
        # Current image and state
        self._current_pixmap: Optional[QPixmap] = None
        self._current_frame: Optional[np.ndarray] = None
        self._placeholder_text = "No image loaded\n\n� Click 'Load Image' or\n'Start Camera' to begin"
        self._is_camera_active = False
        
        # Camera handling
        self._camera_handler: Optional[CameraHandler] = None
        self._frame_worker: Optional[FrameWorker] = None
        
        # Setup widget
        self._setup_ui()
        
        self.logger.debug("ImageDisplayWidget initialized")
    
    def _setup_ui(self) -> None:
        """Setup the widget UI."""
        # Set size policy
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(320, 240)
        
        # Set background color
        self.setAutoFillBackground(True)
        palette = self.palette()
        palette.setColor(self.backgroundRole(), QColor(45, 45, 45))
        self.setPalette(palette)
        
        # Create layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Create label for image display
        self._image_label = QLabel()
        self._image_label.setAlignment(Qt.AlignCenter)
        self._image_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._image_label.setStyleSheet("""
            QLabel {
                color: #888888;
                font-size: 14px;
                background-color: #2d2d2d;
                border: 2px dashed #555555;
                border-radius: 10px;
            }
        """)
        self._image_label.setText(self._placeholder_text)
        
        layout.addWidget(self._image_label)
    
    def start_camera(self, camera_index: int = 0) -> bool:
        """
        Start camera preview.
        
        Args:
            camera_index: Camera device index.
            
        Returns:
            True if camera started successfully.
        """
        self.logger.info(f"Starting camera preview (index={camera_index})...")
        
        # Stop existing camera if running
        self.stop_camera()
        
        # Create camera handler
        self._camera_handler = CameraHandler(camera_index=camera_index)
        
        # Start camera
        if not self._camera_handler.start():
            self.logger.error("Failed to start camera")
            self._show_error("Failed to start camera.\nPlease check camera connection.")
            return False
        
        # Create and start frame worker
        self._frame_worker = FrameWorker(self._camera_handler, target_fps=30)
        self._frame_worker.frame_ready.connect(self._on_frame_received)
        self._frame_worker.error_occurred.connect(self._on_camera_error)
        self._frame_worker.start()
        
        self._is_camera_active = True
        
        # Update UI
        self._image_label.setStyleSheet("""
            QLabel {
                background-color: #1a1a1a;
                border: 2px solid #4CAF50;
                border-radius: 10px;
            }
        """)
        
        self.logger.success("Camera preview started")
        return True
    
    def stop_camera(self) -> None:
        """Stop camera preview."""
        if self._frame_worker:
            self._frame_worker.stop()
            self._frame_worker = None
        
        if self._camera_handler:
            self._camera_handler.stop()
            self._camera_handler = None
        
        self._is_camera_active = False
        self.logger.info("Camera preview stopped")
    
    def capture_current_frame(self) -> Optional[np.ndarray]:
        """
        Capture the current camera frame.
        
        Returns:
            Current frame as numpy array, or None if not available.
        """
        if self._camera_handler and self._camera_handler.is_running:
            frame = self._camera_handler.capture_frame()
            if frame is not None:
                self._current_frame = frame.copy()
                self.logger.info("Frame captured from camera")
                return frame
        
        if self._current_frame is not None:
            return self._current_frame.copy()
        
        return None
    
    @pyqtSlot(np.ndarray)
    def _on_frame_received(self, frame: np.ndarray) -> None:
        """Handle received camera frame."""
        self._current_frame = frame
        self.set_image_from_numpy(frame)
        self.frame_updated.emit()
    
    @pyqtSlot(str)
    def _on_camera_error(self, error_msg: str) -> None:
        """Handle camera error."""
        self.logger.error(f"Camera error: {error_msg}")
    
    def _show_error(self, message: str) -> None:
        """Show error message in the widget."""
        self._image_label.setText(f"❌ Error\n\n{message}")
        self._image_label.setStyleSheet("""
            QLabel {
                color: #ff6666;
                font-size: 14px;
                background-color: #2d2d2d;
                border: 2px solid #ff0000;
                border-radius: 10px;
            }
        """)
    
    def set_image_from_numpy(self, image: np.ndarray) -> None:
        """
        Set the display image from a NumPy array (OpenCV format).
        
        Args:
            image: NumPy array in BGR or grayscale format.
        """
        try:
            if image is None:
                self.clear_image()
                return
            
            # Store current frame
            self._current_frame = image.copy()
            
            # Convert to QImage
            if len(image.shape) == 2:
                # Grayscale image
                height, width = image.shape
                bytes_per_line = width
                q_image = QImage(
                    image.tobytes(), width, height, bytes_per_line,
                    QImage.Format_Grayscale8
                )
            elif len(image.shape) == 3:
                height, width, channels = image.shape
                if channels == 3:
                    # BGR to RGB
                    rgb_image = image[:, :, ::-1].copy()
                    bytes_per_line = 3 * width
                    q_image = QImage(
                        rgb_image.tobytes(), width, height, bytes_per_line,
                        QImage.Format_RGB888
                    )
                elif channels == 4:
                    # BGRA to RGBA
                    rgba_image = image[:, :, [2, 1, 0, 3]].copy()
                    bytes_per_line = 4 * width
                    q_image = QImage(
                        rgba_image.tobytes(), width, height, bytes_per_line,
                        QImage.Format_RGBA8888
                    )
                else:
                    self.logger.warning(f"Unsupported channel count: {channels}")
                    return
            else:
                self.logger.warning(f"Unsupported image shape: {image.shape}")
                return
            
            # Convert to pixmap and display
            self._current_pixmap = QPixmap.fromImage(q_image)
            self._update_display()
            
        except Exception as e:
            self.logger.error(f"Error setting image: {e}")
    
    def set_image_from_file(self, file_path: str) -> bool:
        """
        Load and display an image from file.
        
        Args:
            file_path: Path to the image file.
            
        Returns:
            True if successful, False otherwise.
        """
        try:
            # Stop camera if running
            if self._is_camera_active:
                self.stop_camera()
            
            pixmap = QPixmap(file_path)
            
            if pixmap.isNull():
                self.logger.error(f"Failed to load image: {file_path}")
                return False
            
            self._current_pixmap = pixmap
            self._update_display()
            
            self.logger.info(f"Image loaded from file: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error loading image file: {e}")
            return False
    
    def set_pixmap(self, pixmap: QPixmap) -> None:
        """
        Set the display pixmap directly.
        
        Args:
            pixmap: QPixmap to display.
        """
        self._current_pixmap = pixmap
        self._update_display()
    
    def clear_image(self) -> None:
        """Clear the current image and show placeholder."""
        self._current_pixmap = None
        self._current_frame = None
        self._image_label.setPixmap(QPixmap())
        self._image_label.setText(self._placeholder_text)
        self._image_label.setStyleSheet("""
            QLabel {
                color: #888888;
                font-size: 14px;
                background-color: #2d2d2d;
                border: 2px dashed #555555;
                border-radius: 10px;
            }
        """)
        self.logger.debug("Image cleared")
    
    def set_placeholder_text(self, text: str) -> None:
        """
        Set custom placeholder text.
        
        Args:
            text: Placeholder text to display when no image is loaded.
        """
        self._placeholder_text = text
        if self._current_pixmap is None:
            self._image_label.setText(text)
    
    def _update_display(self) -> None:
        """Update the display with the current pixmap, scaled to fit."""
        if self._current_pixmap is None or self._current_pixmap.isNull():
            return
        
        # Get available size
        available_size = self._image_label.size()
        
        # Scale pixmap to fit while maintaining aspect ratio
        scaled_pixmap = self._current_pixmap.scaled(
            available_size,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        
        # Update label
        self._image_label.setText("")
        self._image_label.setPixmap(scaled_pixmap)
        
        if not self._is_camera_active:
            self._image_label.setStyleSheet("""
                QLabel {
                    background-color: #2d2d2d;
                    border: 2px solid #4CAF50;
                    border-radius: 10px;
                }
            """)
    
    def resizeEvent(self, event) -> None:
        """Handle widget resize to update image display."""
        super().resizeEvent(event)
        self._update_display()
    
    def mousePressEvent(self, event) -> None:
        """Handle mouse click on widget."""
        super().mousePressEvent(event)
        self.image_clicked.emit()
    
    def get_current_pixmap(self) -> Optional[QPixmap]:
        """Get the current displayed pixmap."""
        return self._current_pixmap
    
    def get_current_frame(self) -> Optional[np.ndarray]:
        """Get the current frame as numpy array."""
        return self._current_frame
    
    def has_image(self) -> bool:
        """Check if an image is currently displayed."""
        return self._current_pixmap is not None and not self._current_pixmap.isNull()
    
    def is_camera_active(self) -> bool:
        """Check if camera is currently active."""
        return self._is_camera_active
    
    def get_image_size(self) -> Optional[QSize]:
        """Get the size of the current image."""
        if self._current_pixmap and not self._current_pixmap.isNull():
            return self._current_pixmap.size()
        return None
    
    def get_camera_handler(self) -> Optional[CameraHandler]:
        """Get the camera handler instance."""
        return self._camera_handler
    
    def closeEvent(self, event) -> None:
        """Handle widget close event."""
        self.stop_camera()
        super().closeEvent(event)


def test_image_display_widget() -> None:
    """Test the image display widget with camera."""
    from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QPushButton, QHBoxLayout
    import numpy as np
    
    app = QApplication(sys.argv)
    
    # Create main window
    window = QMainWindow()
    window.setWindowTitle("Camera Widget Test")
    window.setMinimumSize(800, 600)
    
    # Central widget
    central = QWidget()
    window.setCentralWidget(central)
    layout = QVBoxLayout(central)
    
    # Create image display widget
    display = ImageDisplayWidget()
    layout.addWidget(display)
    
    # Status label
    status_label = QLabel("Camera stopped")
    status_label.setAlignment(Qt.AlignCenter)
    layout.addWidget(status_label)
    
    # Buttons
    btn_layout = QHBoxLayout()
    
    def start_camera():
        if display.start_camera(0):
            status_label.setText("� Camera running...")
            status_label.setStyleSheet("color: green;")
    
    def stop_camera():
        display.stop_camera()
        status_label.setText("Camera stopped")
        status_label.setStyleSheet("color: gray;")
    
    def capture_frame():
        frame = display.capture_current_frame()
        if frame is not None:
            status_label.setText(f"� Captured frame: {frame.shape}")
            # Save frame
            import cv2
            cv2.imwrite("test_images/widget_capture.png", frame)
    
    def load_test_image():
        display.stop_camera()
        test_image = np.zeros((300, 400, 3), dtype=np.uint8)
        test_image[:100, :, 2] = 255
        test_image[100:200, :, 1] = 255
        test_image[200:, :, 0] = 255
        display.set_image_from_numpy(test_image)
        status_label.setText("Test image loaded")
    
    btn_start = QPushButton("▶ Start Camera")
    btn_start.clicked.connect(start_camera)
    btn_layout.addWidget(btn_start)
    
    btn_stop = QPushButton("⏹ Stop Camera")
    btn_stop.clicked.connect(stop_camera)
    btn_layout.addWidget(btn_stop)
    
    btn_capture = QPushButton("� Capture")
    btn_capture.clicked.connect(capture_frame)
    btn_layout.addWidget(btn_capture)
    
    btn_test = QPushButton("� Test Image")
    btn_test.clicked.connect(load_test_image)
    btn_layout.addWidget(btn_test)
    
    btn_clear = QPushButton("� Clear")
    btn_clear.clicked.connect(display.clear_image)
    btn_layout.addWidget(btn_clear)
    
    layout.addLayout(btn_layout)
    
    window.show()
    
    print("=" * 60)
    print("  CAMERA WIDGET TEST")
    print("=" * 60)
    print("Click 'Start Camera' to test live preview")
    print("Click 'Capture' to capture a frame")
    print("Click 'Stop Camera' to stop")
    print("=" * 60)
    
    exit_code = app.exec_()
    
    # Cleanup
    display.stop_camera()
    
    sys.exit(exit_code)


if __name__ == "__main__":
    test_image_display_widget()

# ═══════════════════════════════════════════════════════════════
# END OF FILE: braille_reader/src/gui/camera_widget.py
# ═══════════════════════════════════════════════════════════════