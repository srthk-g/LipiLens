import os
import sqlite3
import json
from typing import Optional, List, Dict, Any
from config import Config
from services.text_processor import TextProcessor

class VerseRepository:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or Config.DATABASE_PATH
        # Ensure directory exists
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self._migrated = False

    def _run_migrations(self, conn: sqlite3.Connection) -> None:
        """Ensures modern columns exist on existing verses and word_entries tables."""
        cursor = conn.cursor()
        try:
            cursor.execute("PRAGMA table_info(verses)")
            existing_cols = {row['name'] for row in cursor.fetchall()}
            if existing_cols:
                new_verse_cols = [
                    ('transliteration', 'TEXT'),
                    ('grammatical_observations', 'TEXT'),
                    ('literary_observations', 'TEXT'),
                    ('uncertainty_notes', 'TEXT'),
                    ('origin', "TEXT DEFAULT 'curated'")
                ]
                for col_name, col_type in new_verse_cols:
                    if col_name not in existing_cols:
                        cursor.execute(f"ALTER TABLE verses ADD COLUMN {col_name} {col_type}")

            cursor.execute("PRAGMA table_info(word_entries)")
            word_cols = {row['name'] for row in cursor.fetchall()}
            if word_cols and 'transliteration' not in word_cols:
                cursor.execute("ALTER TABLE word_entries ADD COLUMN transliteration TEXT")
            conn.commit()
        except Exception:
            pass

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        if not self._migrated:
            self._run_migrations(conn)
            self._migrated = True
        return conn

    def init_db(self, schema_file: Optional[str] = None) -> None:
        if not schema_file:
            schema_file = os.path.join(Config.BASE_DIR, 'schema.sql')
        with open(schema_file, 'r', encoding='utf-8') as f:
            schema_sql = f.read()
        with self.get_connection() as conn:
            conn.executescript(schema_sql)
            self._run_migrations(conn)

    def get_all_verses(
        self, 
        search_query: Optional[str] = None, 
        topic: Optional[str] = None, 
        meter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM verses WHERE 1=1"
        params = []

        if search_query and search_query.strip():
            sq = search_query.strip()
            # Allow searching by Sanskrit text, normalized text, source, or translation
            norm_sq = TextProcessor.normalize_for_search(sq)
            query += " AND (text_sanskrit LIKE ? OR normalized_text LIKE ? OR source_title LIKE ? OR reference LIKE ? OR translation LIKE ?)"
            like_sq = f"%{sq}%"
            like_norm = f"%{norm_sq}%"
            params.extend([like_sq, like_norm, like_sq, like_sq, like_sq])

        if topic and topic.strip() and topic.lower() != 'all':
            query += " AND topic = ?"
            params.append(topic.strip())

        if meter and meter.strip() and meter.lower() != 'all':
            query += " AND meter LIKE ?"
            params.append(f"%{meter.strip()}%")

        query += " ORDER BY id ASC"

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def get_verse_by_id(self, verse_id: int) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM verses WHERE id = ?", (verse_id,))
            row = cursor.fetchone()
            if not row:
                return None
            verse = dict(row)
            # Fetch associated words
            cursor.execute("SELECT * FROM word_entries WHERE verse_id = ? ORDER BY id ASC", (verse_id,))
            verse['words'] = [dict(w) for w in cursor.fetchall()]
            return verse

    def find_matching_verse(self, sanskrit_text: str) -> Optional[Dict[str, Any]]:
        """
        Attempts to find a curated verse matching the input Sanskrit text
        using normalized search representations.
        """
        norm_input = TextProcessor.normalize_for_search(sanskrit_text)
        if not norm_input:
            return None

        with self.get_connection() as conn:
            cursor = conn.cursor()
            # Check exact match on normalized_text
            cursor.execute("SELECT id FROM verses WHERE normalized_text = ?", (norm_input,))
            row = cursor.fetchone()
            if row:
                return self.get_verse_by_id(row['id'])

            # Substring match if text is substantial (> 15 chars)
            if len(norm_input) >= 15:
                cursor.execute(
                    "SELECT id FROM verses WHERE normalized_text LIKE ? OR ? LIKE '%' || normalized_text || '%'",
                    (f"%{norm_input}%", norm_input)
                )
                row = cursor.fetchone()
                if row:
                    return self.get_verse_by_id(row['id'])

        return None

    def lookup_words(self, words: List[str]) -> List[Dict[str, Any]]:
        """
        Looks up words in word_entries dictionary by word or normalized_word.
        """
        results = []
        with self.get_connection() as conn:
            cursor = conn.cursor()
            for w in words:
                norm_w = TextProcessor.normalize_for_search(w)
                cursor.execute(
                    """
                    SELECT word, meaning, grammar_note, source_note, status 
                    FROM word_entries 
                    WHERE normalized_word = ? OR word = ? 
                    LIMIT 1
                    """,
                    (norm_w, w)
                )
                row = cursor.fetchone()
                if row:
                    item = dict(row)
                    item['matched'] = True
                    results.append(item)
                else:
                    results.append({
                        'word': w,
                        'normalized_word': norm_w,
                        'meaning': 'No curated entry found in local dictionary',
                        'grammar_note': None,
                        'source_note': None,
                        'status': 'unrecorded',
                        'matched': False
                    })
        return results

    def get_topics(self) -> List[str]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT topic FROM verses WHERE topic IS NOT NULL AND topic != '' ORDER BY topic ASC")
            return [row['topic'] for row in cursor.fetchall()]

    def get_meters(self) -> List[str]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT meter FROM verses WHERE meter IS NOT NULL AND meter != '' ORDER BY meter ASC")
            return [row['meter'] for row in cursor.fetchall()]

    def get_quiz_questions(self, topic: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        query = "SELECT * FROM quiz_questions WHERE 1=1"
        params = []
        if topic and topic.strip() and topic.lower() != 'all':
            query += " AND topic = ?"
            params.append(topic.strip())
        query += " ORDER BY RANDOM() LIMIT ?"
        params.append(limit)

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            questions = []
            for r in rows:
                q = dict(r)
                q['options'] = json.loads(q['options_json'])
                questions.append(q)
            return questions

    def check_quiz_answer(self, question_id: int, selected_option: int) -> Dict[str, Any]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM quiz_questions WHERE id = ?", (question_id,))
            row = cursor.fetchone()
            if not row:
                return {'success': False, 'error': 'Question not found'}

            q = dict(row)
            is_correct = (q['correct_option'] == selected_option)
            return {
                'success': True,
                'is_correct': is_correct,
                'correct_option': q['correct_option'],
                'explanation': q['explanation']
            }

    def save_analysis(self, session_id: str, input_text: str, analysis_dict: Dict[str, Any]) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO saved_analyses (session_id, input_text, analysis_json) VALUES (?, ?, ?)",
                (session_id, input_text, json.dumps(analysis_dict, ensure_ascii=False))
            )
            conn.commit()
            return cursor.lastrowid

    def get_saved_analysis(self, analysis_id: int) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM saved_analyses WHERE id = ?", (analysis_id,))
            row = cursor.fetchone()
            if not row:
                return None
            record = dict(row)
            record['analysis'] = json.loads(record['analysis_json'])
            return record

    def add_verse(
        self, 
        text_sanskrit: str, 
        source_title: str = "External Source", 
        reference: str = "User Added",
        translation: str = "", 
        explanation: str = "", 
        meter: str = "Unknown",
        topic: str = "External", 
        translation_source: str = "",
        meter_status: str = "AI Generated",
        transliteration: str = "",
        grammatical_observations: str = "",
        literary_observations: str = "",
        uncertainty_notes: str = "",
        origin: str = "ai_generated",
        words: Optional[List[Dict[str, Any]]] = None
    ) -> int:
        norm_text = TextProcessor.normalize_for_search(text_sanskrit)
        if not norm_text:
            return 0

        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Check if this verse already exists to prevent duplicate rows
            cursor.execute("SELECT * FROM verses WHERE normalized_text = ?", (norm_text,))
            existing = cursor.fetchone()
            if existing:
                existing_id = existing['id']
                existing_origin = existing['origin'] if 'origin' in existing.keys() else 'curated'

                # If existing is a verified curated verse, do not overwrite it with unverified data
                if existing_origin == 'curated' or existing['meter_status'] == 'Curated':
                    return existing_id

                # If existing is missing fields, safely update missing fields without discarding valid data
                updates = []
                params = []
                if (not existing['translation'] or 'No verified translation' in existing['translation']) and translation:
                    updates.append("translation = ?")
                    params.append(translation)
                if not existing['explanation'] and explanation:
                    updates.append("explanation = ?")
                    params.append(explanation)
                if ('transliteration' in existing.keys() and not existing['transliteration']) and transliteration:
                    updates.append("transliteration = ?")
                    params.append(transliteration)
                if ('grammatical_observations' in existing.keys() and not existing['grammatical_observations']) and grammatical_observations:
                    updates.append("grammatical_observations = ?")
                    params.append(grammatical_observations)
                if ('literary_observations' in existing.keys() and not existing['literary_observations']) and literary_observations:
                    updates.append("literary_observations = ?")
                    params.append(literary_observations)
                if ('uncertainty_notes' in existing.keys() and not existing['uncertainty_notes']) and uncertainty_notes:
                    updates.append("uncertainty_notes = ?")
                    params.append(uncertainty_notes)

                if updates:
                    params.append(existing_id)
                    cursor.execute(f"UPDATE verses SET {', '.join(updates)} WHERE id = ?", params)

                # Check if words are already present
                cursor.execute("SELECT COUNT(*) as cnt FROM word_entries WHERE verse_id = ?", (existing_id,))
                cnt = cursor.fetchone()['cnt']
                if cnt == 0 and words:
                    self._insert_word_entries(cursor, existing_id, words, source_title, origin)

                conn.commit()
                return existing_id

            # Insert new verse
            cursor.execute(
                """
                INSERT INTO verses (
                    text_sanskrit, normalized_text, source_title, reference,
                    translation, translation_source, explanation, meter,
                    meter_status, topic, transliteration, grammatical_observations,
                    literary_observations, uncertainty_notes, origin
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    text_sanskrit, norm_text, source_title, reference,
                    translation, translation_source, explanation, meter,
                    meter_status, topic, transliteration, grammatical_observations,
                    literary_observations, uncertainty_notes, origin
                )
            )
            verse_id = cursor.lastrowid
            if words:
                self._insert_word_entries(cursor, verse_id, words, source_title, origin)
            conn.commit()
            return verse_id

    def _insert_word_entries(
        self, 
        cursor: sqlite3.Cursor, 
        verse_id: int, 
        words: List[Dict[str, Any]], 
        source_title: str, 
        origin: str
    ) -> None:
        for w in words:
            w_word = w.get('word', '').strip()
            if not w_word:
                continue
            status = 'curated' if origin == 'curated' else 'ai_generated'
            translit = w.get('transliteration', '')
            cursor.execute(
                """
                INSERT INTO word_entries (
                    verse_id, word, normalized_word, meaning,
                    grammar_note, source_note, status, transliteration
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    verse_id, 
                    w_word, 
                    TextProcessor.normalize_for_search(w_word),
                    w.get('meaning', ''), 
                    w.get('grammar_note', ''), 
                    source_title,
                    status,
                    translit
                )
            )

