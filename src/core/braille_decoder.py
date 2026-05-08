# ═══════════════════════════════════════════════════════════════
# FILE: braille_reader/src/core/braille_decoder.py
# Braille Reader - Grade 1 US Braille Decoder (SILENT MODE)
# Cross-platform compatible (Windows 10 & Raspberry Pi OS)
# ═══════════════════════════════════════════════════════════════

"""
Braille Decoder Module - COMPLETELY SILENT VERSION
No console output during detection. All logging is internal only.
No print statements. No stdout/stderr output.
No text overlays on the output image - clean visualization only.
"""

import sys
import math
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Set
from dataclasses import dataclass, field
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

try:
    import cv2
    _CV2_AVAILABLE = True
except ImportError:
    _CV2_AVAILABLE = False

# Only import logger and config - no console output
try:
    from src.utils.logger import get_logger
    from src.utils.config import get_config
    from src.resources.braille_map import get_braille_mapper
except ImportError:
    # Silent fallback
    get_logger = lambda: None
    get_config = lambda: None
    get_braille_mapper = lambda: None


# ═══════════════════════════════════════════════════════════════
# BRAILLE PATTERN LOOKUP TABLE (Grade 1 US Braille)
# ═══════════════════════════════════════════════════════════════

BRAILLE_PATTERNS = {
    "100000": "a", "110000": "b", "100100": "c", "100110": "d",
    "100010": "e", "110100": "f", "110110": "g", "110010": "h",
    "010100": "i", "010110": "j", "101000": "k", "111000": "l",
    "101100": "m", "101110": "n", "101010": "o", "111100": "p",
    "111110": "q", "111010": "r", "011100": "s", "011110": "t",
    "101001": "u", "111001": "v", "010111": "w", "101101": "x",
    "101111": "y", "101011": "z",
    "010000": ",", "011000": ";", "011010": ":",
    "010010": ".", "011001": "!", "010011": "?",
    "001000": "'", "001001": "-", "001111": "#",
    "000001": "[CAP]", "000000": " ",
}


# ═══════════════════════════════════════════════════════════════
# DATA CLASSES
# ═══════════════════════════════════════════════════════════════

@dataclass
class Dot:
    """Represents a single detected Braille dot."""
    x: float
    y: float
    size: int


@dataclass
class GridPosition:
    """Represents one of the 6 positions in the Braille grid."""
    position: int
    x: float
    y: float
    has_dot: bool
    matched_dot: Optional[Dot] = None


@dataclass
class Cell:
    """Represents a single Braille cell."""
    dots: List[Dot]
    center_x: float
    center_y: float
    min_x: float = 0
    min_y: float = 0
    max_x: float = 0
    max_y: float = 0
    pattern: str = ""
    character: str = ""
    grid_positions: List[GridPosition] = field(default_factory=list)
    has_space_before: bool = False


@dataclass
class CalibrationData:
    """Calibration measurements - FIXED values."""
    reference_diameter: float
    dot_spacing: float
    tolerance: float
    cell_width: float
    word_gap_threshold: float


@dataclass
class DecoderStats:
    """Statistics from the decoding process."""
    dots_detected: int
    cells_found: int
    words_detected: int
    reference_diameter: float
    dot_spacing: float
    tolerance: float
    word_gap_threshold: float


@dataclass
class BrailleCell:
    """Output cell format."""
    x: int
    y: int
    width: int
    height: int
    dots: Tuple[int, ...]
    character: str
    confidence: float
    matrix: List[List[bool]] = field(default_factory=list)
    dot_objects: List[Dot] = field(default_factory=list)


@dataclass
class BrailleDetectionResult:
    """Complete detection result."""
    cells: List[BrailleCell]
    text: str
    lines: List[str]
    total_cells: int
    confidence: float
    processing_time_ms: float
    image_size: Tuple[int, int]
    stats: Optional[DecoderStats] = None


# ═══════════════════════════════════════════════════════════════
# COLORS FOR VISUALIZATION (BGR format)
# ═══════════════════════════════════════════════════════════════

