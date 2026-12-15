import os
import shutil

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Automatically load environment variables from .env file if present
env_path = os.path.join(BASE_DIR, '.env')
if os.path.exists(env_path):
    try:
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    k = k.strip()
                    v = v.strip().strip('"').strip("'")
                    if k and k not in os.environ:
                        os.environ[k] = v
    except Exception:
        pass

class Config:
    BASE_DIR = BASE_DIR
    SECRET_KEY = os.environ.get('SECRET_KEY') or (None if os.environ.get('FLASK_ENV') == 'production' else os.urandom(32))
    
    # Database
    DATABASE_PATH = os.environ.get(
        'DATABASE_PATH', 
        os.path.join(BASE_DIR, 'instance', 'lipilens.db')
    )
    
    # File Uploads
    UPLOAD_FOLDER = os.environ.get(
        'UPLOAD_FOLDER', 
        os.path.join(BASE_DIR, 'uploads')
    )
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB limit
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
    MAX_TEXT_LENGTH = 10000
    
    # Tesseract OCR Configuration
    # Allows setting via TESSERACT_CMD environment variable or checks common locations
    TESSERACT_CMD = os.environ.get('TESSERACT_CMD')
    if not TESSERACT_CMD:
        system_tesseract = shutil.which('tesseract')
        if system_tesseract:
            TESSERACT_CMD = system_tesseract
        else:
            # Check common Windows paths
            common_paths = [
                r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
                os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe")
            ]
            for p in common_paths:
                if os.path.exists(p):
                    TESSERACT_CMD = p
                    break

    # Preferred OCR language(s)
    TESSERACT_LANG = os.environ.get('TESSERACT_LANG', 'hin')

    # AI Vision & Language Provider (Gemini primary, OpenAI fallback)
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
    GEMINI_MODEL = os.environ.get('GEMINI_MODEL', 'gemini-3.5-flash-lite')
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
    OPENAI_MODEL = os.environ.get('OPENAI_MODEL', 'gpt-4o-mini')
    AI_REQUEST_TIMEOUT = int(os.environ.get('AI_REQUEST_TIMEOUT', 30))


class TestConfig(Config):
    TESTING = True
    DATABASE_PATH = os.path.join(BASE_DIR, 'instance', 'test_lipilens.db')
    WTF_CSRF_ENABLED = False
