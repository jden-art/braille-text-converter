# ═══════════════════════════════════════════════════════════════
# FILE: braille_reader/test_all.py
# Braille Reader - Comprehensive Test Script
# ═══════════════════════════════════════════════════════════════

"""
Comprehensive test script for the Braille Reader application.
Tests all major components and features.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

def test_imports():
    """Test all imports work."""
    print("\n" + "="*60)
    print("  TEST 1: IMPORTS")
    print("="*60)
    
    try:
        from src.utils.logger import get_logger
        print("  ✅ Logger")
        
        from src.utils.config import get_config
        print("  ✅ Config")
        
        from src.utils.export_handler import get_export_handler
        print("  ✅ Export Handler")
        
        from src.resources.braille_map import get_braille_mapper
        print("  ✅ Braille Mapper")
        
        from src.core.image_processor import ImageProcessor
        print("  ✅ Image Processor")
        
        from src.core.braille_decoder import BrailleDecoder
        print("  ✅ Braille Decoder")
        
        from src.core.camera_handler import CameraHandler
        print("  ✅ Camera Handler")
        
        from src.core.speech_engine import SpeechEngine
        print("  ✅ Speech Engine")
        
        print("\n  ✅ All imports successful!")
        return True
    except Exception as e:
        print(f"\n  ❌ Import failed: {e}")
        return False


def test_braille_detection():
    """Test Braille detection."""
    print("\n" + "="*60)
    print("  TEST 2: BRAILLE DETECTION")
    print("="*60)
    
    try:
        from src.core.braille_decoder import BrailleDecoder, create_sample_braille_image
        import cv2
        
        # Create sample
        print("  Creating sample 'HELLO' image...")
        img = create_sample_braille_image()
        
        # Save it
        Path("test_images").mkdir(exist_ok=True)
        cv2.imwrite("test_images/test_hello.png", img)
        print("  ✅ Sample saved: test_images/test_hello.png")
        
        # Decode
        decoder = BrailleDecoder()
        result = decoder.decode_image(img, debug=True)
        
        print(f"  Detected: '{result.text}'")
        print(f"  Expected: 'hello'")
        print(f"  Cells: {result.total_cells}")
        print(f"  Confidence: {result.confidence*100:.1f}%")
        
        # Save debug
        debug = decoder.get_debug_image()
        if debug is not None:
            cv2.imwrite("test_images/test_debug.png", debug)
            print("  ✅ Debug image saved: test_images/test_debug.png")
        
        if result.text == "hello":
            print("\n  ✅ Braille detection PASSED!")
            return True
        else:
            print(f"\n  ❌ Detection mismatch: got '{result.text}'")
            return False
            
    except Exception as e:
        print(f"\n  ❌ Detection test failed: {e}")
        return False


def test_export():
    """Test export functionality."""
    print("\n" + "="*60)
    print("  TEST 3: EXPORT")
    print("="*60)
    
    try:
        from src.utils.export_handler import get_export_handler
        
        handler = get_export_handler()
        test_text = "hello world"
        
        # TXT
        txt_path = handler.export_txt(test_text, filename="test")
        print(f"  TXT: {'✅ ' + txt_path if txt_path else '❌ Failed'}")
        
        # PDF
        pdf_path = handler.export_pdf(test_text, filename="test")
        print(f"  PDF: {'✅ ' + pdf_path if pdf_path else '❌ Failed (may be OK if no PDF lib)'}")
        
        # CSV
        csv_path = handler.export_csv(test_text, filename="test")
        print(f"  CSV: {'✅ ' + csv_path if csv_path else '❌ Failed'}")
        
        success = txt_path and csv_path
        print(f"\n  {'✅ Export test PASSED!' if success else '⚠️ Some exports failed'}")
        return success
        
    except Exception as e:
        print(f"\n  ❌ Export test failed: {e}")
        return False


def test_speech():
    """Test speech engine."""
    print("\n" + "="*60)
    print("  TEST 4: SPEECH ENGINE")
    print("="*60)
    
    try:
        from src.core.speech_engine import get_speech_engine
        
        engine = get_speech_engine()
        
        if engine.is_available():
            print("  ✅ Speech engine available")
            print(f"  Rate: {engine.get_rate()} WPM")
            print(f"  Volume: {engine.get_volume()}")
            
            voices = engine.get_voices()
            print(f"  Voices: {len(voices)}")
            
            print("\n  Speaking test phrase...")
            engine.speak_sync("Test successful")
            print("  ✅ Speech test PASSED!")
            return True
        else:
            print("  ⚠️ Speech engine not available")
            return False
            
    except Exception as e:
        print(f"\n  ❌ Speech test failed: {e}")
        return False


def test_camera():
    """Test camera detection."""
    print("\n" + "="*60)
    print("  TEST 5: CAMERA")
    print("="*60)
    
    try:
        from src.core.camera_handler import CameraHandler
        
        cameras = CameraHandler.list_available_cameras()
        
        if cameras:
            print(f"  ✅ Found {len(cameras)} camera(s): {cameras}")
            return True
        else:
            print("  ⚠️ No cameras found (OK if no camera connected)")
            return True  # Not a failure if no camera
            
    except Exception as e:
        print(f"\n  ❌ Camera test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("  BRAILLE READER - COMPREHENSIVE TEST")
    print("="*60)
    
    results = []
    
    results.append(("Imports", test_imports()))
    results.append(("Braille Detection", test_braille_detection()))
    results.append(("Export", test_export()))
    results.append(("Speech", test_speech()))
    results.append(("Camera", test_camera()))
    
    # Summary
    print("\n" + "="*60)
    print("  TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {name}: {status}")
    
    print(f"\n  Total: {passed}/{total} tests passed")
    print("="*60)
    
    if passed == total:
        print("\n  � ALL TESTS PASSED! The application is ready.\n")
    else:
        print("\n  ⚠️ Some tests failed. Check output above.\n")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

# ═══════════════════════════════════════════════════════════════
# END OF FILE: braille_reader/test_all.py
# ═══════════════════════════════════════════════════════════════