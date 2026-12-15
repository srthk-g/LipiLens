-- LipiLens SQLite Schema
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS verses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text_sanskrit TEXT NOT NULL,
    normalized_text TEXT NOT NULL,
    source_title TEXT NOT NULL,
    reference TEXT NOT NULL,
    translation TEXT NOT NULL,
    translation_source TEXT,
    explanation TEXT,
    meter TEXT,
    meter_status TEXT DEFAULT 'Curated',
    topic TEXT,
    transliteration TEXT,
    grammatical_observations TEXT,
    literary_observations TEXT,
    uncertainty_notes TEXT,
    origin TEXT DEFAULT 'curated',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS word_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    verse_id INTEGER,
    word TEXT NOT NULL,
    normalized_word TEXT NOT NULL,
    transliteration TEXT,
    meaning TEXT NOT NULL,
    grammar_note TEXT,
    source_note TEXT,
    status TEXT DEFAULT 'curated',
    FOREIGN KEY (verse_id) REFERENCES verses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS quiz_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    verse_id INTEGER,
    question TEXT NOT NULL,
    options_json TEXT NOT NULL,
    correct_option INTEGER NOT NULL,
    explanation TEXT NOT NULL,
    topic TEXT,
    FOREIGN KEY (verse_id) REFERENCES verses(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS saved_analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    input_text TEXT NOT NULL,
    analysis_json TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_verses_normalized ON verses(normalized_text);
CREATE INDEX IF NOT EXISTS idx_verses_topic ON verses(topic);
CREATE INDEX IF NOT EXISTS idx_word_normalized ON word_entries(normalized_word);