class Colors:
    """Color constants for debug visualization."""
    GREEN = (96, 174, 39)
    GREEN_BORDER = (60, 174, 39)
    GRAY = (166, 165, 149)
    GRAY_LIGHT = (200, 200, 200)
    BLUE = (219, 152, 52)
    PURPLE = (182, 89, 155)
    YELLOW = (0, 215, 255)
    WHITE = (255, 255, 255)
    BLACK = (0, 0, 0)


# ═══════════════════════════════════════════════════════════════
# MAIN DECODER CLASS
# ═══════════════════════════════════════════════════════════════

class BrailleDecoder:
    """
    Grade 1 US Braille Decoder - COMPLETELY SILENT MODE.
    No console output during detection.
    No print statements anywhere in this class.
    No text overlays on debug image - clean visualization only.
    """
    
    def __init__(self):
        """Initialize the decoder silently."""
        # Silent initialization - no console output
        self.logger = None
        self.config = None
        self.mapper = None
        
        try:
            self.logger = get_logger()
        except:
            pass
        
        try:
            self.config = get_config()
        except:
            pass
        
        try:
            self.mapper = get_braille_mapper()
        except:
            pass
        
        self.last_result: Optional[BrailleDetectionResult] = None
        self.debug_image: Optional[np.ndarray] = None
        self.stats: Optional[DecoderStats] = None
        
        # Check OpenCV availability silently
        self._cv2_available = _CV2_AVAILABLE
    
    def is_available(self) -> bool:
        """Check if decoder is available (OpenCV installed)."""
        return self._cv2_available
    
    def decode_image(self, image: np.ndarray, debug: bool = False) -> BrailleDetectionResult:
        """
        Main entry point: Decode Braille from an image.
        COMPLETELY SILENT - No console output whatsoever.
        
        Args:
            image: Input image as numpy array
            debug: Whether to generate debug visualization
            
        Returns:
            BrailleDetectionResult with decoded text and metadata
        """
        import time
        start_time = time.time()
        
        try:
            # Get image dimensions
            if len(image.shape) == 3:
                height, width = image.shape[:2]
            else:
                height, width = image.shape
            
            # Step 1: Preprocess
            gray, binary, threshold = self._preprocess_image(image)
            
            # Step 2: Detect dots
            dots = self._detect_dots(binary, width, height)
            
            if len(dots) == 0:
                return self._empty_result(width, height, start_time, image, debug)
            
            # Sort dots
            dots.sort(key=lambda d: (d.y, d.x))
            
            # Step 3: Calibrate
            calibration = self._calibrate(dots)
            
            # Step 4: Group dots into cells
            cells = self._group_dots_into_cells(dots, calibration)
            
            if len(cells) == 0:
                return self._empty_result(width, height, start_time, image, debug)
            
            # Step 5: Detect word gaps
            cells, word_count = self._detect_word_gaps(cells, calibration)
            
            # Step 6: Decode cells
            for cell in cells:
                self._decode_cell(cell, calibration)
            
            # Step 7: Assemble output
            text = self._assemble_output(cells)
            
            elapsed_ms = (time.time() - start_time) * 1000
            
            # Create stats
            self.stats = DecoderStats(
                dots_detected=len(dots),
                cells_found=len(cells),
                words_detected=word_count,
                reference_diameter=calibration.reference_diameter,
                dot_spacing=calibration.dot_spacing,
                tolerance=calibration.tolerance,
                word_gap_threshold=calibration.word_gap_threshold
            )
            
            # Create debug image if requested (NO TEXT OVERLAYS)
            if debug and self._cv2_available:
                self.debug_image = self._create_debug_image(image, dots, cells, calibration)
            
            # Build result
            output_cells = self._convert_to_output_cells(cells, calibration)
            
            result = BrailleDetectionResult(
                cells=output_cells,
                text=text,
                lines=[text],
                total_cells=len(cells),
                confidence=0.9 if len(cells) > 0 else 0.0,
                processing_time_ms=elapsed_ms,
                image_size=(width, height),
                stats=self.stats
            )
            
            self.last_result = result
            return result
            
        except Exception:
            # Silent error handling - no console output
            return self._empty_result(
                image.shape[1] if len(image.shape) > 1 else 0,
                image.shape[0] if len(image.shape) > 0 else 0,
                start_time, image, debug
            )
    
    def _preprocess_image(self, image: np.ndarray) -> Tuple[np.ndarray, np.ndarray, float]:
        """Convert to grayscale and apply binary thresholding."""
        if len(image.shape) == 3:
            gray = np.mean(image, axis=2).astype(np.uint8)
        else:
            gray = image.copy()
        
        average_brightness = np.mean(gray)
        threshold = average_brightness * 0.55
        binary = np.where(gray < threshold, 0, 255).astype(np.uint8)
        
        return gray, binary, threshold
    
    def _detect_dots(self, binary: np.ndarray, width: int, height: int) -> List[Dot]:
        """Detect dots using 8-connected flood fill."""
        visited = np.zeros((height, width), dtype=bool)
        dots = []
        
        for y in range(height):
            for x in range(width):
                if binary[y, x] == 0 and not visited[y, x]:
                    cluster = self._flood_fill_8connected(binary, visited, x, y, width, height)
                    
                    if len(cluster) > 3:
                        sum_x = sum(p[0] for p in cluster)
                        sum_y = sum(p[1] for p in cluster)
                        center_x = sum_x / len(cluster)
                        center_y = sum_y / len(cluster)
                        
                        dots.append(Dot(x=center_x, y=center_y, size=len(cluster)))
        
        return dots
    
    def _flood_fill_8connected(self, binary: np.ndarray, visited: np.ndarray,
                                start_x: int, start_y: int,
                                width: int, height: int) -> List[Tuple[int, int]]:
        """8-connected flood fill algorithm."""
        cluster = []
        stack = [(start_x, start_y)]
        
        neighbors = [
            (-1, -1), (0, -1), (1, -1),
            (-1, 0),          (1, 0),
            (-1, 1),  (0, 1),  (1, 1)
        ]
        
        while stack and len(cluster) < 10000:
            x, y = stack.pop()
            
            if x < 0 or x >= width or y < 0 or y >= height:
                continue
            if visited[y, x] or binary[y, x] != 0:
                continue
            
            visited[y, x] = True
            cluster.append((x, y))
            
            for dx, dy in neighbors:
                stack.append((x + dx, y + dy))
        
        return cluster
    
    def _calibrate(self, dots: List[Dot]) -> CalibrationData:
        """Calculate calibration measurements from detected dots."""
        total_size = sum(d.size for d in dots)
        average_size = total_size / len(dots)
        
        reference_diameter = 2 * math.sqrt(average_size / math.pi)
        dot_spacing = reference_diameter * 1.5
        tolerance = reference_diameter * 0.7
        cell_width = dot_spacing * 2
        word_gap_threshold = cell_width * 1.8
        
        return CalibrationData(
            reference_diameter=reference_diameter,
            dot_spacing=dot_spacing,
            tolerance=tolerance,
            cell_width=cell_width,
            word_gap_threshold=word_gap_threshold
        )
    
    def _group_dots_into_cells(self, dots: List[Dot], cal: CalibrationData) -> List[Cell]:
        """Group dots into Braille cells using spatial proximity."""
        max_within_cell = math.sqrt(cal.dot_spacing**2 + (2 * cal.dot_spacing)**2) * 1.2
        
        visited = [False] * len(dots)
        cells = []
        
        for i, dot in enumerate(dots):
            if visited[i]:
                continue
            
            cell_dots = [dot]
            visited[i] = True
            
            changed = True
            while changed:
                changed = False
                for j, other_dot in enumerate(dots):
                    if visited[j]:
                        continue
                    
                    for cell_dot in cell_dots:
                        dx = abs(other_dot.x - cell_dot.x)
                        dy = abs(other_dot.y - cell_dot.y)
                        dist = math.sqrt(dx**2 + dy**2)
                        
                        if (dx <= cal.dot_spacing * 1.3 and 
                            dy <= cal.dot_spacing * 2.3 and 
                            dist < max_within_cell):
                            cell_dots.append(other_dot)
                            visited[j] = True
                            changed = True
                            break
            
            if 1 <= len(cell_dots) <= 6:
                center_x = sum(d.x for d in cell_dots) / len(cell_dots)
                center_y = sum(d.y for d in cell_dots) / len(cell_dots)
                min_x = min(d.x for d in cell_dots)
                min_y = min(d.y for d in cell_dots)
                max_x = max(d.x for d in cell_dots)
                max_y = max(d.y for d in cell_dots)
                
                cells.append(Cell(
                    dots=cell_dots,
                    center_x=center_x,
                    center_y=center_y,
                    min_x=min_x,
                    min_y=min_y,
                    max_x=max_x,
                    max_y=max_y
                ))
        
        cells = self._sort_cells_reading_order(cells, cal)
        return cells
    
    def _sort_cells_reading_order(self, cells: List[Cell], cal: CalibrationData) -> List[Cell]:
        """Sort cells in left-to-right, top-to-bottom reading order."""
        if not cells:
            return cells
        
        row_threshold = cal.dot_spacing * 2
        cells_by_y = sorted(cells, key=lambda c: c.center_y)
        
        rows = []
        current_row = [cells_by_y[0]]
        current_row_y = cells_by_y[0].center_y
        
        for cell in cells_by_y[1:]:
            if abs(cell.center_y - current_row_y) < row_threshold:
                current_row.append(cell)
            else:
                rows.append(current_row)
                current_row = [cell]
                current_row_y = cell.center_y
        
        if current_row:
            rows.append(current_row)
        
        sorted_cells = []
        for row in rows:
            row_sorted = sorted(row, key=lambda c: c.center_x)
            sorted_cells.extend(row_sorted)
        
        return sorted_cells
    
    def _detect_word_gaps(self, cells: List[Cell], cal: CalibrationData) -> Tuple[List[Cell], int]:
        """Detect word boundaries based on horizontal gaps."""
        if len(cells) <= 1:
            return cells, 1
        
        word_count = 1
        row_threshold = cal.dot_spacing * 2
        
        for i in range(1, len(cells)):
            current = cells[i]
            previous = cells[i - 1]
            
            if abs(current.center_y - previous.center_y) < row_threshold:
                gap = current.center_x - previous.center_x
                
                if gap > cal.word_gap_threshold:
                    current.has_space_before = True
                    word_count += 1
        
        return cells, word_count
    
    def _decode_cell(self, cell: Cell, cal: CalibrationData):
        """Decode a single Braille cell to its character."""
        grid_positions = [
            GridPosition(1, cell.min_x, cell.min_y, False),
            GridPosition(2, cell.min_x, cell.min_y + cal.dot_spacing, False),
            GridPosition(3, cell.min_x, cell.min_y + 2 * cal.dot_spacing, False),
            GridPosition(4, cell.min_x + cal.dot_spacing, cell.min_y, False),
            GridPosition(5, cell.min_x + cal.dot_spacing, cell.min_y + cal.dot_spacing, False),
            GridPosition(6, cell.min_x + cal.dot_spacing, cell.min_y + 2 * cal.dot_spacing, False),
        ]
        
        pattern = ""
        for grid_pos in grid_positions:
            for dot in cell.dots:
                dx = abs(dot.x - grid_pos.x)
                dy = abs(dot.y - grid_pos.y)
                
                if dx < cal.tolerance and dy < cal.tolerance:
                    grid_pos.has_dot = True
                    grid_pos.matched_dot = dot
                    break
            
            pattern += "1" if grid_pos.has_dot else "0"
        
        cell.pattern = pattern
        cell.grid_positions = grid_positions
        cell.character = BRAILLE_PATTERNS.get(pattern, "?")
    
    def _assemble_output(self, cells: List[Cell]) -> str:
        """Assemble final text from decoded cells."""
        output = ""
        is_capital = False
        is_number = False
        
        for cell in cells:
            if cell.has_space_before:
                output += " "
                is_number = False
            
            char = cell.character
            
            if char == "[CAP]":
                is_capital = True
                continue
            elif char == "[NUM]":
                is_number = True
                continue
            elif char == " ":
                is_number = False
                if not cell.has_space_before:
                    output += " "
                continue
            
            if is_number and char in "abcdefghij":
                number_map = {"a": "1", "b": "2", "c": "3", "d": "4", "e": "5",
                              "f": "6", "g": "7", "h": "8", "i": "9", "j": "0"}
                char = number_map.get(char, char)
            
            if is_capital:
                char = char.upper()
                is_capital = False
            
            output += char
        
        return output
    
    def _convert_to_output_cells(self, cells: List[Cell], cal: CalibrationData) -> List[BrailleCell]:
        """Convert internal cells to output format."""
        output_cells = []
        
        for cell in cells:
            dot_nums = tuple(gp.position for gp in cell.grid_positions if gp.has_dot)
            
            matrix = [[False, False], [False, False], [False, False]]
            for gp in cell.grid_positions:
                if gp.has_dot:
                    row = (gp.position - 1) % 3
                    col = (gp.position - 1) // 3
                    matrix[row][col] = True
            
            output_cells.append(BrailleCell(
                x=int(cell.min_x - cal.tolerance),
                y=int(cell.min_y - cal.tolerance),
                width=int(cell.max_x - cell.min_x + 2 * cal.tolerance),
                height=int(cell.max_y - cell.min_y + 2 * cal.tolerance),
                dots=dot_nums,
                character=cell.character,
                confidence=1.0 if cell.character != "?" else 0.5,
                matrix=matrix,
                dot_objects=cell.dots
            ))
        
        return output_cells
    
    def _empty_result(self, width: int, height: int, start_time: float,
                      image: np.ndarray, debug: bool) -> BrailleDetectionResult:
        """Create empty result when no Braille is detected."""
        import time
        elapsed = (time.time() - start_time) * 1000
        
        result = BrailleDetectionResult(
            cells=[], text="", lines=[], total_cells=0,
            confidence=0.0, processing_time_ms=elapsed,
            image_size=(width, height), stats=None
        )
        
        self.last_result = result
        
        if debug and self._cv2_available:
            if len(image.shape) == 2:
                self.debug_image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
            else:
                self.debug_image = image.copy()
        
        return result
    
    def _create_debug_image(self, original: np.ndarray, dots: List[Dot],
                            cells: List[Cell], cal: CalibrationData) -> np.ndarray:
        """
        Create debug visualization image with annotations.
        NO TEXT OVERLAYS - only visual markers for cells and dots.
        """
        if len(original.shape) == 2:
            debug = cv2.cvtColor(original, cv2.COLOR_GRAY2BGR)
        else:
            debug = original.copy()
        
        # Draw word gaps (visual indicators only, no text)
        for i in range(1, len(cells)):
            if cells[i].has_space_before:
                self._draw_word_gap(debug, cells[i-1], cells[i], cal)
        
        # Draw cells (visual indicators only, no text labels)
        for i, cell in enumerate(cells):
            self._draw_cell_visualization(debug, cell, cal, i + 1)
        
        # NO legend overlay
        # NO result bar overlay
        
        return debug
    
    def _draw_word_gap(self, img: np.ndarray, prev_cell: Cell, next_cell: Cell, cal: CalibrationData):
        """Draw word gap visualization between cells - NO TEXT."""
        gap_start_x = int(prev_cell.max_x + cal.tolerance)
        gap_end_x = int(next_cell.min_x - cal.tolerance)
        gap_y = int((prev_cell.center_y + next_cell.center_y) / 2)
        
        dash_length = 8
        gap_length = 4
        
        # Draw vertical dashed lines at gap boundaries
        for y in range(int(gap_y - 20), int(gap_y + 20), dash_length + gap_length):
            cv2.line(img, (gap_start_x, y), (gap_start_x, min(y + dash_length, int(gap_y + 20))), Colors.PURPLE, 2)
            cv2.line(img, (gap_end_x, y), (gap_end_x, min(y + dash_length, int(gap_y + 20))), Colors.PURPLE, 2)
        
        # Draw horizontal dashed line connecting gap
        for x in range(gap_start_x, gap_end_x, dash_length + gap_length):
            cv2.line(img, (x, gap_y), (min(x + dash_length, gap_end_x), gap_y), Colors.PURPLE, 2)
        
        # NO TEXT LABEL for "SPACE"
    
    def _draw_cell_visualization(self, img: np.ndarray, cell: Cell, cal: CalibrationData, cell_number: int):
        """Draw cell visualization with grid - NO TEXT LABELS."""
        padding = int(cal.tolerance)
        
        # Draw cell bounding box
        x1 = int(cell.min_x - padding)
        y1 = int(cell.min_y - padding)
        x2 = int(cell.max_x + padding)
        y2 = int(cell.max_y + padding)
        cv2.rectangle(img, (x1, y1), (x2, y2), Colors.BLUE, 2)
        
        # NO cell number text label
        
        # Draw grid positions
        for gp in cell.grid_positions:
            gx, gy = int(gp.x), int(gp.y)
            
            if gp.has_dot:
                # Filled dot - detected
                radius_fill = int(cal.tolerance * 0.5)
                radius_border = int(cal.tolerance * 0.7)
                
                cv2.circle(img, (gx, gy), radius_fill, Colors.GREEN, -1)
                cv2.circle(img, (gx, gy), radius_border, Colors.GREEN_BORDER, 2)
                # NO position number text
            else:
                # Empty position
                radius = int(cal.tolerance * 0.4)
                cv2.circle(img, (gx, gy), radius, Colors.GRAY_LIGHT, -1)
                cv2.circle(img, (gx, gy), radius, Colors.GRAY, 1)
                # NO position number text
        
        # NO character label below cell
        # NO pattern text below cell
    
    def get_debug_image(self) -> Optional[np.ndarray]:
        """Get the debug visualization image."""
        return self.debug_image
    
    def get_last_result(self) -> Optional[BrailleDetectionResult]:
        """Get the result from the last detection."""
        return self.last_result
    
    def get_stats(self) -> Optional[DecoderStats]:
        """Get the statistics from the last detection."""
        return self.stats


