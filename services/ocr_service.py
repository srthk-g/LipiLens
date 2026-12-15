import os
import shutil
import uuid
from typing import Dict, Any, Optional, Tuple
from PIL import Image, ImageEnhance, ImageFilter
from werkzeug.utils import secure_filename
from config import Config

try:
    import pytesseract
    PYTESSERACT_AVAILABLE = True
except ImportError:
    PYTESSERACT_AVAILABLE = False


class OCRService:
    """
    Manages image preprocessing, Tesseract executable verification,
    Devanagari OCR extraction, and comprehensive graceful fallback.
    """

    ALLOWED_EXTENSIONS = Config.ALLOWED_EXTENSIONS
    MAX_FILE_SIZE = Config.MAX_CONTENT_LENGTH

    @classmethod
    def get_tesseract_cmd(cls) -> Optional[str]:
        if Config.TESSERACT_CMD and os.path.exists(Config.TESSERACT_CMD):
            return Config.TESSERACT_CMD
        which_path = shutil.which('tesseract')
        if which_path:
            return which_path
        # Check standard Windows directories
        candidates = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe")
        ]
        for p in candidates:
            if os.path.exists(p):
                return p
        return None

    @classmethod
    def check_availability(cls) -> Dict[str, Any]:
        """
        Verifies if pytesseract, Tesseract binary, and Devanagari language data are installed.
        """
        if not PYTESSERACT_AVAILABLE:
            return {
                'available': False,
                'status': 'pytesseract_not_installed',
                'languages': [],
                'message': 'Python package pytesseract is not installed.'
            }

        cmd = cls.get_tesseract_cmd()
        if not cmd:
            return {
                'available': False,
                'status': 'tesseract_binary_missing',
                'languages': [],
                'message': 'Tesseract OCR engine executable was not found on this system.',
                'setup_guide': cls.get_setup_instructions()
            }

        pytesseract.pytesseract.tesseract_cmd = cmd

        try:
            installed_langs = pytesseract.get_languages(config='')
            has_devanagari = ('hin' in installed_langs or 'san' in installed_langs or 'mar' in installed_langs)
            return {
                'available': True,
                'status': 'ready' if has_devanagari else 'language_data_missing',
                'languages': installed_langs,
                'has_devanagari': has_devanagari,
                'message': 'Tesseract OCR is ready.' if has_devanagari else 'Tesseract is installed, but Devanagari language models (hin/san) are missing.',
                'setup_guide': cls.get_setup_instructions() if not has_devanagari else None
            }
        except Exception as e:
            return {
                'available': False,
                'status': 'error',
                'languages': [],
                'message': f'Failed to query Tesseract engine: {str(e)}',
                'setup_guide': cls.get_setup_instructions()
            }

    @classmethod
    def get_setup_instructions(cls) -> Dict[str, Any]:
        return {
            'windows': [
                'Download the Windows installer from UB-Mannheim: https://github.com/UB-Mannheim/tesseract/wiki',
                'During installation, open "Additional script data (download)" and check "Devanagari script"',
                'Open "Additional language data (download)" and check "Hindi (hin)" and "Sanskrit (san)"',
                'Default install path is usually C:\\Program Files\\Tesseract-OCR\\tesseract.exe',
                'Add C:\\Program Files\\Tesseract-OCR to your Windows PATH, or set the TESSERACT_CMD environment variable.'
            ],
            'linux': [
                'Ubuntu/Debian: sudo apt-get update && sudo apt-get install -y tesseract-ocr tesseract-ocr-hin tesseract-ocr-san'
            ],
            'macos': [
                'macOS (Homebrew): brew install tesseract && brew install tesseract-lang'
            ]
        }

    @classmethod
    def validate_image_file(cls, file_obj) -> Tuple[bool, Optional[str]]:
        if not file_obj or file_obj.filename == '':
            return False, 'No file selected for upload.'

        filename = file_obj.filename
        ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
        if ext not in cls.ALLOWED_EXTENSIONS:
            return False, f"Unsupported file extension '{ext}'. Allowed: {', '.join(cls.ALLOWED_EXTENSIONS)}"

        try:
            # Check image integrity without keeping it open
            file_obj.seek(0)
            img = Image.open(file_obj)
            img.verify()
            file_obj.seek(0)
            return True, None
        except Exception as e:
            return False, f"Invalid or corrupted image file: {str(e)}"

    @classmethod
    def save_upload(cls, file_obj) -> str:
        os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
        orig_filename = secure_filename(file_obj.filename)
        ext = orig_filename.rsplit('.', 1)[-1].lower() if '.' in orig_filename else 'jpg'
        unique_name = f"{uuid.uuid4().hex}.{ext}"
        save_path = os.path.join(Config.UPLOAD_FOLDER, unique_name)
        file_obj.seek(0)
        file_obj.save(save_path)
        return unique_name

    @classmethod
    def preprocess_image(cls, image_path: str) -> Image.Image:
        """
        Preprocesses image for Devanagari OCR:
        - Grayscale conversion
        - Modest contrast enhancement
        - Bilateral sharpening
        """
        img = Image.open(image_path)
        # Convert to grayscale
        gray = img.convert('L')
        # Enhance contrast
        enhancer = ImageEnhance.Contrast(gray)
        enhanced = enhancer.enhance(1.8)
        # Apply slight sharpening filter for fine matras and halants
        sharpened = enhanced.filter(ImageFilter.SHARPEN)
        return sharpened

    @classmethod
    def extract_text(cls, image_path: str) -> Dict[str, Any]:
        """
        Runs OCR on given image path with error handling and fallback reporting.
        """
        status_info = cls.check_availability()
        if not status_info['available']:
            return {
                'success': False,
                'error_type': status_info['status'],
                'message': status_info['message'],
                'setup_guide': status_info.get('setup_guide'),
                'extracted_text': ''
            }

        if not status_info.get('has_devanagari', False):
            return {
                'success': False,
                'error_type': 'language_data_missing',
                'message': 'Tesseract is installed, but Devanagari/Hindi/Sanskrit language packs (hin / san) were not detected.',
                'setup_guide': status_info.get('setup_guide'),
                'extracted_text': ''
            }

        try:
            preprocessed = cls.preprocess_image(image_path)
            langs = status_info.get('languages', [])
            ocr_lang = 'hin'
            if 'san' in langs and 'hin' in langs:
                ocr_lang = 'san+hin'
            elif 'san' in langs:
                ocr_lang = 'san'
            elif 'hin' in langs:
                ocr_lang = 'hin'

            # Run tesseract
            custom_config = r'--oem 3 --psm 6'
            raw_text = pytesseract.image_to_string(preprocessed, lang=ocr_lang, config=custom_config)
            cleaned = raw_text.strip()

            if not cleaned:
                # Try default psm 3 fallback
                raw_text = pytesseract.image_to_string(preprocessed, lang=ocr_lang)
                cleaned = raw_text.strip()

            if not cleaned:
                return {
                    'success': False,
                    'error_type': 'no_text_found',
                    'message': 'No Devanagari text was recognized in this image. The image may have low resolution, uneven lighting, or non-Devanagari characters. You can type or paste the Sanskrit text manually.',
                    'extracted_text': ''
                }

            return {
                'success': True,
                'extracted_text': cleaned,
                'ocr_language': ocr_lang,
                'message': 'Text successfully extracted by OCR.'
            }

        except Exception as e:
            return {
                'success': False,
                'error_type': 'ocr_execution_error',
                'message': f"OCR processing encountered an error: {str(e)}",
                'extracted_text': ''
            }
