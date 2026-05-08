# ═══════════════════════════════════════════════════════════════
# FILE: braille_reader/src/core/image_processor.py
# Braille Reader - Image Processing Module
# Cross-platform compatible (Windows 10 & Raspberry Pi OS)
# ═══════════════════════════════════════════════════════════════

"""
Image Processor Module
Handles image preprocessing for Braille detection including:
- Auto-crop detection
- Contrast enhancement
- Noise reduction
- Thresholding for embossed/mechanical Braille detection
"""

import sys
from pathlib import Path
from typing import Optional, Tuple, List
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


class ImageProcessor:
    """
    Image processor for Braille detection.
    Handles all image preprocessing operations.
    """
    
    def __init__(self):
        """Initialize the image processor."""
        self.logger = get_logger()
        self.config = get_config()
        
        # Processing parameters
        self.auto_crop_enabled = self.config.get("auto_crop_enabled", True)
        self.contrast_enhancement = self.config.get("contrast_enhancement", True)
        self.noise_reduction = self.config.get("noise_reduction", True)
        self.brightness_threshold = self.config.get("brightness_threshold", 127)
        
        # Current image state
        self.original_image: Optional[np.ndarray] = None
        self.processed_image: Optional[np.ndarray] = None
        self.grayscale_image: Optional[np.ndarray] = None
        self.binary_image: Optional[np.ndarray] = None
        
        self.logger.info("ImageProcessor initialized")
    
    def load_image(self, image_path: str) -> bool:
        """
        Load an image from file.
        
        Args:
            image_path: Path to the image file.
            
        Returns:
            True if successful, False otherwise.
        """
        try:
            path = Path(image_path)
            if not path.exists():
                self.logger.error(f"Image file not found: {image_path}")
                return False
            
            # Read image
            self.original_image = cv2.imread(str(path))
            
            if self.original_image is None:
                self.logger.error(f"Failed to read image: {image_path}")
                return False
            
            self.logger.info(f"Image loaded: {path.name} ({self.original_image.shape})")
            return True
            
        except Exception as e:
            self.logger.error(f"Error loading image: {e}")
            return False
    
    def set_image(self, image: np.ndarray) -> None:
        """
        Set an image directly (e.g., from camera capture).
        
        Args:
            image: NumPy array representing the image.
        """
        self.original_image = image.copy()
        self.logger.debug(f"Image set: shape {image.shape}")
    
    def process_image(self) -> Optional[np.ndarray]:
        """
        Process the loaded image with all enabled preprocessing steps.
        
        Returns:
            Processed image or None if no image loaded.
        """
        if self.original_image is None:
            self.logger.warning("No image loaded to process")
            return None
        
        self.logger.subsection("Processing Image")
        
        # Start with original
        self.processed_image = self.original_image.copy()
        
        # Step 1: Auto-crop if enabled
        if self.auto_crop_enabled:
            self.processed_image = self._auto_crop(self.processed_image)
        
        # Step 2: Convert to grayscale
        self.grayscale_image = self._to_grayscale(self.processed_image)
        
        # Step 3: Noise reduction if enabled
        if self.noise_reduction:
            self.grayscale_image = self._reduce_noise(self.grayscale_image)
        
        # Step 4: Contrast enhancement if enabled
        if self.contrast_enhancement:
            self.grayscale_image = self._enhance_contrast(self.grayscale_image)
        
        # Step 5: Create binary image for dot detection
        self.binary_image = self._create_binary_image(self.grayscale_image)
        
        self.logger.success("Image processing complete")
        
        return self.processed_image
    
    def _auto_crop(self, image: np.ndarray) -> np.ndarray:
        """
        Automatically detect and crop to the document/Braille region.
        
        Args:
            image: Input image.
            
        Returns:
            Cropped image.
        """
        self.logger.step(1, "Auto-crop detection")
        
        try:
            # Convert to grayscale for edge detection
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Apply Gaussian blur
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Edge detection
            edges = cv2.Canny(blurred, 50, 150)
            
            # Dilate to connect edges
            kernel = np.ones((5, 5), np.uint8)
            dilated = cv2.dilate(edges, kernel, iterations=2)
            
            # Find contours
            contours, _ = cv2.findContours(
                dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            
            if not contours:
                self.logger.debug("No contours found, using original image")
                return image
            
            # Find the largest contour (assumed to be the document)
            largest_contour = max(contours, key=cv2.contourArea)
            
            # Get bounding rectangle
            x, y, w, h = cv2.boundingRect(largest_contour)
            
            # Add padding
            padding = 10
            x = max(0, x - padding)
            y = max(0, y - padding)
            w = min(image.shape[1] - x, w + 2 * padding)
            h = min(image.shape[0] - y, h + 2 * padding)
            
            # Crop only if the detected region is significant
            min_area = image.shape[0] * image.shape[1] * 0.1  # At least 10% of image
            if w * h > min_area:
                cropped = image[y:y+h, x:x+w]
                self.logger.debug(f"Auto-cropped to region: ({x}, {y}, {w}, {h})")
                return cropped
            else:
                self.logger.debug("Detected region too small, using original")
                return image
                
        except Exception as e:
            self.logger.warning(f"Auto-crop failed: {e}, using original image")
            return image
    
    def _to_grayscale(self, image: np.ndarray) -> np.ndarray:
        """
        Convert image to grayscale.
        
        Args:
            image: Input BGR image.
            
        Returns:
            Grayscale image.
        """
        self.logger.step(2, "Converting to grayscale")
        
        if len(image.shape) == 2:
            # Already grayscale
            return image
        
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    def _reduce_noise(self, image: np.ndarray) -> np.ndarray:
        """
        Apply noise reduction filters.
        
        Args:
            image: Input grayscale image.
            
        Returns:
            Denoised image.
        """
        self.logger.step(3, "Reducing noise")
        
        # Apply bilateral filter (preserves edges while reducing noise)
        denoised = cv2.bilateralFilter(image, 9, 75, 75)
        
        return denoised
    
    def _enhance_contrast(self, image: np.ndarray) -> np.ndarray:
        """
        Enhance image contrast using CLAHE.
        
        Args:
            image: Input grayscale image.
            
        Returns:
            Contrast-enhanced image.
        """
        self.logger.step(4, "Enhancing contrast (CLAHE)")
        
        # Create CLAHE object
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        
        # Apply CLAHE
        enhanced = clahe.apply(image)
        
        return enhanced
    
    def _create_binary_image(self, image: np.ndarray) -> np.ndarray:
        """
        Create binary image for dot detection.
        Uses adaptive thresholding for embossed Braille.
        
        Args:
            image: Input grayscale image.
            
        Returns:
            Binary image.
        """
        self.logger.step(5, "Creating binary image")
        
        # Apply adaptive thresholding (better for embossed Braille)
        binary = cv2.adaptiveThreshold(
            image,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV,
            blockSize=11,
            C=2
        )
        
        # Morphological operations to clean up
        kernel = np.ones((2, 2), np.uint8)
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        
        return binary
    
    def detect_embossed_braille(self, image: np.ndarray) -> np.ndarray:
        """
        Special processing for embossed (mechanical) Braille.
        Detects raised dots through shadow analysis.
        
        Args:
            image: Input grayscale image.
            
        Returns:
            Binary image highlighting embossed dots.
        """
        self.logger.info("Processing for embossed Braille detection")
        
        # Apply morphological gradient to detect raised areas
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        gradient = cv2.morphologyEx(image, cv2.MORPH_GRADIENT, kernel)
        
        # Threshold gradient image
        _, binary = cv2.threshold(gradient, 30, 255, cv2.THRESH_BINARY)
        
        # Find circular regions (dots)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        
        return binary
    
    def get_original_image(self) -> Optional[np.ndarray]:
        """Get the original loaded image."""
        return self.original_image
    
    def get_processed_image(self) -> Optional[np.ndarray]:
        """Get the processed color image."""
        return self.processed_image
    
    def get_grayscale_image(self) -> Optional[np.ndarray]:
        """Get the grayscale processed image."""
        return self.grayscale_image
    
    def get_binary_image(self) -> Optional[np.ndarray]:
        """Get the binary thresholded image."""
        return self.binary_image
    
    def get_image_info(self) -> dict:
        """Get information about the current image."""
        if self.original_image is None:
            return {"loaded": False}
        
        return {
            "loaded": True,
            "original_shape": self.original_image.shape,
            "processed_shape": self.processed_image.shape if self.processed_image is not None else None,
            "grayscale": self.grayscale_image is not None,
            "binary": self.binary_image is not None,
        }
    
    def save_processed_image(self, output_path: str, 
                             image_type: str = "processed") -> bool:
        """
        Save a processed image to file.
        
        Args:
            output_path: Path to save the image.
            image_type: Type of image ('original', 'processed', 'grayscale', 'binary').
            
        Returns:
            True if successful, False otherwise.
        """
        image_map = {
            "original": self.original_image,
            "processed": self.processed_image,
            "grayscale": self.grayscale_image,
            "binary": self.binary_image,
        }
        
        image = image_map.get(image_type)
        
        if image is None:
            self.logger.error(f"No {image_type} image available to save")
            return False
        
        try:
            cv2.imwrite(output_path, image)
            self.logger.info(f"Saved {image_type} image to: {output_path}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to save image: {e}")
            return False
    
    def resize_for_display(self, image: np.ndarray, 
                           max_width: int = 800, 
                           max_height: int = 600) -> np.ndarray:
        """
        Resize image for display while maintaining aspect ratio.
        
        Args:
            image: Input image.
            max_width: Maximum display width.
            max_height: Maximum display height.
            
        Returns:
            Resized image.
        """
        height, width = image.shape[:2]
        
        # Calculate scaling factor
        scale_w = max_width / width
        scale_h = max_height / height
        scale = min(scale_w, scale_h, 1.0)  # Don't upscale
        
        if scale < 1.0:
            new_width = int(width * scale)
            new_height = int(height * scale)
            return cv2.resize(image, (new_width, new_height), 
                            interpolation=cv2.INTER_AREA)
        
        return image


def create_test_braille_image(output_path: str = "test_images/test_braille.png") -> str:
    """
    Create a simple test image with Braille-like dots.
    Useful for testing without a real Braille document.
    
    Args:
        output_path: Path to save the test image.
        
    Returns:
        Path to the created image.
    """
    # Create white background
    height, width = 400, 600
    image = np.ones((height, width, 3), dtype=np.uint8) * 255
    
    # Braille dot parameters
    dot_radius = 8
    dot_spacing_h = 20  # Horizontal spacing within cell
    dot_spacing_v = 20  # Vertical spacing within cell
    cell_spacing = 50   # Spacing between cells
    
    # Draw some Braille cells (H E L L O pattern)
    patterns = [
        [(0, 0), (1, 0), (2, 0)],              # H: dots 1,2,5 -> adjusted for visual
        [(0, 0), (2, 0)],                       # E: dots 1,5
        [(0, 0), (1, 0), (2, 0)],              # L: dots 1,2,3
        [(0, 0), (1, 0), (2, 0)],              # L: dots 1,2,3
        [(0, 0), (2, 0), (1, 1)],              # O: dots 1,3,5
    ]
    
    start_x, start_y = 100, 150
    
    for cell_idx, pattern in enumerate(patterns):
        cell_x = start_x + cell_idx * cell_spacing
        
        for dot_row, dot_col in pattern:
            x = cell_x + dot_col * dot_spacing_h
            y = start_y + dot_row * dot_spacing_v
            
            # Draw filled circle for dot
            cv2.circle(image, (x, y), dot_radius, (50, 50, 50), -1)
            
            # Add slight 3D effect (shadow) for embossed look
            cv2.circle(image, (x+2, y+2), dot_radius, (100, 100, 100), -1)
            cv2.circle(image, (x, y), dot_radius, (30, 30, 30), -1)
    
    # Add title
    cv2.putText(image, "Test Braille Pattern", (150, 50), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    
    # Ensure output directory exists
    output_path_obj = Path(output_path)
    output_path_obj.parent.mkdir(parents=True, exist_ok=True)
    
    # Save image
    cv2.imwrite(str(output_path_obj), image)
    
    return str(output_path_obj)


def test_image_processor() -> None:
    """Test the image processor functionality."""
    logger = get_logger()
    
    logger.section("IMAGE PROCESSOR TEST")
    
    # Create test image
    logger.info("Creating test Braille image...")
    test_image_path = create_test_braille_image()
    logger.success(f"Test image created: {test_image_path}")
    
    # Initialize processor
    processor = ImageProcessor()
    
    # Load test image
    logger.subsection("Loading Image")
    if processor.load_image(test_image_path):
        logger.success("Image loaded successfully")
        
        # Get image info
        info = processor.get_image_info()
        logger.info(f"Image info: {info}")
        
        # Process image
        logger.subsection("Processing Image")
        processed = processor.process_image()
        
        if processed is not None:
            logger.success("Image processed successfully")
            
            # Save processed images
            processor.save_processed_image("test_images/processed.png", "processed")
            processor.save_processed_image("test_images/grayscale.png", "grayscale")
            processor.save_processed_image("test_images/binary.png", "binary")
            
            logger.info("Processed images saved to test_images/")
        
    else:
        logger.error("Failed to load test image")
    
    logger.section("IMAGE PROCESSOR TEST COMPLETE")


if __name__ == "__main__":
    test_image_processor()

# ═══════════════════════════════════════════════════════════════
# END OF FILE: braille_reader/src/core/image_processor.py
# ═══════════════════════════════════════════════════════════════