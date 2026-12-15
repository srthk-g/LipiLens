import os
import json
import pytest
import tempfile
from unittest.mock import patch, MagicMock
from PIL import Image
from app import create_app
from config import TestConfig, Config
from repositories.verse_repository import VerseRepository
from services.ai_service import AIService
from services.analysis_service import AnalysisService
from data.seed_data import seed_database
import gc

@pytest.fixture
def app_client_ai():
    fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    upload_dir = tempfile.mkdtemp()

    class CustomTestConfig(TestConfig):
        DATABASE_PATH = db_path
        UPLOAD_FOLDER = upload_dir

    app = create_app(CustomTestConfig)
    repo = VerseRepository(db_path)
    seed_database(repo)

    with app.test_client() as client:
        yield client, upload_dir, repo

    gc.collect()
    try:
        if os.path.exists(db_path):
            os.remove(db_path)
    except OSError:
        pass


def test_ai_status_reporting():
    """Verify AI status reporting for unconfigured, Gemini, and OpenAI providers."""
    # 1. Unconfigured
    with patch.object(Config, 'GEMINI_API_KEY', None), \
         patch.object(Config, 'OPENAI_API_KEY', None):
        status = AIService.get_status()
        assert status['configured'] is False
        assert "not configured" in status['message'].lower()

    # 2. Gemini active
    with patch.object(Config, 'GEMINI_API_KEY', 'test-gemini-key'), \
         patch.object(Config, 'OPENAI_API_KEY', None):
        status = AIService.get_status()
        assert status['configured'] is True
        assert status['provider'] == 'Google Gemini'
        assert "Active" in status['message']

    # 3. OpenAI active (when Gemini is not configured)
    with patch.object(Config, 'GEMINI_API_KEY', None), \
         patch.object(Config, 'OPENAI_API_KEY', 'sk-test-openai-key'):
        status = AIService.get_status()
        assert status['configured'] is True
        assert status['provider'] == 'OpenAI'
        assert "Active" in status['message']


def test_ai_ocr_correction_missing_api_key():
    """Test AI OCR correction when credentials are not configured."""
    with patch.object(Config, 'GEMINI_API_KEY', None), \
         patch.object(Config, 'OPENAI_API_KEY', None):
        result = AIService.correct_ocr("dummy_path.png", "विद्या ददाति विनयं")
        assert result['success'] is False
        assert result['error_type'] == 'ai_not_configured'
        # Crucial requirement: raw OCR text is strictly preserved
        assert result['original_ocr_text'] == "विद्या ददाति विनयं"
        assert result['suggested_text'] == "विद्या ददाति विनयं"


def test_ai_ocr_correction_with_gemini_mock(tmp_path):
    """Test vision AI OCR correction using Google Gemini provider."""
    img_path = str(tmp_path / "sanskrit_sample.png")
    img = Image.new('RGB', (200, 80), color='white')
    img.save(img_path)

    raw_ocr = "विद्या ददाति विनयं विनयाद्याति पात्त्राताम्"
    mock_ai_json = {
        "original_ocr_text": raw_ocr,
        "suggested_text": "विद्या ददाति विनयं विनयाद्याति पात्रताम्",
        "changes": [
            {
                "original": "पात्त्राताम्",
                "suggested": "पात्रताम्",
                "reason": "Corrected redundant conjunct ligature observed in image"
            }
        ],
        "uncertain_fragments": [],
        "notes": "Verified against visible Devanagari characters in image.",
        "requires_review": True
    }

    mock_resp = MagicMock()
    mock_resp.text = json.dumps(mock_ai_json)

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = mock_resp

    with patch.object(Config, 'GEMINI_API_KEY', 'mock-gemini-key'), \
         patch.object(AIService, '_get_gemini_client', return_value=mock_client):
        result = AIService.correct_ocr(img_path, raw_ocr)
        assert result['success'] is True
        assert result['provider'] == 'Google Gemini'
        assert result['original_ocr_text'] == raw_ocr
        assert result['suggested_text'] == "विद्या ददाति विनयं विनयाद्याति पात्रताम्"
        assert len(result['changes']) == 1
        assert result['changes'][0]['original'] == "पात्त्राताम्"
        assert result['changes'][0]['suggested'] == "पात्रताम्"
        assert result['requires_review'] is True


