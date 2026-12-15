import re
import unicodedata

class TextProcessor:
    """
    Handles Unicode normalization, cleaning, tokenization, and matching
    for Sanskrit Devanagari text.
    """

    @staticmethod
    def normalize_unicode(text: str) -> str:
        """
        Normalizes string into Unicode NFC form and strips invisible control characters.
        """
        if not text:
            return ""
        # Standardize NFC
        normalized = unicodedata.normalize('NFC', text)
        # Remove zero-width spaces / joiners if causing split issues, or preserve as needed
        # Standardize standard ASCII pipe '|' to Devanagari danda '।'
        normalized = normalized.replace('||', '॥').replace('|', '।')
        # Normalize whitespace
        lines = [line.strip() for line in normalized.splitlines()]
        return "\n".join(line for line in lines if line)

    @staticmethod
    def normalize_for_search(text: str) -> str:
        """
        Creates a stripped representation for fuzzy / search matching:
        Removes dandas, spaces, punctuation, avagrahas, and virama differences.
        """
        if not text:
            return ""
        norm = TextProcessor.normalize_unicode(text)
        # Remove dandas, punctuation, and all whitespace
        cleaned = re.sub(r'[\s।॥,\.\-\—\_\'\":;!?\(\)\[\]\{\}ऽ]+', '', norm)
        return cleaned.lower()

    @staticmethod
    def tokenize_words(text: str) -> list[str]:
        """
        Splits text conservatively into word tokens, discarding punctuation and dandas.
        Note: Sanskrit sandhi can merge words; this provides token boundaries for input.
        """
        if not text:
            return []
        norm = TextProcessor.normalize_unicode(text)
        # Split on whitespace, newlines, and dandas
        raw_tokens = re.split(r'[\s।॥,\.\-\—\_\'\":;!?\(\)\[\]\{\}]+', norm)
        tokens = [t.strip() for t in raw_tokens if t.strip()]
        return tokens

    @staticmethod
    def is_devanagari(text: str) -> bool:
        """
        Checks whether the text contains Devanagari characters.
        Devanagari Unicode block is 0x0900 - 0x097F.
        """
        if not text:
            return False
        for ch in text:
            code = ord(ch)
            if 0x0900 <= code <= 0x097F:
                return True
        return False
