import io
import pytest
from unittest.mock import patch
from PIL import Image
from services.ocr_service import OCRService

class DummyFile:
    def __init__(self, filename, content=b"fake data"):
        self.filename = filename
        self._content = content
        self._stream = io.BytesIO(content)

    def read(self, *args):
        return self._stream.read(*args)

    def seek(self, *args):
        return self._stream.seek(*args)

    def tell(self):
        return self._stream.tell()

    def save(self, destination):
        with open(destination, 'wb') as f:
            f.write(self._content)

def test_unsupported_file_types_rejected():
    """Test 8: Unsupported file types are rejected."""
    f_pdf = DummyFile("document.pdf")
    is_valid, err = OCRService.validate_image_file(f_pdf)
    assert is_valid is False
    assert "Unsupported file extension" in err

    f_txt = DummyFile("notes.txt")
    is_valid, err = OCRService.validate_image_file(f_txt)
    assert is_valid is False

def test_corrupted_image_rejected():
    f_corrupt = DummyFile("test.png", b"not a real png stream")
    is_valid, err = OCRService.validate_image_file(f_corrupt)
    assert is_valid is False
    assert "Invalid or corrupted image" in err

def test_valid_image_accepted():
    # Create valid in-memory image
    img = Image.new('RGB', (100, 100), color='white')
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)

    f_valid = DummyFile("test.png", buf.getvalue())
    is_valid, err = OCRService.validate_image_file(f_valid)
    assert is_valid is True
    assert err is None

def test_missing_tesseract_graceful_handling():
    """Test 10: OCR service handles missing Tesseract gracefully without throwing exceptions."""
    with patch.object(OCRService, 'get_tesseract_cmd', return_value=None):
        status = OCRService.check_availability()
        assert status['available'] is False
        assert status['status'] == 'tesseract_binary_missing'
        assert 'setup_guide' in status
        assert 'windows' in status['setup_guide']

        # Attempting extraction when missing
        result = OCRService.extract_text("dummy_path.png")
        assert result['success'] is False
        assert result['error_type'] == 'tesseract_binary_missing'
        assert result['extracted_text'] == ''

def test_ocr_no_recognized_text_mocked():
    """Test 11: OCR service handles an image with no recognized text gracefully (Mocked)."""
    # Create a blank image
    img = Image.new('RGB', (200, 50), color='white')
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    f_blank = DummyFile("blank.png", buf.getvalue())

    # Mock availability and image_to_string returning empty string
    with patch.object(OCRService, 'check_availability', return_value={'available': True, 'has_devanagari': True, 'languages': ['hin']}), \
         patch('pytesseract.image_to_string', return_value="   "):
        with patch.object(OCRService, 'preprocess_image', return_value=img):
            result = OCRService.extract_text("blank.png")
            assert result['success'] is False
            assert result['error_type'] == 'no_text_found'
            assert "No Devanagari text was recognized" in result['message']