def test_ai_ocr_correction_with_uncertain_fragments(tmp_path):
    """Test low-quality or ambiguous image where model marks uncertain fragments."""
    img_path = str(tmp_path / "smudged_sample.png")
    img = Image.new('RGB', (200, 80), color='gray')
    img.save(img_path)

    raw_ocr = "धर्मे चार्थे च... ??? च"
    mock_ai_json = {
        "original_ocr_text": raw_ocr,
        "suggested_text": "धर्मे चार्थे च कामे च",
        "changes": [
            {
                "original": "???",
                "suggested": "कामे",
                "reason": "Contextual guess for faded text"
            }
        ],
        "uncertain_fragments": ["कामे"],
        "notes": "Third quarter is severely smudged and unreadable with certainty.",
        "requires_review": True
    }

    mock_resp = MagicMock()
    mock_resp.text = json.dumps(mock_ai_json)

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = mock_resp

    with patch.object(Config, 'GEMINI_API_KEY', 'mock-gemini-key'), \
         patch.object(AIService, '_get_gemini_client', return_value=mock_client):
        result = AIService.correct_ocr(img_path, raw_ocr)
        assert result['success'] is True
        assert "कामे" in result['uncertain_fragments']
        assert "smudged" in result['notes']


def test_ai_ocr_correction_simulated_provider_failure(tmp_path):
    """Test simulated provider timeout or network failure preserves raw OCR."""
    img_path = str(tmp_path / "sample.png")
    img = Image.new('RGB', (100, 50), color='white')
    img.save(img_path)

    raw_ocr = "सत्यमेव जयते"

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = Exception("Connection timeout to Gemini API")

    with patch.object(Config, 'GEMINI_API_KEY', 'mock-gemini-key'), \
         patch.object(AIService, '_get_gemini_client', return_value=mock_client):
        result = AIService.correct_ocr(img_path, raw_ocr)
        assert result['success'] is False
        assert result['error_type'] == 'provider_error'
        # Raw OCR must never be lost
        assert result['original_ocr_text'] == raw_ocr
        assert result['suggested_text'] == raw_ocr


def test_external_verse_analysis_with_gemini(tmp_path):
    """Test arbitrary external verse analyzed via Gemini, auto-saved to SQLite, and reused."""
    fd, test_db = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    repo = VerseRepository(test_db)
    repo.init_db()
    service = AnalysisService(repo)

    external_verse = "चिन्तायाश्च चितायाश्च बिन्दुमात्रं विशिष्यते । चिता दहति निर्जीवं चिन्ता दहति जीवितम् ॥"

    mock_analysis_json = {
        "original_text": external_verse,
        "transliteration": "cintāyāśca citāyāśca bindumātraṃ viśiṣyate | citā dahati nirjīvaṃ cintā dahati jīvitam ||",
        "translation": "Between anxiety (chinta) and the funeral pyre (chita), there is only the difference of a single dot: the pyre burns the dead, but anxiety burns the living.",
        "explanation": "A classic Subhashita contrasting mental anxiety with physical death.",
        "words": [
            {"word": "चिन्तायाः", "transliteration": "cintāyāḥ", "meaning": "of worry / anxiety", "grammar_note": "genitive singular"},
            {"word": "चितायाः", "transliteration": "citāyāḥ", "meaning": "of funeral pyre", "grammar_note": "genitive singular"},
            {"word": "बिन्दुमात्रम्", "transliteration": "bindumātram", "meaning": "merely a single dot", "grammar_note": "adverbial compound"}
        ],
        "grammatical_observations": "Wordplay based on the orthographic dot (anusvara) distinguishing chita from chinta.",
        "meter_name": "Anushtubh / Shloka (अनुष्टुभ्)",
        "chandas_reasoning": "4 quarters of 8 syllables totaling 32 syllables.",
        "literary_observations": "Slesha / pun on chita and chinta.",
        "source_attribution": "Subhashita Ratna Bhandagara (Unindexed)",
        "uncertainty_notes": "Well-known oral Subhashita; no specific author attributed."
    }

    mock_resp = MagicMock()
    mock_resp.text = json.dumps(mock_analysis_json)

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = mock_resp

    with patch.object(Config, 'GEMINI_API_KEY', 'mock-gemini-key'), \
         patch.object(AIService, '_get_gemini_client', return_value=mock_client):
        # 1. Initial Analysis
        result = service.analyze_text(external_verse)

        assert result['success'] is True
        assert result['is_curated'] is False
        assert "analysis" in result['analysis_status'].lower()
        assert "funeral pyre" in result['translation'].lower()
        assert result['transliteration'] != ""
        assert len(result['words']) >= 3
        # Each word must have a real meaning, not default unrecorded
        for w in result['words']:
            assert "No curated entry" not in w['meaning']
            assert w['meaning'] != ""
        assert result['chandas']['total_syllables'] == 32
        assert result['verse_id'] is not None
        assert result['verse_id'] > 0

    # 2. Resubmission of the same verse reuses saved entry from SQLite without calling AI
    with patch.object(AIService, 'analyze_external_verse', side_effect=Exception("Should not be called")):
        resubmitted = service.analyze_text(external_verse)
        assert resubmitted['success'] is True
        assert resubmitted['verse_id'] == result['verse_id']
        assert "funeral pyre" in resubmitted['translation'].lower()
        assert "Saved" in resubmitted['analysis_status']

    try:
        os.remove(test_db)
    except OSError:
        pass


