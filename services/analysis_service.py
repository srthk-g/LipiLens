from typing import Dict, Any, Optional, List
from config import Config
from repositories.verse_repository import VerseRepository
from services.text_processor import TextProcessor
from services.chandas_analyzer import ChandasAnalyzer
from services.dictionary_service import DictionaryService
from services.ai_service import AIService


class AnalysisService:
    def __init__(self, repo: Optional[VerseRepository] = None):
        self.repo = repo or VerseRepository()
        self.dict_service = DictionaryService(self.repo)

    def _resolve_words(self, text: str, ai_words: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Combines AI word breakdown with curated dictionary entries.
        1. Prefers trusted curated dictionary entries when available.
        2. Otherwise uses the AI-generated word breakdown.
        3. Never leaves an AI-analyzed word showing 'No curated entry found'.
        """
        if not ai_words:
            # Fallback to local tokenization if AI returned no words
            return self.dict_service.analyze_tokens(text)

        resolved = []
        for w in ai_words:
            word_str = w.get('word', '').strip()
            if not word_str:
                continue

            # Check if there is a trusted curated dictionary entry
            dict_matches = self.repo.lookup_words([word_str])
            curated_entry = dict_matches[0] if dict_matches else None

            if curated_entry and curated_entry.get('matched') and curated_entry.get('status') == 'curated':
                resolved.append({
                    'word': word_str,
                    'transliteration': w.get('transliteration', ''),
                    'meaning': curated_entry.get('meaning'),
                    'grammar_note': curated_entry.get('grammar_note') or w.get('grammar_note', ''),
                    'status': 'curated',
                    'origin': 'curated'
                })
            else:
                ai_meaning = w.get('meaning', '').strip() or 'Meaning not determined'
                ai_grammar = w.get('grammar_note', '').strip() or None
                resolved.append({
                    'word': word_str,
                    'transliteration': w.get('transliteration', ''),
                    'meaning': ai_meaning,
                    'grammar_note': ai_grammar,
                    'status': 'ai_generated',
                    'origin': 'ai_generated'
                })

        return resolved

    def analyze_text(self, text: str) -> Dict[str, Any]:
        """
        Coordinates full analysis pipeline:
        1. Unicode normalization & Devanagari validation
        2. Local Chandas Prosodic Analysis (syllables, weights, padas)
        3. Database search for matching verse (curated or previously saved)
        4. If verse is complete, reuses stored verified data without calling AI
        5. If missing or partial, calls AI to generate missing fields
        6. If AI succeeds, automatically persists to SQLite database
        7. If AI fails, returns actionable error details preserving submitted text & prosody
        """
        if not text or not text.strip():
            return {
                'success': False,
                'error': 'Text is empty. Please provide Sanskrit text to analyze.'
            }

        cleaned_text = TextProcessor.normalize_unicode(text)
        is_dev = TextProcessor.is_devanagari(cleaned_text)

        # 1. Local Chandas Prosodic Analysis (always computed locally for syllable badges)
        chandas_res = ChandasAnalyzer.analyze(cleaned_text)

        # 2. Database Lookup for Known Verse
        matched_verse = self.repo.find_matching_verse(cleaned_text)

        if matched_verse:
            has_translation = bool(
                matched_verse.get('translation') 
                and 'No verified translation' not in matched_verse['translation']
            )
            has_words = bool(matched_verse.get('words') and len(matched_verse['words']) > 0)

            # Check if this stored entry is complete
            if has_translation and has_words:
                source_title = matched_verse['source_title']
                reference = matched_verse['reference']
                translation = matched_verse['translation']
                translation_source = matched_verse['translation_source']
                if translation_source and any(s in translation_source for s in ['Google Gemini', 'OpenAI', 'AI Generated']):
                    translation_source = None
                explanation = matched_verse['explanation']
                meter_name = matched_verse.get('meter', chandas_res.get('meter_name', 'Unknown'))
                topic = matched_verse['topic']
                verse_id = matched_verse['id']
                transliteration = matched_verse.get('transliteration', '')
                grammatical_observations = matched_verse.get('grammatical_observations') or "Curated grammatical notes are detailed in the word breakdown table below."
                words = matched_verse.get('words', [])
                literary_observations = matched_verse.get('literary_observations') or (
                    f"Literary note: This verse is from {source_title} ({reference}). "
                    f"It belongs to the theme '{topic}' and represents classical wisdom."
                )
                raw_unc = matched_verse.get('uncertainty_notes') or "Verified entry from LipiLens curated library."
                if 'AI-generated' in raw_unc:
                    uncertainty_notes = "Standard classical interpretation. Cross-reference with critical editions if analyzing variant recensions."
                else:
                    uncertainty_notes = raw_unc

                is_curated = (matched_verse.get('origin') == 'curated' or matched_verse.get('meter_status') == 'Curated')
                if is_curated:
                    analysis_status = "Curated entry"
                else:
                    analysis_status = "Saved analysis (From local library)"

                return {
                    'success': True,
                    'input_text': cleaned_text,
                    'transliteration': transliteration,
                    'is_devanagari': is_dev,
                    'analysis_status': analysis_status,
                    'is_curated': is_curated,
                    'verse_id': verse_id,
                    'source_title': source_title,
                    'reference': reference,
                    'translation': translation,
                    'translation_source': translation_source,
                    'explanation': explanation,
                    'topic': topic,
                    'meter_name': meter_name,
                    'chandas': chandas_res,
                    'words': words,
                    'grammatical_observations': grammatical_observations,
                    'literary_observations': literary_observations,
                    'uncertainty_notes': uncertainty_notes
                }

            # If stored entry is missing translation or words, attempt AI completion below
            existing_verse_id = matched_verse['id']
        else:
            existing_verse_id = None

        # 3. External Verse or Incomplete Stored Verse -> Generate through AI if configured
        if AIService.is_configured():
            ai_res = AIService.analyze_external_verse(cleaned_text)

            if ai_res.get('success'):
                source_title = ai_res.get('source_attribution', 'Source not verified')
                reference = "External or unindexed Sanskrit verse"
                translation = ai_res.get('translation', 'No translation available.')
                translation_source = None
                explanation = ai_res.get('explanation', '')
                transliteration = ai_res.get('transliteration', '')
                grammatical_observations = ai_res.get('grammatical_observations', '')
                literary_observations = ai_res.get('literary_observations', 'No notable literary devices recorded.')
                raw_uncertainty = ai_res.get('uncertainty_notes', '')
                if not raw_uncertainty or 'AI-generated' in raw_uncertainty:
                    uncertainty_notes = 'Standard classical interpretation. Cross-reference with critical editions if analyzing variant recensions.'
                else:
                    uncertainty_notes = raw_uncertainty

                # Meter determination
                if chandas_res.get('status') == 'Rule-based result':
                    meter_name = chandas_res.get('meter_name')
                else:
                    meter_name = ai_res.get('meter_name', chandas_res.get('meter_name', 'Unknown'))
                    if ai_res.get('chandas_reasoning'):
                        chandas_res['explanation'] = (chandas_res.get('explanation', '') + f" Additional observation: {ai_res.get('chandas_reasoning')}").strip()

                # Resolve words: prefer curated dictionary entries, otherwise use AI meanings
                words = self._resolve_words(cleaned_text, ai_res.get('words', []))

                # Save generated analysis to SQLite database automatically
                saved_id = self.repo.add_verse(
                    text_sanskrit=cleaned_text,
                    source_title=source_title,
                    reference=reference,
                    translation=translation,
                    explanation=explanation,
                    meter=meter_name,
                    topic='External',
                    translation_source=translation_source,
                    meter_status='Analyzed',
                    transliteration=transliteration,
                    grammatical_observations=grammatical_observations,
                    literary_observations=literary_observations,
                    uncertainty_notes=uncertainty_notes,
                    origin='ai_generated',
                    words=words
                )

                return {
                    'success': True,
                    'input_text': cleaned_text,
                    'transliteration': transliteration,
                    'is_devanagari': is_dev,
                    'analysis_status': "Complete analysis (External verse)",
                    'is_curated': False,
                    'verse_id': saved_id,
                    'source_title': source_title,
                    'reference': reference,
                    'translation': translation,
                    'translation_source': translation_source,
                    'explanation': explanation,
                    'topic': 'External',
                    'meter_name': meter_name,
                    'chandas': chandas_res,
                    'words': words,
                    'grammatical_observations': grammatical_observations,
                    'literary_observations': literary_observations,
                    'uncertainty_notes': uncertainty_notes
                }

            else:
                # AI generation failed -> Do NOT claim success! Return actionable error details
                err_msg = ai_res.get('message', 'AI analysis service encountered an error.')
                words = self.dict_service.analyze_tokens(cleaned_text)

                return {
                    'success': False,
                    'error': err_msg,
                    'error_type': ai_res.get('error_type', 'provider_error'),
                    'input_text': cleaned_text,
                    'transliteration': '',
                    'is_devanagari': is_dev,
                    'analysis_status': "AI Analysis Failed",
                    'is_curated': False,
                    'verse_id': existing_verse_id,
                    'source_title': "Source not verified",
                    'reference': "External or unindexed text",
                    'translation': f"No verified translation available. ({err_msg})",
                    'translation_source': None,
                    'explanation': "The AI linguistic analysis service could not be completed for this verse.",
                    'topic': "External",
                    'meter_name': chandas_res.get('meter_name', 'Unknown'),
                    'chandas': chandas_res,
                    'words': words,
                    'grammatical_observations': "",
                    'literary_observations': "",
                    'uncertainty_notes': err_msg,
                    'allow_retry': True,
                    'model_used': ai_res.get('model_used')
                }

        else:
            # AI not configured -> standard rule-based fallback
            if chandas_res.get('status') == 'Rule-based result':
                analysis_status = "Rule-based result"
            else:
                analysis_status = "Partial analysis"

            source_title = "Source not verified"
            reference = "External or unindexed text"
            translation = "No verified translation available in local database. To enable automated translations for arbitrary verses, configure GEMINI_API_KEY in .env."
            words = self.dict_service.analyze_tokens(cleaned_text)

            return {
                'success': True,
                'input_text': cleaned_text,
                'transliteration': "",
                'is_devanagari': is_dev,
                'analysis_status': analysis_status,
                'is_curated': False,
                'verse_id': existing_verse_id,
                'source_title': source_title,
                'reference': reference,
                'translation': translation,
                'translation_source': None,
                'explanation': "This text was not identified as a curated verse in the LipiLens library. Local rule-based prosody and word lookups are displayed below.",
                'topic': "External",
                'meter_name': chandas_res.get('meter_name', 'Unknown'),
                'chandas': chandas_res,
                'words': words,
                'grammatical_observations': "Detailed grammatical parsing for arbitrary text requires an active AI provider.",
                'literary_observations': "Automated literary analysis is not available for custom text without an active AI provider.",
                'uncertainty_notes': "Rule-based analysis only. Set GEMINI_API_KEY in .env to enable AI translation and word breakdown."
            }
