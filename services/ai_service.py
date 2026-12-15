import os
import time
import base64
import json
import logging
from typing import Dict, Any, Optional, List, Tuple
from config import Config

logger = logging.getLogger(__name__)

# Check Google Gemini SDK availability
try:
    from google import genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

# Check OpenAI SDK availability (as fallback)
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class AIService:
    """
    Manages AI-assisted OCR comparison & correction and
    in-depth Sanskrit linguistic analysis for arbitrary verses.
    Supports Google Gemini (free tier primary) and OpenAI (fallback).
    """

    @classmethod
    def get_provider(cls) -> Optional[str]:
        """
        Detects active AI provider. Prioritizes Google Gemini,
        falling back to OpenAI if configured.
        """
        gemini_key = getattr(Config, 'GEMINI_API_KEY', None)
        if GEMINI_AVAILABLE and gemini_key and gemini_key.strip():
            return 'gemini'
        
        openai_key = getattr(Config, 'OPENAI_API_KEY', None)
        if OPENAI_AVAILABLE and openai_key and openai_key.strip():
            return 'openai'

        return None

    @classmethod
    def is_configured(cls) -> bool:
        return cls.get_provider() is not None

    @classmethod
    def get_status(cls) -> Dict[str, Any]:
        provider = cls.get_provider()
        if provider == 'gemini':
            model = getattr(Config, 'GEMINI_MODEL', 'gemini-3.5-flash-lite')
            return {
                'configured': True,
                'provider': 'Google Gemini',
                'model': model,
                'message': f'AI Vision & Analysis Active (Google Gemini: {model})'
            }
        elif provider == 'openai':
            model = getattr(Config, 'OPENAI_MODEL', 'gpt-4o-mini')
            return {
                'configured': True,
                'provider': 'OpenAI',
                'model': model,
                'message': f'AI Vision & Analysis Active (OpenAI: {model})'
            }
        else:
            sdk_status = []
            if GEMINI_AVAILABLE:
                sdk_status.append('google-genai installed')
            if OPENAI_AVAILABLE:
                sdk_status.append('openai installed')
            status_str = f" ({', '.join(sdk_status)})" if sdk_status else " (SDKs not installed)"
            return {
                'configured': False,
                'provider': 'Not Configured',
                'model': 'None',
                'message': f'AI Provider not configured. Add GEMINI_API_KEY to .env{status_str}'
            }

    @classmethod
    def _get_gemini_client(cls) -> Optional[Any]:
        if not GEMINI_AVAILABLE or not getattr(Config, 'GEMINI_API_KEY', None):
            return None
        return genai.Client(api_key=Config.GEMINI_API_KEY)

    @classmethod
    def _get_openai_client(cls) -> Optional[Any]:
        if not OPENAI_AVAILABLE or not getattr(Config, 'OPENAI_API_KEY', None):
            return None
        return OpenAI(
            api_key=Config.OPENAI_API_KEY,
            timeout=Config.AI_REQUEST_TIMEOUT
        )

    @classmethod
    def _get_client(cls) -> Optional[Any]:
        """Convenience method returning the active provider client."""
        provider = cls.get_provider()
        if provider == 'gemini':
            return cls._get_gemini_client()
        elif provider == 'openai':
            return cls._get_openai_client()
        return None

    @classmethod
    def _call_gemini_with_failover(
        cls,
        client: Any,
        primary_model: str,
        contents: Any,
        config: Any
    ) -> Tuple[Any, str]:
        """
        Executes a Gemini API request with high-availability model failover.
        If the primary model is experiencing high demand (HTTP 503) or unavailability,
        it automatically fails over to alternative fast flash models in order:
        [primary_model, 'gemini-3.5-flash-lite', 'gemini-flash-lite-latest', 'gemini-3-flash-preview', 'gemini-3.8-flash'].
        """
        candidate_models = [
            primary_model,
            'gemini-3.5-flash-lite',
            'gemini-flash-lite-latest',
            'gemini-3-flash-preview',
            'gemini-3.8-flash'
        ]
        seen = set()
        ordered_models = []
        for m in candidate_models:
            if m and m not in seen:
                seen.add(m)
                ordered_models.append(m)

        last_err = None
        for model in ordered_models:
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=contents,
                    config=config
                )
                return response, model
            except Exception as e:
                last_err = e
                err_str = str(e).lower()
                is_demand_or_unavailable = any(sig in err_str for sig in [
                    '503', 'unavailable', 'high demand', 'overloaded', 'spikes in demand', 'temporarily unavailable'
                ])
                is_not_found = '404' in err_str or 'not found' in err_str

                if is_demand_or_unavailable or is_not_found:
                    logger.warning(
                        f"Model '{model}' encountered availability spike ({e}). "
                        f"Failing over to alternative high-availability model..."
                    )
                    continue
                else:
                    raise e

        if last_err:
            raise last_err
        raise RuntimeError("No candidate Gemini models were available.")

    @classmethod
    def _parse_provider_error(cls, err: Exception, provider: str, model_name: str) -> Dict[str, Any]:
        """Parses API errors and produces actionable, user-friendly explanations."""
        err_msg = str(err)
        logger.error(f"AI {provider} error with model {model_name}: {err_msg}")
        
        if "503" in err_msg or "UNAVAILABLE" in err_msg or "high demand" in err_msg.lower():
            return {
                'success': False,
                'error_type': 'model_high_demand',
                'message': (
                    "The analysis service is temporarily experiencing high demand (503). "
                    "Automatic high-availability failover has been enabled. Please click 'Retry Analysis' in a moment."
                )
            }
        elif "404" in err_msg or "not found" in err_msg.lower():
            return {
                'success': False,
                'error_type': 'model_not_found',
                'message': (
                    f"Model '{model_name}' was not found or is not supported (404 NOT_FOUND). "
                    "Please set GEMINI_MODEL to 'gemini-3.8-flash' or 'gemini-flash-latest' in your .env file."
                )
            }
        elif "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg or "quota" in err_msg.lower():
            return {
                'success': False,
                'error_type': 'quota_exhausted',
                'message': (
                    "Google Gemini API quota has been exhausted (429 Rate Limit/Quota). "
                    "Please wait for your free tier quota window to reset, or check quota limits in Google AI Studio."
                )
            }
        elif "400" in err_msg or "403" in err_msg or "API_KEY_INVALID" in err_msg or "API key not valid" in err_msg:
            return {
                'success': False,
                'error_type': 'invalid_credentials',
                'message': (
                    f"Invalid or unauthorized API key for {provider} (400/403). "
                    "Please check your API key in the .env file."
                )
            }
        else:
            return {
                'success': False,
                'error_type': 'provider_error',
                'message': f"AI {provider} analysis encountered an error: {err_msg}"
            }

    @classmethod
    def _clean_json_text(cls, raw_text: str) -> str:
        """Strips markdown code fences and extraneous whitespace from model response."""
        text = raw_text.strip()
        if text.startswith('```'):
            lines = text.splitlines()
            if lines[0].startswith('```'):
                lines = lines[1:]
            if lines and lines[-1].strip() == '```':
                lines = lines[:-1]
            text = '\n'.join(lines).strip()
        return text

    @classmethod
    def _encode_image_b64(cls, image_path: str) -> str:
        """Converts an image file to a base64 data URI (used for OpenAI)."""
        ext = image_path.rsplit('.', 1)[-1].lower() if '.' in image_path else 'jpeg'
        if ext == 'jpg':
            ext = 'jpeg'
        mime = f"image/{ext}"
        with open(image_path, "rb") as image_file:
            encoded = base64.b64encode(image_file.read()).decode('utf-8')
        return f"data:{mime};base64,{encoded}"

    @classmethod
    def correct_ocr(cls, image_path: str, raw_ocr_text: str) -> Dict[str, Any]:
        """
        Vision-capable AI compares the original image with Tesseract OCR output
        and suggests corrections while strictly preserving visible characters.
        """
        provider = cls.get_provider()
        if not provider:
            return {
                'success': False,
                'error_type': 'ai_not_configured',
                'message': 'AI provider is not configured. Add GEMINI_API_KEY to your .env file.',
                'original_ocr_text': raw_ocr_text,
                'suggested_text': raw_ocr_text,
                'changes': [],
                'uncertain_fragments': [],
                'notes': 'AI vision correction unavailable without API key. You can edit the raw OCR text manually.',
                'requires_review': True
            }

        if not os.path.exists(image_path):
            return {
                'success': False,
                'error_type': 'image_not_found',
                'message': f"Image file not found at {image_path}.",
                'original_ocr_text': raw_ocr_text,
                'suggested_text': raw_ocr_text,
                'changes': [],
                'uncertain_fragments': [],
                'notes': 'Image not found. Raw OCR output preserved.',
                'requires_review': True
            }

        system_prompt = (
            "You are an expert Sanskrit epigraphist and Devanagari OCR correction assistant. "
            "Your job is to compare the attached original image with the raw Tesseract OCR output. "
            "Follow these strict principles:\n"
            "1. PRIORITIZE VISUAL EVIDENCE: Only correct characters that are actually visible in the image. "
            "Do NOT alter words just to make the verse more familiar, classical, or grammatically elegant.\n"
            "2. PRESERVE UNICODE: Maintain valid Devanagari characters, matras (vowel signs), viramas (halants), "
            "anusvaras (ं), visargas (ः), and dandas (। / ॥).\n"
            "3. DISTINGUISH CERTAINTY: If an akshara or word in the image is smudged, damaged, or ambiguous, "
            "mark it in 'uncertain_fragments' rather than guessing.\n"
            "4. NEVER INVENT: Never invent missing lines or text that is not visible in the image.\n"
            "5. NO 100% CLAIM: Never claim 100% certainty.\n\n"
            "You MUST respond ONLY with valid JSON conforming to this schema:\n"
            "{\n"
            '  "original_ocr_text": string,\n'
            '  "suggested_text": string,\n'
            '  "changes": [\n'
            '    {"original": string, "suggested": string, "reason": string}\n'
            "  ],\n"
            '  "uncertain_fragments": [string],\n'
            '  "notes": string,\n'
            '  "requires_review": true\n'
            "}"
        )

        user_text = (
            f"Here is the raw Tesseract OCR output extracted from the image:\n\n"
            f"\"\"\"\n{raw_ocr_text}\n\"\"\"\n\n"
            "Compare this OCR text directly with the Sanskrit text visible in the image. "
            "Identify OCR errors (such as confused consonants like व/ब, ध/घ, missed viramas, "
            "or displaced vowel signs) and return the structured JSON correction."
        )

        model_name = getattr(Config, 'GEMINI_MODEL', 'gemini-3.5-flash-lite') if provider == 'gemini' else getattr(Config, 'OPENAI_MODEL', 'gpt-4o-mini')

        try:
            if provider == 'gemini':
                client = cls._get_gemini_client()
                if not client:
                    raise RuntimeError("Gemini client initialization failed")
                img = Image.open(image_path) if PIL_AVAILABLE else None
                contents = [img, user_text] if img else [user_text]
                
                # Execute with automatic high-availability failover
                response, model_name = cls._call_gemini_with_failover(
                    client=client,
                    primary_model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        response_mime_type="application/json",
                        temperature=0.1
                    )
                )
                raw_content = response.text

            elif provider == 'openai':
                client = cls._get_openai_client()
                if not client:
                    raise RuntimeError("OpenAI client initialization failed")
                response = client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": user_text},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": cls._encode_image_b64(image_path),
                                        "detail": "high"
                                    }
                                }
                            ]
                        }
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.1,
                    max_tokens=1500
                )
                raw_content = response.choices[0].message.content

            cleaned_json = cls._clean_json_text(raw_content)
            parsed = json.loads(cleaned_json)

            suggested_text = parsed.get("suggested_text", raw_ocr_text)
            changes = parsed.get("changes", [])
            uncertain_fragments = parsed.get("uncertain_fragments", [])
            notes = parsed.get("notes", "AI vision comparison completed.")
            requires_review = bool(parsed.get("requires_review", True))

            return {
                'success': True,
                'original_ocr_text': raw_ocr_text,
                'suggested_text': suggested_text,
                'changes': changes,
                'uncertain_fragments': uncertain_fragments,
                'notes': notes,
                'requires_review': requires_review,
                'model_used': model_name,
                'provider': 'Google Gemini' if provider == 'gemini' else 'OpenAI'
            }

        except Exception as e:
            err_dict = cls._parse_provider_error(e, 'Google Gemini' if provider == 'gemini' else 'OpenAI', model_name)
            err_dict.update({
                'original_ocr_text': raw_ocr_text,
                'suggested_text': raw_ocr_text,
                'changes': [],
                'uncertain_fragments': [],
                'notes': f"AI vision comparison failed ({err_dict['message']}). Original OCR output has been preserved.",
                'requires_review': True
            })
            return err_dict

    @classmethod
    def analyze_external_verse(cls, sanskrit_text: str) -> Dict[str, Any]:
        """
        Analyzes arbitrary or external Sanskrit text using AI when it does
        not match a pre-existing curated entry in the local library.
        """
        provider = cls.get_provider()
        if not provider:
            return {
                'success': False,
                'error_type': 'ai_not_configured',
                'message': 'AI provider is not configured. Add GEMINI_API_KEY to .env to enable external verse AI analysis.'
            }

        system_prompt = (
            "You are a rigorous scholar of Sanskrit literature, vyakarana (grammar), and Pingala Chandas Shastra. "
            "Analyze the given Sanskrit text honestly and accurately. "
            "Follow these strict rules:\n"
            "1. ZERO FABRICATION: If the text is an unknown or custom passage, do NOT invent a false source or scripture attribution. "
            "If the source cannot be verified with certainty, set 'source_attribution' to 'Source not verified'.\n"
            "2. ACCURATE TRANSLATION: Provide a faithful, dignified English translation. If the text is fragmentary or incomplete, translate only what is present and note the incompleteness.\n"
            "3. EXPLANATION: Provide a lucid, practical explanation of the philosophical or contextual meaning.\n"
            "4. WORD BREAKDOWN: Break down the verse into individual Sanskrit words/compounds. "
            "For each word, provide: 'word' (in Devanagari), 'transliteration' (IAST), 'meaning' (English), and 'grammar_note' (case/vibhakti, lakara, or samasa).\n"
            "5. METER / CHANDAS: Detect the poetic meter (e.g. Anushtubh / Shloka, Upajati, Indravajra, Vasantatilaka, Shardulavikridita, or 'Uncertain / Irregular'). Explain the syllabic reasoning.\n"
            "6. GRAMMAR & LITERARY: Provide notable grammatical observations (sandhi splits, compound analysis, sentence structure) and literary observations (alankara / style) if reliably identifiable.\n"
            "7. UNCERTAINTY: Honestly document any ambiguous words, sandhi variations, or incomplete quarters.\n\n"
            "Respond ONLY with valid JSON conforming to this schema:\n"
            "{\n"
            '  "original_text": string,\n'
            '  "transliteration": string,\n'
            '  "translation": string,\n'
            '  "explanation": string,\n'
            '  "words": [\n'
            '    {"word": string, "transliteration": string, "meaning": string, "grammar_note": string}\n'
            "  ],\n"
            '  "grammatical_observations": string,\n'
            '  "meter_name": string,\n'
            '  "chandas_reasoning": string,\n'
            '  "literary_observations": string,\n'
            '  "source_attribution": string,\n'
            '  "uncertainty_notes": string\n'
            "}"
        )

        user_prompt = (
            f"Analyze this Sanskrit text:\n\n"
            f"\"\"\"\n{sanskrit_text}\n\"\"\"\n\n"
            "Provide full linguistic, grammatical, transliterated, and metric analysis in JSON format."
        )

        model_name = getattr(Config, 'GEMINI_MODEL', 'gemini-3.5-flash-lite') if provider == 'gemini' else getattr(Config, 'OPENAI_MODEL', 'gpt-4o-mini')

        try:
            if provider == 'gemini':
                client = cls._get_gemini_client()
                if not client:
                    raise RuntimeError("Gemini client initialization failed")

                # Execute with automatic high-availability failover
                response, model_name = cls._call_gemini_with_failover(
                    client=client,
                    primary_model=model_name,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        response_mime_type="application/json",
                        temperature=0.2
                    )
                )
                raw_content = response.text

            elif provider == 'openai':
                client = cls._get_openai_client()
                if not client:
                    raise RuntimeError("OpenAI client initialization failed")
                response = client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.2,
                    max_tokens=2000
                )
                raw_content = response.choices[0].message.content

            cleaned_json = cls._clean_json_text(raw_content)
            parsed = json.loads(cleaned_json)

            # Format words list
            formatted_words = []
            for w in parsed.get('words', []):
                if isinstance(w, dict) and w.get('word'):
                    formatted_words.append({
                        'word': str(w.get('word', '')).strip(),
                        'transliteration': str(w.get('transliteration', '')).strip(),
                        'meaning': str(w.get('meaning', '')).strip(),
                        'grammar_note': str(w.get('grammar_note', '')).strip(),
                        'status': 'ai_generated'
                    })

            return {
                'success': True,
                'original_text': parsed.get('original_text', sanskrit_text),
                'transliteration': parsed.get('transliteration', ''),
                'translation': parsed.get('translation', 'No translation could be generated.'),
                'explanation': parsed.get('explanation', ''),
                'words': formatted_words,
                'grammatical_observations': parsed.get('grammatical_observations', ''),
                'meter_name': parsed.get('meter_name', 'Unknown / Irregular'),
                'chandas_reasoning': parsed.get('chandas_reasoning', ''),
                'literary_observations': parsed.get('literary_observations', ''),
                'source_attribution': parsed.get('source_attribution', 'Source not verified'),
                'uncertainty_notes': parsed.get('uncertainty_notes', ''),
                'model_used': model_name,
                'provider': 'Google Gemini' if provider == 'gemini' else 'OpenAI'
            }

        except Exception as e:
            err_dict = cls._parse_provider_error(e, 'Google Gemini' if provider == 'gemini' else 'OpenAI', model_name)
            err_dict['model_used'] = model_name
            return err_dict