def test_ai_ocr_correction_with_openai_fallback(tmp_path):
    """Test vision AI OCR correction using OpenAI fallback when Gemini key is absent."""
    img_path = str(tmp_path / "sanskrit_sample_openai.png")
    img = Image.new('RGB', (200, 80), color='white')
    img.save(img_path)

    raw_ocr = "सत्यमेव जयते"
    mock_ai_json = {
        "original_ocr_text": raw_ocr,
        "suggested_text": "सत्यमेव जयते नानृतम्",
        "changes": [
            {
                "original": "सत्यमेव जयते",
                "suggested": "सत्यमेव जयते नानृतम्",
                "reason": "Visible subsequent pada"
            }
        ],
        "uncertain_fragments": [],
        "notes": "OpenAI vision test.",
        "requires_review": True
    }

    mock_resp = MagicMock()
    mock_choice = MagicMock()
    mock_choice.message.content = json.dumps(mock_ai_json)
    mock_resp.choices = [mock_choice]

    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = mock_resp

    with patch.object(Config, 'GEMINI_API_KEY', None), \
         patch.object(Config, 'OPENAI_API_KEY', 'sk-mock-key'), \
         patch.object(AIService, '_get_openai_client', return_value=mock_client):
        result = AIService.correct_ocr(img_path, raw_ocr)
        assert result['success'] is True
        assert result['provider'] == 'OpenAI'
        assert result['suggested_text'] == "सत्यमेव जयते नानृतम्"


def test_external_verse_analysis_with_openai_fallback():
    """Test arbitrary external verse analyzed via OpenAI fallback when Gemini key is absent."""
    external_verse = "चिन्तायाश्च चितायाश्च बिन्दुमात्रं विशिष्यते । चिता दहति निर्जीवं चिन्ता दहति जीवितम् ॥"

    mock_analysis_json = {
        "original_text": external_verse,
        "transliteration": "cintāyāśca citāyāśca bindumātraṃ viśiṣyate | citā dahati nirjīvaṃ cintā dahati jīvitam ||",
        "translation": "Between anxiety and pyre...",
        "explanation": "Subhashita on worry vs pyre.",
        "words": [
            {"word": "चिन्तायाः", "meaning": "of anxiety", "grammar_note": "genitive"}
        ],
        "grammatical_observations": "Grammar notes.",
        "meter_name": "Anushtubh / Shloka (अनुष्टुभ्)",
        "chandas_reasoning": "32 syllables",
        "literary_observations": "Slesha",
        "source_attribution": "Subhashita Ratna Bhandagara",
        "uncertainty_notes": "None"
    }

    mock_resp = MagicMock()
    mock_choice = MagicMock()
    mock_choice.message.content = json.dumps(mock_analysis_json)
    mock_resp.choices = [mock_choice]

    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = mock_resp

    service = AnalysisService()
    with patch.object(Config, 'GEMINI_API_KEY', None), \
         patch.object(Config, 'OPENAI_API_KEY', 'sk-mock-key'), \
         patch.object(AIService, '_get_openai_client', return_value=mock_client):
        result = service.analyze_text(external_verse)

        assert result['success'] is True
        assert result['is_curated'] is False
        assert result['translation'] != ""


