import os
import sys
import json
import sqlite3

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config import Config
from repositories.verse_repository import VerseRepository
from services.text_processor import TextProcessor

DEFAULT_QUIZ_QUESTIONS = [
    {
        "question": "In the famous verse 'कर्मण्येवाधिकारस्ते मा फलेषु कदाचन', what does the phrase 'मा फलेषु कदाचन' mean?",
        "options_json": json.dumps([
            "Never to the fruits of action",
            "Always desire quick rewards",
            "Abandon all actions entirely",
            "Perform actions only when compelled"
        ]),
        "correct_option": 0,
        "explanation": "'मा' is a prohibitive particle meaning 'not/never', 'फलेषु' means 'in the fruits/results', and 'कदाचन' means 'at any time/ever'.",
        "topic": "Word meanings"
    },
    {
        "question": "What is the classical meter (Chandas) of 'कर्मण्येवाधिकारस्ते मा फलेषु कदाचन'?",
        "options_json": json.dumps([
            "Anushtubh / Shloka (32 syllables in 4 padas of 8 syllables)",
            "Trishtubh (44 syllables in 4 padas of 11 syllables)",
            "Gayatri (24 syllables in 3 padas of 8 syllables)",
            "Shardulavikridita (19 syllables per pada)"
        ]),
        "correct_option": 0,
        "explanation": "The verse conforms to the classical Anushtubh meter, consisting of 4 quarters (padas) of 8 syllables each (8 × 4 = 32 syllables).",
        "topic": "Meter recognition"
    },
    {
        "question": "According to the rule of Sanskrit prosody, when is a short vowel (ह्रस्व) classified as Guru (ग / heavy)?",
        "options_json": json.dumps([
            "When followed by an Anusvara (ं), Visarga (ः), or conjunct consonant (संयोग)",
            "Only when placed at the exact beginning of a line",
            "Whenever it is pronounced loudly",
            "Never; short vowels are always Laghu under all circumstances"
        ]),
        "correct_option": 0,
        "explanation": "A short vowel becomes Guru when closed by an Anusvara, a Visarga, or followed by a conjunct consonant cluster (संयोगपर), or at the end of a pada (पादान्त विकल्प).",
        "topic": "Laghu/Guru prosody"
    },
    {
        "question": "In the Subhashita 'विद्या ददाति विनयं विनयाद्याति पात्रताम्', what does 'पात्रताम्' mean?",
        "options_json": json.dumps([
            "Humility and modesty",
            "Worthiness, capacity, or competence",
            "Great monetary wealth",
            "Anger and frustration"
        ]),
        "correct_option": 1,
        "explanation": "'पात्रता' refers to worthiness, fitness, or merit acquired through self-discipline and education.",
        "topic": "Word meanings"
    },
    {
        "question": "What is the central philosophical message of the phrase 'वसुधैव कुटुम्बकम्' from the Maha Upanishad?",
        "options_json": json.dumps([
            "The entire earth and all its people are one single family",
            "Only one's immediate biological kin should be respected",
            "One should travel across the globe constantly",
            "Material possessions are the ultimate goal of life"
        ]),
        "correct_option": 0,
        "explanation": "'वसुधा' (earth) + 'एव' (indeed) + 'कुटुम्बकम्' (family) expresses universal kinship transcending parochial prejudice.",
        "topic": "Verse meaning"
    },
    {
        "question": "In Pingala's prosodic formula for Anushtubh ('श्लोके षष्ठं गुरु ज्ञेयं...'), which syllable is everywhere (in all padas) Laghu?",
        "options_json": json.dumps([
            "The 5th syllable (पञ्चमम्)",
            "The 1st syllable (प्रथमम्)",
            "The 8th syllable (अष्टमम्)",
            "The 3rd syllable (तृतीयम्)"
        ]),
        "correct_option": 0,
        "explanation": "The traditional rule states: 'श्लोके षष्ठं गुरु ज्ञेयं सर्वत्र लघु पञ्चमम्' — the 5th syllable is everywhere short (Laghu), and the 6th is everywhere long (Guru).",
        "topic": "Meter recognition"
    },
    {
        "question": "In the syllable 'वि' in the word 'विद्या' (vidyā), why is 'वि' classified as Guru even though 'इ' is a short vowel?",
        "options_json": json.dumps([
            "Because it is followed by the conjunct consonant 'द्या' (d + y)",
            "Because 'वि' is a prefix",
            "Because of a poetic license exception",
            "Because it has an Anusvara"
        ]),
        "correct_option": 0,
        "explanation": "In Sanskrit prosody, when a short vowel is followed by a conjunct consonant (संयोगपर), the syllable is closed by the first consonant and counted as Guru.",
        "topic": "Laghu/Guru prosody"
    },
    {
        "question": "In Kalidasa's Raghuvamsha invocation 'वागर्थाविव संपृक्तौ', what does 'वागर्थौ' mean?",
        "options_json": json.dumps([
            "Word (वाक्) and meaning (अर्थ)",
            "Action and result",
            "Body and mind",
            "Sky and earth"
        ]),
        "correct_option": 0,
        "explanation": "'वागर्थौ' is a dvandva compound of वाक् (speech/word) and अर्थ (sense/meaning), compared to the union of Parvati and Shiva.",
        "topic": "Word meanings"
    },
    {
        "question": "What is the meaning of 'उद्यमेन हि सिध्यन्ति कार्याणि न मनोरथैः'?",
        "options_json": json.dumps([
            "Undertakings succeed through hard work and exertion, not mere wishful thinking",
            "Success depends purely on luck and fortune",
            "Sleeping helps conserve energy for lions",
            "Tasks should be postponed until perfect inspiration arrives"
        ]),
        "correct_option": 0,
        "explanation": "'उद्यमेन' means through diligence and action; 'मनोरथैः' means through mere mental desires or daydreams.",
        "topic": "Verse meaning"
    },
    {
        "question": "In the Pavamana mantra 'तमसो मा ज्योतिर्गमय', what does 'ज्योतिः' signify?",
        "options_json": json.dumps([
            "Light, knowledge, and spiritual illumination",
            "A physical lamp or fire",
            "The stars in the sky",
            "A golden ornament"
        ]),
        "correct_option": 0,
        "explanation": "'ज्योतिः' represents illumination, truth, and spiritual awareness contrasting with 'तमसः' (darkness/ignorance).",
        "topic": "Word meanings"
    }
]

