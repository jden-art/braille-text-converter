# ═══════════════════════════════════════════════════════════════
# FILE: braille_reader/src/utils/export_handler.py
# Braille Reader - Export Handler Module (FIXED)
# Cross-platform compatible (Windows 10 & Raspberry Pi OS)
# ═══════════════════════════════════════════════════════════════

"""
Export Handler Module (FIXED)
Provides export functionality for detected Braille text.
Supports TXT, PDF, and CSV formats with timestamps and metadata.

FIX: Updated fpdf2 API calls and fixed PDF rendering issues.
"""

import sys
import csv
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

# PDF library imports
try:
    from fpdf import FPDF
    from fpdf.enums import XPos, YPos
    FPDF_AVAILABLE = True
except ImportError:
    FPDF_AVAILABLE = False
    XPos = None
    YPos = None

try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import inch
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

from src.utils.logger import get_logger
from src.utils.config import get_config


class ExportHandler:
    """
    Handles exporting detected Braille text to various formats.
    Supports TXT, PDF, and CSV exports.
    """
    
    def __init__(self):
        """Initialize the export handler."""
        self.logger = get_logger()
        self.config = get_config()
        
        # Get output directory
        self.output_dir = self.config.get_output_directory()
        
        # Check PDF availability
        self.pdf_available = FPDF_AVAILABLE or REPORTLAB_AVAILABLE
        if FPDF_AVAILABLE:
            self.pdf_library = "fpdf"
        elif REPORTLAB_AVAILABLE:
            self.pdf_library = "reportlab"
        else:
            self.pdf_library = None
            self.logger.warning("No PDF library available. Install fpdf2 or reportlab.")
        
        self.logger.info("ExportHandler initialized")
        self.logger.debug(f"Output directory: {self.output_dir}")
        self.logger.debug(f"PDF library: {self.pdf_library or 'None'}")
    
    def _generate_filename(self, base_name: str, extension: str, 
                           include_timestamp: bool = True) -> str:
        """
        Generate a filename with optional timestamp.
        
        Args:
            base_name: Base name for the file.
            extension: File extension (without dot).
            include_timestamp: Whether to include timestamp in filename.
            
        Returns:
            Generated filename.
        """
        if include_timestamp:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{base_name}_{timestamp}.{extension}"
        else:
            filename = f"{base_name}.{extension}"
        
        return filename
    
    def _get_metadata(self, source_file: Optional[str] = None) -> Dict[str, str]:
        """
        Get metadata for export files.
        
        Args:
            source_file: Optional source image filename.
            
        Returns:
            Dictionary of metadata.
        """
        return {
            "application": self.config.get("app_name", "Braille Reader"),
            "version": self.config.get("version", "1.0.0"),
            "export_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "source_file": source_file or "Unknown",
            "platform": self.config.get_platform(),
        }
    
    def export_txt(self, text: str, 
                   filename: Optional[str] = None,
                   source_file: Optional[str] = None,
                   include_metadata: bool = True,
                   include_timestamp: bool = True) -> Optional[str]:
        """
        Export text to a TXT file.
        
        Args:
            text: Text to export.
            filename: Optional custom filename (without extension).
            source_file: Optional source image filename for metadata.
            include_metadata: Whether to include metadata header.
            include_timestamp: Whether to include timestamp in filename.
            
        Returns:
            Path to exported file, or None on failure.
        """
        if not text:
            self.logger.warning("No text to export")
            return None
        
        try:
            # Generate filename
            base_name = filename or "braille_output"
            file_name = self._generate_filename(base_name, "txt", include_timestamp)
            file_path = self.output_dir / file_name
            
            # Build content
            content_lines = []
            
            if include_metadata:
                metadata = self._get_metadata(source_file)
                content_lines.append("=" * 60)
                content_lines.append("BRAILLE READER - EXPORTED TEXT")
                content_lines.append("=" * 60)
                content_lines.append(f"Application: {metadata['application']} v{metadata['version']}")
                content_lines.append(f"Export Date: {metadata['export_date']}")
                content_lines.append(f"Source File: {metadata['source_file']}")
                content_lines.append(f"Platform: {metadata['platform']}")
                content_lines.append("=" * 60)
                content_lines.append("")
                content_lines.append("DETECTED TEXT:")
                content_lines.append("-" * 40)
                content_lines.append("")
            
            content_lines.append(text)
            
            if include_metadata:
                content_lines.append("")
                content_lines.append("-" * 40)
                content_lines.append("END OF FILE")
            
            # Write file
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(content_lines))
            
            self.logger.success(f"Exported TXT: {file_path}")
            return str(file_path)
            
        except Exception as e:
            self.logger.error(f"Failed to export TXT: {e}")
            return None
    
    def export_pdf(self, text: str,
                   filename: Optional[str] = None,
                   source_file: Optional[str] = None,
                   title: str = "Braille Reader Output",
                   include_timestamp: bool = True) -> Optional[str]:
        """
        Export text to a PDF file.
        
        Args:
            text: Text to export.
            filename: Optional custom filename (without extension).
            source_file: Optional source image filename for metadata.
            title: Title for the PDF document.
            include_timestamp: Whether to include timestamp in filename.
            
        Returns:
            Path to exported file, or None on failure.
        """
        if not text:
            self.logger.warning("No text to export")
            return None
        
        if not self.pdf_available:
            self.logger.error("No PDF library available")
            return None
        
        try:
            # Generate filename
            base_name = filename or "braille_output"
            file_name = self._generate_filename(base_name, "pdf", include_timestamp)
            file_path = self.output_dir / file_name
            
            metadata = self._get_metadata(source_file)
            
            if self.pdf_library == "fpdf":
                self._export_pdf_fpdf(str(file_path), text, title, metadata)
            else:
                self._export_pdf_reportlab(str(file_path), text, title, metadata)
            
            self.logger.success(f"Exported PDF: {file_path}")
            return str(file_path)
            
        except Exception as e:
            self.logger.error(f"Failed to export PDF: {e}")
            return None
    
    def _export_pdf_fpdf(self, file_path: str, text: str, 
                          title: str, metadata: Dict[str, str]) -> None:
        """Export PDF using fpdf2 library (FIXED for v2.5+)."""
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        
        # Set document info
        pdf.set_title(title)
        pdf.set_author(metadata['application'])
        pdf.set_creator(f"{metadata['application']} v{metadata['version']}")
        
        # Title
        pdf.set_font('Helvetica', 'B', 18)
        pdf.cell(0, 12, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C')
        pdf.ln(5)
        
        # Metadata section
        pdf.set_font('Helvetica', '', 9)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(0, 5, f"Application: {metadata['application']} v{metadata['version']}", 
                 new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.cell(0, 5, f"Export Date: {metadata['export_date']}", 
                 new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.cell(0, 5, f"Source: {metadata['source_file']}", 
                 new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(8)
        
        # Separator line
        pdf.set_draw_color(200, 200, 200)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(8)
        
        # Content header
        pdf.set_font('Helvetica', 'B', 12)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(0, 8, "Detected Braille Text:", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(5)
        
        # Main text content
        pdf.set_font('Courier', '', 11)
        
        # Handle multi-line text safely
        for line in text.split('\n'):
            if line.strip():
                # Use multi_cell for text wrapping
                pdf.multi_cell(0, 6, line)
            else:
                pdf.ln(4)
        
        # Footer
        pdf.ln(12)
        pdf.set_draw_color(200, 200, 200)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(5)
        pdf.set_font('Helvetica', 'I', 8)
        pdf.set_text_color(128, 128, 128)
        pdf.cell(0, 5, f"Generated by {metadata['application']} on {metadata['platform']}", 
                 new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C')
        
        # Save
        pdf.output(file_path)
    
    def _export_pdf_reportlab(self, file_path: str, text: str,
                               title: str, metadata: Dict[str, str]) -> None:
        """Export PDF using reportlab library."""
        c = canvas.Canvas(file_path, pagesize=letter)
        width, height = letter
        
        # Title
        c.setFont("Helvetica-Bold", 18)
        c.drawCentredString(width / 2, height - 50, title)
        
        # Metadata
        c.setFont("Helvetica", 9)
        c.setFillColorRGB(0.4, 0.4, 0.4)
        y = height - 80
        c.drawString(50, y, f"Application: {metadata['application']} v{metadata['version']}")
        y -= 12
        c.drawString(50, y, f"Export Date: {metadata['export_date']}")
        y -= 12
        c.drawString(50, y, f"Source: {metadata['source_file']}")
        
        # Line separator
        y -= 15
        c.setStrokeColorRGB(0.8, 0.8, 0.8)
        c.line(50, y, width - 50, y)
        
        # Content header
        y -= 25
        c.setFont("Helvetica-Bold", 12)
        c.setFillColorRGB(0, 0, 0)
        c.drawString(50, y, "Detected Braille Text:")
        
        # Main text
        y -= 20
        c.setFont("Courier", 11)
        
        for line in text.split('\n'):
            if y < 50:  # New page if needed
                c.showPage()
                y = height - 50
                c.setFont("Courier", 11)
            
            c.drawString(50, y, line)
            y -= 14
        
        # Footer
        c.setFont("Helvetica-Oblique", 8)
        c.setFillColorRGB(0.5, 0.5, 0.5)
        c.drawCentredString(width / 2, 30, 
                           f"Generated by {metadata['application']} on {metadata['platform']}")
        
        c.save()
    
    def export_csv(self, text: str,
                   cells_data: Optional[List[Dict[str, Any]]] = None,
                   filename: Optional[str] = None,
                   source_file: Optional[str] = None,
                   include_timestamp: bool = True) -> Optional[str]:
        """
        Export text and detection data to a CSV file.
        
        Args:
            text: Detected text.
            cells_data: Optional list of cell dictionaries with detection data.
            filename: Optional custom filename (without extension).
            source_file: Optional source image filename.
            include_timestamp: Whether to include timestamp in filename.
            
        Returns:
            Path to exported file, or None on failure.
        """
        if not text and not cells_data:
            self.logger.warning("No data to export")
            return None
        
        try:
            # Generate filename
            base_name = filename or "braille_output"
            file_name = self._generate_filename(base_name, "csv", include_timestamp)
            file_path = self.output_dir / file_name
            
            metadata = self._get_metadata(source_file)
            
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                
                # Metadata header
                writer.writerow(["# Braille Reader Export"])
                writer.writerow(["# Application", metadata['application']])
                writer.writerow(["# Version", metadata['version']])
                writer.writerow(["# Export Date", metadata['export_date']])
                writer.writerow(["# Source File", metadata['source_file']])
                writer.writerow([])
                
                # Full text section
                writer.writerow(["FULL_TEXT"])
                writer.writerow([text])
                writer.writerow([])
                
                # Cell-by-cell data if provided
                if cells_data:
                    writer.writerow(["CELL_DATA"])
                    writer.writerow(["Cell_Number", "Character", "Dots", "X", "Y", 
                                    "Width", "Height", "Confidence"])
                    
                    for i, cell in enumerate(cells_data):
                        writer.writerow([
                            i + 1,
                            cell.get('character', ''),
                            str(cell.get('dots', '')),
                            cell.get('x', ''),
                            cell.get('y', ''),
                            cell.get('width', ''),
                            cell.get('height', ''),
                            f"{cell.get('confidence', 0) * 100:.1f}%"
                        ])
                else:
                    # Character-by-character breakdown
                    writer.writerow(["CHARACTER_DATA"])
                    writer.writerow(["Position", "Character"])
                    
                    for i, char in enumerate(text):
                        writer.writerow([i + 1, char])
            
            self.logger.success(f"Exported CSV: {file_path}")
            return str(file_path)
            
        except Exception as e:
            self.logger.error(f"Failed to export CSV: {e}")
            return None
    
    def export_all(self, text: str,
                   cells_data: Optional[List[Dict[str, Any]]] = None,
                   base_filename: Optional[str] = None,
                   source_file: Optional[str] = None) -> Dict[str, Optional[str]]:
        """
        Export to all available formats (TXT, PDF, CSV).
        
        Args:
            text: Text to export.
            cells_data: Optional cell data for CSV.
            base_filename: Base filename for all exports.
            source_file: Source image filename.
            
        Returns:
            Dictionary with format keys and file paths (or None if failed).
        """
        results = {}
        
        base = base_filename or "braille_export"
        
        # Export TXT
        results['txt'] = self.export_txt(
            text, filename=base, source_file=source_file
        )
        
        # Export PDF
        results['pdf'] = self.export_pdf(
            text, filename=base, source_file=source_file
        )
        
        # Export CSV
        results['csv'] = self.export_csv(
            text, cells_data=cells_data, filename=base, source_file=source_file
        )
        
        # Log summary
        success_count = sum(1 for v in results.values() if v is not None)
        self.logger.info(f"Exported {success_count}/3 formats successfully")
        
        return results
    
    def get_output_directory(self) -> Path:
        """Get the output directory path."""
        return self.output_dir
    
    def set_output_directory(self, path: str) -> bool:
        """
        Set custom output directory.
        
        Args:
            path: Path to output directory.
            
        Returns:
            True if directory was set successfully.
        """
        try:
            new_dir = Path(path)
            new_dir.mkdir(parents=True, exist_ok=True)
            self.output_dir = new_dir
            self.logger.info(f"Output directory set to: {new_dir}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to set output directory: {e}")
            return False
    
    def get_available_formats(self) -> List[str]:
        """Get list of available export formats."""
        formats = ['txt', 'csv']
        if self.pdf_available:
            formats.append('pdf')
        return formats


# Global export handler instance
_export_handler_instance: Optional[ExportHandler] = None


def get_export_handler() -> ExportHandler:
    """
    Get the global export handler instance.
    
    Returns:
        ExportHandler: The singleton export handler instance.
    """
    global _export_handler_instance
    if _export_handler_instance is None:
        _export_handler_instance = ExportHandler()
    return _export_handler_instance


def test_export_handler() -> None:
    """Test the export handler functionality."""
    logger = get_logger()
    
    logger.section("EXPORT HANDLER TEST")
    
    # Create handler
    handler = get_export_handler()
    
    # Test data
    test_text = "hello world\nthis is a test\nbraille reader"
    test_cells = [
        {"character": "h", "dots": (1, 2, 5), "x": 10, "y": 20, "width": 30, "height": 45, "confidence": 0.95},
        {"character": "e", "dots": (1, 5), "x": 50, "y": 20, "width": 30, "height": 45, "confidence": 0.92},
        {"character": "l", "dots": (1, 2, 3), "x": 90, "y": 20, "width": 30, "height": 45, "confidence": 0.88},
        {"character": "l", "dots": (1, 2, 3), "x": 130, "y": 20, "width": 30, "height": 45, "confidence": 0.90},
        {"character": "o", "dots": (1, 3, 5), "x": 170, "y": 20, "width": 30, "height": 45, "confidence": 0.93},
    ]
    
    # Show available formats
    formats = handler.get_available_formats()
    logger.info(f"Available formats: {formats}")
    logger.info(f"Output directory: {handler.get_output_directory()}")
    
    # Test TXT export
    logger.subsection("Testing TXT Export")
    txt_path = handler.export_txt(test_text, filename="test_export", source_file="test_image.png")
    if txt_path:
        logger.success(f"TXT exported: {txt_path}")
    else:
        logger.error("TXT export failed")
    
    # Test PDF export
    logger.subsection("Testing PDF Export")
    if handler.pdf_available:
        pdf_path = handler.export_pdf(test_text, filename="test_export", source_file="test_image.png")
        if pdf_path:
            logger.success(f"PDF exported: {pdf_path}")
        else:
            logger.error("PDF export failed")
    else:
        logger.warning("PDF export not available (no PDF library)")
    
    # Test CSV export
    logger.subsection("Testing CSV Export")
    csv_path = handler.export_csv(test_text, cells_data=test_cells, filename="test_export", source_file="test_image.png")
    if csv_path:
        logger.success(f"CSV exported: {csv_path}")
    else:
        logger.error("CSV export failed")
    
    # Test export all
    logger.subsection("Testing Export All")
    results = handler.export_all(
        test_text,
        cells_data=test_cells,
        base_filename="test_all_formats",
        source_file="test_image.png"
    )
    
    for fmt, path in results.items():
        if path:
            logger.success(f"{fmt.upper()}: {path}")
        else:
            logger.warning(f"{fmt.upper()}: Not exported")
    
    logger.section("EXPORT HANDLER TEST COMPLETE")


if __name__ == "__main__":
    test_export_handler()

# ═══════════════════════════════════════════════════════════════
# END OF FILE: braille_reader/src/utils/export_handler.py
# ═══════════════════════════════════════════════════════════════