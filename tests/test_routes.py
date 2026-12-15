import io
import json
import pytest
import tempfile
import os
from app import create_app
from config import TestConfig
from data.seed_data import seed_database
from repositories.verse_repository import VerseRepository

import gc

@pytest.fixture
def app_client():
    fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(fd)

    class CustomTestConfig(TestConfig):
        DATABASE_PATH = db_path
        UPLOAD_FOLDER = tempfile.mkdtemp()

    app = create_app(CustomTestConfig)
    repo = VerseRepository(db_path)
    seed_database(repo)

    with app.test_client() as client:
        yield client

    gc.collect()
    try:
        if os.path.exists(db_path):
            os.remove(db_path)
    except OSError:
        pass

def test_homepage_status_200(app_client):
    """Test 1: Homepage returns HTTP 200."""
    response = app_client.get('/')
    assert response.status_code == 200
    assert b'LipiLens' in response.data

def test_library_page_status_200(app_client):
    """Test 2: Library page returns HTTP 200."""
    response = app_client.get('/library')
    assert response.status_code == 200
    assert b'Sanskrit Verse Library' in response.data

def test_about_page_status_200(app_client):
    response = app_client.get('/about')
    assert response.status_code == 200
    assert b'Tesseract OCR Installation' in response.data

def test_quiz_page_status_200(app_client):
    response = app_client.get('/quiz')
    assert response.status_code == 200
    assert b'Quiz' in response.data

def test_empty_input_rejected(app_client):
    """Test 6: Empty input is rejected with a clear message."""
    response = app_client.post('/analyze', data={'sanskrit_text': '   '}, follow_redirects=True)
    assert response.status_code == 200
    assert 'Please provide Sanskrit text'.encode('utf-8') in response.data

def test_unicode_devanagari_survives_processing(app_client):
    """Test 7: Unicode Devanagari text survives request processing."""
    sanskrit = "कर्मण्येवाधिकारस्ते मा फलेषु कदाचन"
    response = app_client.post('/analyze', data={'sanskrit_text': sanskrit})
    assert response.status_code == 200
    # Response should contain the original Devanagari text
    assert sanskrit.encode('utf-8') in response.data
    # Should identify as Curated entry because this verse is in database
    assert b'Curated Entry' in response.data

def test_unsupported_file_upload_rejected(app_client):
    """Test 8: Unsupported file upload is rejected via API."""
    data = {
        'image': (io.BytesIO(b'%PDF-1.4 dummy'), 'doc.pdf')
    }
    response = app_client.post('/api/ocr', data=data, content_type='multipart/form-data')
    assert response.status_code == 400
    res_json = response.get_json()
    assert res_json['success'] is False
    assert res_json['error_type'] == 'invalid_file'

def test_oversized_upload_rejected(app_client):
    """Test 9: Oversized uploads are rejected."""
    # Post file exceeding MAX_CONTENT_LENGTH (e.g. 11MB of zeroes)
    oversized_data = {
        'image': (io.BytesIO(b'0' * (11 * 1024 * 1024)), 'large_image.png')
    }
    response = app_client.post('/api/ocr', data=oversized_data, content_type='multipart/form-data')
    # Flask triggers 413 Request Entity Too Large
    assert response.status_code in [400, 413]

def test_quiz_answer_checking(app_client):
    """Test 14: Quiz answer checking works."""
    # Find a valid question id
    quiz_res = app_client.get('/quiz')
    assert quiz_res.status_code == 200

    # Test checking answer via API
    check_res = app_client.post('/api/quiz/check', json={
        'question_id': 1,
        'selected_option': 0
    })
    assert check_res.status_code == 200
    res_json = check_res.get_json()
    assert res_json['success'] is True
    assert 'is_correct' in res_json
    assert 'explanation' in res_json

def test_export_endpoints(app_client):
    """Test 15: Export output contains expected text."""
    sample_analysis = {
        'input_text': 'विद्या ददाति विनयं',
        'source_title': 'Hitopadesha',
        'reference': 'Prathamika',
        'translation': 'Knowledge bestows humility.',
        'analysis_status': 'Curated entry',
        'meter_name': 'Anushtubh',
        'words': [
            {'word': 'विद्या', 'meaning': 'knowledge', 'grammar_note': 'nominative'}
        ]
    }
    json_payload = json.dumps(sample_analysis)

    # 1. Text export
    res_txt = app_client.post('/export/txt', data={'analysis_data': json_payload})
    assert res_txt.status_code == 200
    assert 'text/plain' in res_txt.headers['Content-Type']
    assert 'Hitopadesha' in res_txt.data.decode('utf-8')
    assert 'विद्या ददाति विनयं' in res_txt.data.decode('utf-8')

    # 2. JSON export
    res_json = app_client.post('/export/json', data={'analysis_data': json_payload})
    assert res_json.status_code == 200
    assert 'application/json' in res_json.headers['Content-Type']
    exported = json.loads(res_json.data.decode('utf-8'))
    assert exported['source_title'] == 'Hitopadesha'
    assert exported['input_text'] == 'विद्या ददाति विनयं'

def test_verse_detail_route(app_client):
    res = app_client.get('/verse/1')
    assert res.status_code == 200
    assert b'Bhagavad Gita' in res.data
    assert b'Chapter 2, Verse 47' in res.data

def test_404_handler(app_client):
    res = app_client.get('/nonexistent-page-url')
    assert res.status_code == 404
    assert b'Page or Resource Not Found' in res.data