def seed_database(repo: VerseRepository = None) -> None:
    if repo is None:
        repo = VerseRepository()

    # Initialize schema first
    repo.init_db()

    verses_file = os.path.join(Config.BASE_DIR, 'data', 'sample_verses.json')
    if not os.path.exists(verses_file):
        print(f"Verses file not found at {verses_file}")
        return

    with open(verses_file, 'r', encoding='utf-8') as f:
        verses_data = json.load(f)

    with repo.get_connection() as conn:
        cursor = conn.cursor()

        inserted_verses = 0
        skipped_verses = 0

        for item in verses_data:
            sanskrit_text = item['text_sanskrit']
            norm_text = TextProcessor.normalize_for_search(sanskrit_text)

            # Check if already present (idempotent check)
            cursor.execute("SELECT id FROM verses WHERE normalized_text = ?", (norm_text,))
            existing = cursor.fetchone()

            if existing:
                skipped_verses += 1
                verse_id = existing['id']
            else:
                cursor.execute(
                    """
                    INSERT INTO verses (
                        text_sanskrit, normalized_text, source_title, reference,
                        translation, translation_source, explanation, meter,
                        meter_status, topic
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        sanskrit_text,
                        norm_text,
                        item.get('source_title', 'Unknown'),
                        item.get('reference', ''),
                        item.get('translation', ''),
                        item.get('translation_source', ''),
                        item.get('explanation', ''),
                        item.get('meter', 'Anushtubh'),
                        item.get('meter_status', 'Curated'),
                        item.get('topic', 'General')
                    )
                )
                verse_id = cursor.lastrowid
                inserted_verses += 1

            # Seed words if any
            words = item.get('words', [])
            for w in words:
                word_text = w.get('word', '').strip()
                if not word_text:
                    continue
                norm_word = TextProcessor.normalize_for_search(word_text)
                # Check if this word entry already exists for this verse
                cursor.execute(
                    "SELECT id FROM word_entries WHERE verse_id = ? AND normalized_word = ?",
                    (verse_id, norm_word)
                )
                if not cursor.fetchone():
                    cursor.execute(
                        """
                        INSERT INTO word_entries (
                            verse_id, word, normalized_word, meaning,
                            grammar_note, source_note, status
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            verse_id,
                            word_text,
                            norm_word,
                            w.get('meaning', ''),
                            w.get('grammar_note', ''),
                            w.get('source_note', item.get('source_title', '')),
                            w.get('status', 'curated')
                        )
                    )

        # Seed Quiz Questions
        inserted_quizzes = 0
        for q in DEFAULT_QUIZ_QUESTIONS:
            cursor.execute(
                "SELECT id FROM quiz_questions WHERE question = ?",
                (q['question'],)
            )
            if not cursor.fetchone():
                cursor.execute(
                    """
                    INSERT INTO quiz_questions (
                        question, options_json, correct_option, explanation, topic
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        q['question'],
                        q['options_json'],
                        q['correct_option'],
                        q['explanation'],
                        q.get('topic', 'General')
                    )
                )
                inserted_quizzes += 1

        conn.commit()

        print(f"Database seeding complete: {inserted_verses} verses inserted, {skipped_verses} skipped (already present), {inserted_quizzes} quiz questions inserted.")

if __name__ == '__main__':
    seed_database()