def test_external_verse_ai_unconfigured_fallback():
    """Test external verse analysis when AI is not configured falls back gracefully."""
    fd, test_db = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    repo = VerseRepository(test_db)
    repo.init_db()

    external_verse = "अलसस्य कुतो विद्या ह्यविद्यस्य कुतो धनम्"
    service = AnalysisService(repo)

    with patch.object(Config, 'GEMINI_API_KEY', None), \
         patch.object(Config, 'OPENAI_API_KEY', None):
        result = service.analyze_text(external_verse)
        assert result['success'] is True
        assert result['is_curated'] is False
        assert "Rule-based result" in result['analysis_status'] or "Partial analysis" in result['analysis_status']
        assert "local database" in result['translation']
        assert result['chandas']['total_syllables'] > 0

    try:
        os.remove(test_db)
    except OSError:
        pass


def test_ai_failure_returns_actionable_error_and_allows_retry():
    """Test AI failure (e.g. 503 high demand or 429 quota) returns actionable error with retry action."""
    fd, test_db = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    repo = VerseRepository(test_db)
    repo.init_db()

    external_verse = "कश्चित् कान्ताविरहगुरुणा स्वाधिकारात् प्रमत्तः"
    service = AnalysisService(repo)

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = Exception("503 UNAVAILABLE. This model is currently experiencing high demand.")

    with patch.object(Config, 'GEMINI_API_KEY', 'mock-gemini-key'), \
         patch.object(AIService, '_get_gemini_client', return_value=mock_client):
        result = service.analyze_text(external_verse)

        # Crucial requirement: Must NOT claim success with false "No verified translation available"
        assert result['success'] is False
        assert "high demand" in result['error'].lower() or "503" in result['error']
        assert result['allow_retry'] is True
        # Preserves input text and rule-based prosody metrics
        assert result['input_text'] == external_verse
        assert result['chandas']['total_syllables'] > 0

    try:
        os.remove(test_db)
    except OSError:
        pass


def test_partial_verse_data_population_by_ai():
    """Test existing verse with missing translation is populated by AI without overwriting valid data."""
    fd, test_db = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    repo = VerseRepository(test_db)
    repo.init_db()

    # Insert a verse with missing translation
    verse_text = "उद्यमेन हि सिध्यन्ति कार्याणि न मनोरथैः"
    v_id = repo.add_verse(
        text_sanskrit=verse_text,
        source_title="Panchatantra (Partial)",
        reference="Book 1",
        translation="",  # Missing translation!
        meter="Anushtubh hemistich"
    )

    mock_analysis_json = {
        "original_text": verse_text,
        "translation": "Works succeed through effort, not through mere wishes.",
        "explanation": "Importance of industrious action.",
        "words": [
            {"word": "उद्यमेन", "meaning": "by effort", "grammar_note": "instrumental"}
        ],
        "grammatical_observations": "",
        "meter_name": "Anushtubh",
        "chandas_reasoning": "",
        "literary_observations": "",
        "source_attribution": "Panchatantra",
        "uncertainty_notes": ""
    }

    mock_resp = MagicMock()
    mock_resp.text = json.dumps(mock_analysis_json)
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = mock_resp

    service = AnalysisService(repo)
    with patch.object(Config, 'GEMINI_API_KEY', 'mock-gemini-key'), \
         patch.object(AIService, '_get_gemini_client', return_value=mock_client):
        result = service.analyze_text(verse_text)

        assert result['success'] is True
        assert "Works succeed through effort" in result['translation']
        assert result['verse_id'] == v_id
        # Preserved existing source title
        assert "Panchatantra" in result['source_title']

    try:
        os.remove(test_db)
    except OSError:
        pass


