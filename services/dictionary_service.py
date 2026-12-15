from typing import List, Dict, Any, Optional
from repositories.verse_repository import VerseRepository
from services.text_processor import TextProcessor

class DictionaryService:
    def __init__(self, repo: Optional[VerseRepository] = None):
        self.repo = repo or VerseRepository()

    def analyze_tokens(self, text: str) -> List[Dict[str, Any]]:
        """
        Tokenizes Sanskrit text and looks up each token in the local dictionary.
        Returns a structured breakdown with meanings, grammatical notes, and status.
        """
        tokens = TextProcessor.tokenize_words(text)
        if not tokens:
            return []

        # Remove duplicate tokens while preserving order for lookup
        unique_tokens = []
        seen = set()
        for t in tokens:
            if t not in seen:
                seen.add(t)
                unique_tokens.append(t)

        lookups = self.repo.lookup_words(unique_tokens)
        lookup_map = {item['word']: item for item in lookups}

        # Build final token list in original order
        results = []
        for t in tokens:
            if t in lookup_map:
                results.append(lookup_map[t])
            else:
                results.append({
                    'word': t,
                    'normalized_word': TextProcessor.normalize_for_search(t),
                    'meaning': 'No curated entry found in local dictionary',
                    'grammar_note': None,
                    'source_note': None,
                    'status': 'unrecorded',
                    'matched': False
                })

        return results