# ═══════════════════════════════════════════════════════════════
# SILENT TEST FUNCTION (Only runs when file is executed directly)
# ═══════════════════════════════════════════════════════════════

def _create_sample_braille_image() -> np.ndarray:
    """Create test image for 'HELLO WORLD' - internal use only."""
    height, width = 350, 700
    image = np.ones((height, width, 3), dtype=np.uint8) * 240
    
    if not _CV2_AVAILABLE:
        return image
    
    dot_radius = 12
    dot_spacing = 30
    cell_gap = 50
    word_gap = 100
    
    start_x = 60
    start_y = 150
    
    word1 = [
        [(0, 0), (1, 0), (1, 1)],
        [(0, 0), (1, 1)],
        [(0, 0), (1, 0), (2, 0)],
        [(0, 0), (1, 0), (2, 0)],
        [(0, 0), (2, 0), (1, 1)],
    ]
    
    word2 = [
        [(1, 0), (0, 1), (1, 1), (2, 1)],
        [(0, 0), (2, 0), (1, 1)],
        [(0, 0), (1, 0), (2, 0), (1, 1)],
        [(0, 0), (1, 0), (2, 0)],
        [(0, 0), (0, 1), (1, 1)],
    ]
    
    current_x = start_x
    
    for pattern in word1:
        for row, col in pattern:
            x = current_x + col * dot_spacing
            y = start_y + row * dot_spacing
            cv2.circle(image, (x, y), dot_radius, (30, 30, 30), -1)
        current_x += dot_spacing + cell_gap
    
    current_x += word_gap - cell_gap
    
    for pattern in word2:
        for row, col in pattern:
            x = current_x + col * dot_spacing
            y = start_y + row * dot_spacing
            cv2.circle(image, (x, y), dot_radius, (30, 30, 30), -1)
        current_x += dot_spacing + cell_gap
    
    return image


def _run_silent_test():
    """Run a silent self-test - returns True if successful."""
    try:
        image = _create_sample_braille_image()
        decoder = BrailleDecoder()
        result = decoder.decode_image(image, debug=True)
        return result.text.lower() == "hello world"
    except Exception:
        return False


# Only execute test when run directly - NO OUTPUT
if __name__ == "__main__":
    _run_silent_test()


# ═══════════════════════════════════════════════════════════════
# END OF FILE
# ═══════════════════════════════════════════════════════════════