import os
import pytest
import tempfile
from config import Config
from repositories.verse_repository import VerseRepository
from data.seed_data import seed_database
from services.text_processor import TextProcessor

import gc

@pytest.fixture
def temp_repo():
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    repo = VerseRepository(db_path=path)
    repo.init_db()
    yield repo
    gc.collect()
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        pass

def test_database_initialization(temp_repo):
    """Test 3: Database initializes successfully."""
    with temp_repo.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row['name'] for row in cursor.fetchall()]
        assert 'verses' in tables
        assert 'word_entries' in tables
        assert 'quiz_questions' in tables
        assert 'saved_analyses' in tables

def test_idempotent_seeding(temp_repo):
    """Test 4: Seeding can run twice without duplicate records."""
    seed_database(temp_repo)
    initial_count = len(temp_repo.get_all_verses())
    assert initial_count >= 20

    # Run second time
    seed_database(temp_repo)
    second_count = len(temp_repo.get_all_verses())
    assert initial_count == second_count

def test_known_verse_lookup(temp_repo):
    """Test 5: Known verse lookup returns the correct stored entry."""
    seed_database(temp_repo)
    # Test looking up Gita 2.47
    gita_text = "कर्मण्येवाधिकारस्ते मा फलेषु कदाचन ।\nमा कर्मफलहेतुर्भूर्मा ते सङ्गोऽस्त्वकर्मणि ॥"
    matched = temp_repo.find_matching_verse(gita_text)
    assert matched is not None
    assert "Bhagavad Gita" in matched['source_title']
    assert "Chapter 2, Verse 47" in matched['reference']
    assert len(matched.get('words', [])) > 0

    # Test normalized match (different spacing / without dandas)
    gita_stripped = "कर्मण्येवाधिकारस्ते मा फलेषु कदाचन मा कर्मफलहेतुर्भूर्मा ते सङ्गोस्त्वकर्मणि"
    matched_fuzzy = temp_repo.find_matching_verse(gita_stripped)
    assert matched_fuzzy is not None
    assert matched_fuzzy['id'] == matched['id']

def test_word_entries_lookup(temp_repo):
    seed_database(temp_repo)
    words = temp_repo.lookup_words(['कर्मणि', 'विद्या', 'unknownwordxyz'])
    assert len(words) == 3
    assert words[0]['matched'] is True
    assert 'duty' in words[0]['meaning'].lower() or 'prescribed' in words[0]['meaning'].lower()
    assert words[2]['matched'] is False
    assert words[2]['status'] == 'unrecorded'
