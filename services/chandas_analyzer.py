import re
import unicodedata
from typing import List, Dict, Any, Tuple

class ChandasAnalyzer:
    """
    Conservative rule-based Sanskrit prosody (Chandas) analyzer.
    Focuses on classical Anushtubh (Shloka) and general syllabic weight (Laghu/Guru) analysis.
    """

    SHORT_INDEPENDENT_VOWELS = {'अ', 'इ', 'उ', 'ऋ', 'ऌ'}
    LONG_INDEPENDENT_VOWELS = {'आ', 'ई', 'ऊ', 'ॠ', 'ॡ', 'ए', 'ऐ', 'ओ', 'औ'}

    SHORT_MATRAS = {'ि', 'ु', 'ृ', 'ॢ'}
    LONG_MATRAS = {'ा', 'ी', 'ू', 'ॄ', 'ॣ', 'े', 'ै', 'ो', 'ौ'}

    ALL_MATRAS = SHORT_MATRAS | LONG_MATRAS
    VIRAMA = '्'
    ANUSVARA = 'ं'
    VISARGA = 'ः'
    CANDRABINDU = 'ँ'

    CONSONANTS = set(
        'कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळक्षज्ञ'
    )

    @classmethod
    def is_devanagari_char(cls, ch: str) -> bool:
        code = ord(ch)
        return 0x0900 <= code <= 0x097F

    @classmethod
    def clean_text(cls, text: str) -> str:
        if not text:
            return ""
        norm = unicodedata.normalize('NFC', text)
        # Standardize dandas
        norm = norm.replace('||', '॥').replace('|', '।')
        return norm.strip()

    @classmethod
    def split_into_padas(cls, text: str) -> List[str]:
        """
        Splits a verse into padas.
        Standard shlokas have two hemistichs separated by dandas (। and ॥).
        Each hemistich usually contains 2 padas.
        """
        cleaned = cls.clean_text(text)
        if not cleaned:
            return []

        # Remove trailing verse numbering like (१), (1), ॥ १ ॥, etc.
        cleaned = re.sub(r'[\(\[\{][\d\u0966-\u096F\s\.\-—]+[\)\]\}]\s*$', '', cleaned)

        # First, split by dandas and newlines
        lines = re.split(r'[।॥\n]+', cleaned)
        hemistichs = [line.strip() for line in lines if line.strip()]

        padas = []
        for h in hemistichs:
            # Check how many syllables in this hemistich
            sylls = cls.extract_syllables(h)
            if not sylls:
                continue

            # If hemistich has between 14 and 18 syllables (typical 16 for 2 Anushtubh padas)
            if 14 <= len(sylls) <= 18:
                mid = len(sylls) // 2
                # Split syllables into two halves
                pada1_text = "".join(s['text'] for s in sylls[:mid])
                pada2_text = "".join(s['text'] for s in sylls[mid:])
                padas.append(pada1_text)
                padas.append(pada2_text)
            else:
                padas.append(h)

        valid_padas = [p for p in padas if len(cls.extract_syllables(p)) > 0]
        return valid_padas if valid_padas else [cleaned]

    @classmethod
    def extract_syllables(cls, text: str) -> List[Dict[str, Any]]:
        """
        Tokenizes Devanagari text into approximate syllabic units (aksharas)
        and tracks consonants, vowel nucleus, following conjuncts, and codas.
        """
        norm = cls.clean_text(text)
        # Remove dandas and punctuation from token analysis
        norm = re.sub(r'[।॥,\.\-\—\_\'\":;!?\(\)\[\]\{\}ऽ]+', ' ', norm)
        
        # We parse characters linearly into aksharas
        # An akshara has:
        # [consonant + virama]* + (independent vowel | consonant (+ matra)?) + [anusvara | visarga]? + [consonant + virama (if coda)]?
        chars = list(norm)
        n = len(chars)
        i = 0

        raw_syllables: List[Dict[str, Any]] = []

        while i < n:
            ch = chars[i]

            # Skip whitespace
            if ch.isspace():
                i += 1
                continue

            if not cls.is_devanagari_char(ch):
                i += 1
                continue

            # Start an akshara
            akshara_chars = []
            onset_consonants = []
            vowel_type = None  # 'short' or 'long'
            has_modifier = False  # anusvara or visarga

            # Collect leading consonants with virama (e.g. pr-, tr-, sk-)
            while i < n and (chars[i] in cls.CONSONANTS or (0x0915 <= ord(chars[i]) <= 0x0939)):
                c = chars[i]
                if i + 1 < n and chars[i + 1] == cls.VIRAMA:
                    akshara_chars.append(c)
                    akshara_chars.append(cls.VIRAMA)
                    onset_consonants.append(c)
                    i += 2
                else:
                    # Single consonant without virama -> vowel is inherent 'a' or has following matra
                    break

            if i >= n:
                # Trailing consonants with virama attached to previous syllable if possible
                if akshara_chars and raw_syllables:
                    raw_syllables[-1]['text'] += "".join(akshara_chars)
                    raw_syllables[-1]['coda_consonant'] = True
                break

            # Now we must have an independent vowel OR a base consonant
            curr = chars[i]
            if curr in cls.SHORT_INDEPENDENT_VOWELS:
                akshara_chars.append(curr)
                vowel_type = 'short'
                i += 1
            elif curr in cls.LONG_INDEPENDENT_VOWELS:
                akshara_chars.append(curr)
                vowel_type = 'long'
                i += 1
            elif curr in cls.CONSONANTS or (0x0915 <= ord(curr) <= 0x0939):
                akshara_chars.append(curr)
                i += 1
                # Check if it has a matra
                if i < n and chars[i] in cls.ALL_MATRAS:
                    matra = chars[i]
                    akshara_chars.append(matra)
                    if matra in cls.LONG_MATRAS:
                        vowel_type = 'long'
                    else:
                        vowel_type = 'short'
                    i += 1
                elif i < n and chars[i] == cls.VIRAMA:
                    # It's a halant without vowel! Attach as coda to previous syllable
                    akshara_chars.append(cls.VIRAMA)
                    i += 1
                    if raw_syllables:
                        raw_syllables[-1]['text'] += "".join(akshara_chars)
                        raw_syllables[-1]['coda_consonant'] = True
                    continue
                else:
                    # Inherent short 'a'
                    vowel_type = 'short'
            else:
                # Other characters (nukta, etc.)
                akshara_chars.append(curr)
                i += 1

            # Check for anusvara or visarga
            if i < n and chars[i] in {cls.ANUSVARA, cls.VISARGA, cls.CANDRABINDU}:
                akshara_chars.append(chars[i])
                has_modifier = True
                i += 1

            if akshara_chars and vowel_type is not None:
                raw_syllables.append({
                    'text': "".join(akshara_chars),
                    'vowel_type': vowel_type,
                    'has_modifier': has_modifier,
                    'coda_consonant': False,
                    'next_is_conjunct': False
                })

        # Post-process: Check if a syllable is followed by a conjunct consonant in the next syllable
        for s_idx in range(len(raw_syllables)):
            if s_idx + 1 < len(raw_syllables):
                next_text = raw_syllables[s_idx + 1]['text']
                # If next syllable starts with a conjunct (contains virama before main vowel)
                # or begins with two consonants (e.g. 'स्त', 'प्र', 'ण्य')
                if cls.VIRAMA in next_text:
                    # Check if virama is part of an onset cluster
                    first_virama_pos = next_text.find(cls.VIRAMA)
                    if first_virama_pos > 0:
                        raw_syllables[s_idx]['next_is_conjunct'] = True

        return raw_syllables

    @classmethod
    def classify_syllables(cls, syllables: List[Dict[str, Any]], is_padanta: bool = False) -> List[Dict[str, Any]]:
        """
        Classifies each syllable as Laghu (˘) or Guru (¯) based on classical prosody rules:
        - Long vowel (दीर्घ स्वर) -> Guru
        - Followed by Anusvara (ं) or Visarga (ः) -> Guru
        - Followed by conjunct consonant (संयोगपर) -> Guru
        - Syllable with closed coda (व्यञ्जनान्त / हलन्त) -> Guru
        - Short vowel alone -> Laghu
        - Final syllable of pada can optionally be considered Guru if needed
        """
        classified = []
        total = len(syllables)

        for idx, s in enumerate(syllables):
            weight = "Laghu"
            symbol = "˘"
            rule = "Short vowel (ह्रस्व स्वर)"

            if s['vowel_type'] == 'long':
                weight = "Guru"
                symbol = "¯"
                rule = "Long vowel (दीर्घ स्वर)"
            elif s['has_modifier']:
                weight = "Guru"
                symbol = "¯"
                rule = "Vowel with Anusvara/Visarga (अनुस्वार/विसर्गयुक्त)"
            elif s.get('coda_consonant'):
                weight = "Guru"
                symbol = "¯"
                rule = "Closed consonant coda (हलन्त युक्त)"
            elif s.get('next_is_conjunct'):
                weight = "Guru"
                symbol = "¯"
                rule = "Followed by conjunct consonant (संयोगपर)"
            elif idx == total - 1 and is_padanta:
                # Padanta optionally Guru in prosody
                weight = "Guru"
                symbol = "¯"
                rule = "Pada-ending syllable (पादान्त विकल्प)"

            classified.append({
                'text': s['text'],
                'weight': weight,
                'symbol': symbol,
                'rule_applied': rule
            })

        return classified

    @classmethod
    def analyze(cls, text: str) -> Dict[str, Any]:
        """
        Performs full Chandas analysis of text.
        Returns structured analysis suitable for display in UI and Syllable Visualizer.
        """
        if not text or not text.strip():
            return {
                'success': False,
                'status': 'Unable to determine reliably',
                'meter_name': 'Unknown',
                'total_syllables': 0,
                'padas': [],
                'explanation': 'Input text is empty.'
            }

        cleaned = cls.clean_text(text)
        pada_texts = cls.split_into_padas(cleaned)

        if not pada_texts:
            return {
                'success': False,
                'status': 'Unable to determine reliably',
                'meter_name': 'Unknown',
                'total_syllables': 0,
                'padas': [],
                'explanation': 'Could not extract valid Devanagari syllables.'
            }

        padas_data = []
        total_syllables = 0
        all_pattern = []

        for p_idx, p_text in enumerate(pada_texts, start=1):
            raw_sylls = cls.extract_syllables(p_text)
            classified_sylls = cls.classify_syllables(raw_sylls, is_padanta=True)
            total_syllables += len(classified_sylls)

            pada_pattern = " ".join(s['symbol'] for s in classified_sylls)
            all_pattern.append(f"Pada {p_idx}: {pada_pattern}")

            padas_data.append({
                'index': p_idx,
                'text': p_text,
                'syllable_count': len(classified_sylls),
                'pattern': pada_pattern,
                'syllables': classified_sylls
            })

        # Meter Recognition Rules
        meter_name = "Unknown / Irregular"
        status = "Unable to determine reliably"
        explanation = "The syllable count and pattern do not match supported classical meters."

        syllable_counts = [p['syllable_count'] for p in padas_data]

        # Check for Anushtubh (Shloka)
        # 4 padas, each of 8 syllables (total 32 syllables)
        # Or 2 hemistichs of 16 syllables
        if len(padas_data) == 4 and all(c == 8 for c in syllable_counts):
            # Verify Shloka pathya criteria
            # In each pada: 5th is typically Laghu
            # In pada 2 and 4: 5th is Laghu, 6th is Guru, 7th is Laghu (˘ ¯ ˘)
            even_padas_match = True
            for idx in [1, 3]:  # Pada 2 and 4 (0-indexed 1 and 3)
                p = padas_data[idx]['syllables']
                if len(p) == 8:
                    if p[4]['weight'] != 'Laghu' or p[5]['weight'] != 'Guru' or p[6]['weight'] != 'Laghu':
                        even_padas_match = False

            if even_padas_match:
                meter_name = "Anushtubh / Shloka (अनुष्टुभ् / श्लोक)"
                status = "Rule-based result"
                explanation = (
                    "Matches standard classical Anushtubh (Shloka) with 4 padas of 8 syllables each (32 syllables). "
                    "The classical Pathya cadence (5th Laghu, 6th Guru, 7th Laghu in even quarters) is strictly satisfied."
                )
            else:
                meter_name = "Anushtubh variant (अनुष्टुभ् भेद)"
                status = "Rule-based result"
                explanation = (
                    "Contains 4 quarters of 8 syllables each (total 32 syllables), conforming to the Anushtubh family, "
                    "with a traditional non-pathya / vipula rhythmic variation."
                )
        elif len(padas_data) == 2 and all(c == 16 for c in syllable_counts):
            meter_name = "Anushtubh / Shloka (अनुष्टुभ्)"
            status = "Rule-based result"
            explanation = "Contains 2 hemistichs of 16 syllables each, totaling 32 syllables (typical Anushtubh meter)."
        elif total_syllables == 32 and (len(padas_data) in [2, 4]):
            meter_name = "Anushtubh / Shloka (अनुष्टुभ् - 32 अक्षराणि)"
            status = "Rule-based result"
            explanation = f"Total of 32 syllables distributed across {len(padas_data)} lines, matching the syllable count of the Anushtubh meter."
        elif total_syllables == 44 and all(c == 11 for c in syllable_counts):
            meter_name = "Trishtubh / Upajati family (त्रिष्टुभ् / उपजाति)"
            status = "Rule-based result"
            explanation = "4 quarters of 11 syllables each (total 44 syllables), characteristic of the classical Trishtubh / Upajati family."
        elif total_syllables == 24 and (all(c == 8 for c in syllable_counts) or total_syllables == 24):
            meter_name = "Gayatri (गायत्री - 24 अक्षराणि)"
            status = "Rule-based result"
            explanation = "Total of 24 syllables, matching the Vedic Gayatri meter structure."
        elif total_syllables > 0:
            status = "Partial analysis"
            explanation = f"Detected {total_syllables} syllables across {len(padas_data)} pada(s). The pattern did not match a supported fixed meter rule."

        return {
            'success': True,
            'status': status,
            'meter_name': meter_name,
            'total_syllables': total_syllables,
            'padas': padas_data,
            'overall_pattern': "\n".join(all_pattern),
            'explanation': explanation
        }