def test_partial_verse_analysis():
    """Test partial verse (e.g. single 8-syllable pada) with unverified source/meter."""
    partial_text = "उद्यमेन हि सिध्यन्ति"
    service = AnalysisService()

    with patch.object(Config, 'GEMINI_API_KEY', None), \
         patch.object(Config, 'OPENAI_API_KEY', None):
        result = service.analyze_text(partial_text)
        assert result['success'] is True
        assert result['chandas']['total_syllables'] == 8
        assert result['chandas']['status'] in ["Partial analysis", "Unable to determine reliably"]


def test_unverified_source_and_meter_passage():
    """Test passage whose source and meter cannot be verified."""
    unverified_passage = "अत्र काचित् विचित्र कथा अस्ति यस्याः वर्णनं न कुत्रचित् दृश्यते"
    service = AnalysisService()

    with patch.object(Config, 'GEMINI_API_KEY', None), \
         patch.object(Config, 'OPENAI_API_KEY', None):
        result = service.analyze_text(unverified_passage)
        assert result['success'] is True
        assert result['is_curated'] is False
        assert result['source_title'] == "Source not verified"
        assert result['meter_name'] in ["Unknown / Irregular", "Prose / Gadya (No Meter)"]
        assert "Rule-based analysis" in result['uncertainty_notes']


def test_api_ocr_correct_route(app_client_ai):
    """Test POST /api/ocr-correct endpoint."""
    client, upload_dir, _ = app_client_ai

    # 1. Missing filename
    r_bad = client.post('/api/ocr-correct', json={'ocr_text': 'test'})
    assert r_bad.status_code == 400

    # 2. Non-existent file
    r_404 = client.post('/api/ocr-correct', json={'filename': 'nonexistent.png', 'ocr_text': 'test'})
    assert r_404.status_code == 404

    # 3. Valid file with mocked AI service
    test_img = os.path.join(upload_dir, "test_ocr.png")
    img = Image.new('RGB', (100, 40), color='white')
    img.save(test_img)

    mock_ai_res = {
        'success': True,
        'original_ocr_text': 'सत्यमेव',
        'suggested_text': 'सत्यमेव जयते',
        'changes': [{'original': 'सत्यमेव', 'suggested': 'सत्यमेव जयते', 'reason': 'Completed visually'}],
        'uncertain_fragments': [],
        'notes': 'Test correction.',
        'requires_review': True,
        'provider': 'Google Gemini'
    }

    with patch.object(AIService, 'correct_ocr', return_value=mock_ai_res):
        r_ok = client.post('/api/ocr-correct', json={'filename': 'test_ocr.png', 'ocr_text': 'सत्यमेव'})
        assert r_ok.status_code == 200
        data = r_ok.get_json()
        assert data['success'] is True
        assert data['suggested_text'] == 'सत्यमेव जयते'
        assert data['requires_review'] is True


def test_save_external_verse_route(app_client_ai):
    """Test POST /api/save-verse allows user to save analyzed external verse to library."""
    client, _, _ = app_client_ai

    payload = {
        'sanskrit_text': 'धर्मो रक्षति रक्षितः',
        'source_title': 'Mahabharata',
        'reference': 'Vana Parva',
        'translation': 'Dharma protects those who protect it.',
        'explanation': 'Universal ethical maxim.',
        'meter': 'Anushtubh fragment',
        'topic': 'Ethics',
        'translation_source': 'Traditional',
        'words': [
            {'word': 'धर्मः', 'meaning': 'dharma', 'grammar_note': 'nominative'}
        ]
    }

    res = client.post('/api/save-verse', json=payload)
    assert res.status_code == 200
    data = res.get_json()
    assert data['success'] is True
    verse_id = data['verse_id']
    assert verse_id > 0

    # Verify that the newly saved verse is now accessible in /verse/<id>
    verse_res = client.get(f'/verse/{verse_id}')
    assert verse_res.status_code == 200
    assert b'Mahabharata' in verse_res.data
    assert 'धर्मो रक्षति रक्षितः'.encode('utf-8') in verse_res.data
