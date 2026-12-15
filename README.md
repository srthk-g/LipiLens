# LipiLens (लिपिलेंस)
### Sanskrit Text Recognition, Translation & Poetry Analysis Platform

LipiLens is an educational and digital preservation web platform designed to help students, researchers, and enthusiasts of Indian Knowledge Systems digitize printed Sanskrit text, review optical character recognition (OCR) drafts, explore verified translations and word-by-word meanings, and visualize classical poetic meter (Chandas).

---

## Key Features

1. **Devanagari OCR with Vision-AI Comparison**:
   - Upload photographs or scanned images of Sanskrit text (JPG, PNG, WebP).
   - Local preprocessing pipeline utilizing Pillow for grayscale conversion, contrast optimization, and sharpening.
   - Initial Devanagari OCR extracted using Tesseract (`hin` / `san` language packs).
   - **AI-Assisted OCR Correction**: Vision-capable AI compares the original image directly with the raw OCR output, suggesting corrections for easily confused Devanagari ligatures without altering raw output silently.
   - Displays raw OCR text and suggested transcription side-by-side with a detailed list of proposed changes and uncertain fragments.
   - Graceful fallback: If Tesseract or AI is not configured, raw manual editing remains fully functional with clear setup guidance.

2. **Editable Transcription & External Verse Analysis**:
   - Both raw OCR output and AI suggestions remain available during review. Users can choose "Use Suggested Text", "Keep Original OCR", or fine-tune characters manually before confirming.
   - **Arbitrary / External Verse Support**: Paste or type any Sanskrit verse—even if it is not present in the curated database. An AI backend generates faithful English translation, transliteration, word-by-word analysis, grammatical notes, and meter reasoning, while local prosody rules calculate syllable-level metrics.
   - Users can optionally save external verses directly into their library.

3. **Curated Classical Verse Library**:
   - Over 20 verified public-domain verses from the *Bhagavad Gita*, *Isha Upanishad*, *Hitopadesha*, *Panchatantra*, *Chanakya Niti*, *Bhartrihari Shatakas*, and *Kalidasa's Raghuvamsha*.
   - Filter and search by keywords, source, topic, or poetic meter.
   - Individual verse detail pages with complete linguistic breakdowns.

4. **Sourced Translations & Word Breakdowns**:
   - Zero hallucination policy: Only verified library verses display sourced translations and curated word breakdowns.
   - For custom or unindexed verses, a conservative tokenizer provides dictionary lookups for recognized words and clearly labels unrecorded words without fabricating meanings.

5. **Rule-Based Chandas (Meter) Analyzer**:
   - Implements Pingala's classical prosodic rules for syllabic weight (Laghu/Guru):
     - Short vowels (ह्रस्व) $\rightarrow$ Laghu (`˘`)
     - Long vowels (दीर्घ) $\rightarrow$ Guru (`¯`)
     - Short vowels followed by Anusvara (ं), Visarga (ः), or conjunct consonants (संयोगपर) $\rightarrow$ Guru (`¯`)
     - Consonant codas and padanta conditions $\rightarrow$ Guru (`¯`)
   - Strict metric verification for Anushtubh / Shloka (8-8-8-8 = 32 syllables) verifying classical Pathya cadence (5th Laghu, 6th Guru, 7th Laghu in even quarters).
   - Reports "Partial analysis" or "Unable to determine reliably" for irregular inputs.

6. **Interactive Syllable Visualizer**:
   - Displays each verse quarter (pada) with clickable, accessible Devanagari syllable badges.
   - Color and shape distinguish Laghu and Guru.
   - Clicking any syllable opens a modal explaining the exact prosodic rule applied.

7. **Sanskrit Knowledge & Prosody Quiz**:
   - Multiple-choice questions assessing vocabulary, verse comprehension, Laghu/Guru classification, and meter recognition.
   - Immediate answer verification and explanations.

8. **Bookmarks & Export Options**:
   - Client-side verse bookmarking via `localStorage`.
   - Export analysis results to Plain Text (`.txt`) or structured JSON (`.json`).

---

## Technology Stack

- **Backend**: Python 3.11+ / 3.14+, Flask
- **Database**: SQLite (with foreign key enforcement and indexed search)
- **OCR Engine**: Tesseract OCR via `pytesseract`
- **Image Processing**: Pillow (PIL)
- **Frontend**: HTML5, CSS3, Bootstrap 5, Vanilla JavaScript (no heavy frontend frameworks)
- **Testing**: `pytest` and Flask test client

---

## Prerequisites

- **Python 3.11+** installed and available on your system path.
- **Git** (optional, for cloning).
- **Tesseract OCR** (optional for manual text analysis, required for image-to-text OCR).

---

## Installation & Setup

### 1. Clone or Open Workspace
Open your terminal or PowerShell in the `LipiLens` directory:
```powershell
cd LipiLens
```

### 2. Set Up a Python Virtual Environment

#### On Windows (PowerShell):
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(If script execution is restricted on Windows PowerShell, run: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`)*

#### On macOS / Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Python Dependencies
```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

---

## Tesseract OCR Setup & Verification

LipiLens uses the open-source Tesseract OCR engine. If Tesseract is not installed, manual text entry and library exploration remain fully operational. To enable image OCR:

### Windows:
1. Download the Windows installer from UB-Mannheim:
   [https://github.com/UB-Mannheim/tesseract/wiki](https://github.com/UB-Mannheim/tesseract/wiki)
2. Run the installer. On the **"Choose Components"** step:
   - Expand **"Additional script data (download)"** $\rightarrow$ Check **"Devanagari script"**.
   - Expand **"Additional language data (download)"** $\rightarrow$ Check **"Hindi (hin)"** and **"Sanskrit (san)"**.
3. Default installation directory:
   `C:\Program Files\Tesseract-OCR\tesseract.exe`
4. Add `C:\Program Files\Tesseract-OCR` to your Windows `PATH`, or set the environment variable:
   ```powershell
   $env:TESSERACT_CMD = "C:\Program Files\Tesseract-OCR\tesseract.exe"
   ```

### Ubuntu / Debian:
```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr tesseract-ocr-hin tesseract-ocr-san
```

### macOS (Homebrew):
```bash
brew install tesseract
brew install tesseract-lang
```

### Verifying Tesseract:
Run the following in your terminal:
```bash
tesseract --version
tesseract --list-langs
```
Ensure that `hin` and/or `san` appear in the language list.

---

## AI Vision & Language Provider Configuration (Google Gemini Free Tier / OpenAI)

LipiLens natively supports **Google Gemini (Recommended & Free Tier available)** as well as **OpenAI** for automated image-aware OCR comparison and rich external verse analysis.

### Option 1: Google Gemini (Recommended & Free Tier)
1. Generate a free API key at [Google AI Studio](https://aistudio.google.com/).
2. Create or open the `.env` file in the LipiLens project root:
   ```bash
   # .env
   GEMINI_API_KEY=your_gemini_api_key_here
   GEMINI_MODEL=gemini-3.5-flash
   ```
   Or set directly in PowerShell:
   ```powershell
   $env:GEMINI_API_KEY = "your_gemini_api_key_here"
   ```

### Option 2: OpenAI (Alternative)
If you prefer OpenAI, set `OPENAI_API_KEY` in `.env` or in PowerShell:
```powershell
$env:OPENAI_API_KEY = "sk-your-api-key"
$env:OPENAI_MODEL = "gpt-4o-mini"
```

*Note: If no API key is set, LipiLens operates smoothly in local rule-based mode using Tesseract OCR, the local verse repository, and Pingala prosody rules without crashing.*

---

## Database Initialization & Seeding

The database auto-initializes and seeds on first app startup. You can also seed or re-seed idempotently at any time:
```powershell
$env:PYTHONUTF8=1
python data/seed_data.py
```
This initializes `instance/lipilens.db` and populates 22 curated classical verses, complete word-by-word records, and quiz questions without duplicate insertions.

---

## Running the Application

Start the Flask development server:
```powershell
$env:PYTHONUTF8=1
python app.py
```

The application will be accessible at:
```
http://127.0.0.1:5000
```

---

## Running the Test Suite

Execute all automated unit and integration tests using `pytest`:
```powershell
$env:PYTHONUTF8=1
python -m pytest -v
```

All 39 automated tests verify:
- HTTP 200 responses on all primary routes (`/`, `/library`, `/quiz`, `/about`, `/analyze`)
- Vision AI OCR correction and uncertain fragment extraction (Google Gemini / OpenAI)
- External verse analysis with grammar, transliteration, and meter detection
- SQLite database initialization and idempotent re-seeding
- Curated verse lookups and dictionary token resolution
- Syllable segmentation and Pingala prosody rules (Laghu/Guru weight, Anushtubh validation)
- Graceful error handling for missing Tesseract engine
- Image validation (rejecting corrupt files, unsupported formats, and oversized uploads)
- Unicode Devanagari persistence through the HTTP pipeline
- Quiz scoring and explanation feedback
- Text and JSON export generation
- 404 handler for missing routes and invalid verse IDs

---

## Troubleshooting & Known Limitations

1. **Windows PowerShell Unicode Output**:
   - If Python outputs `UnicodeEncodeError: 'charmap'` when printing Devanagari in PowerShell, set `$env:PYTHONUTF8=1` in your session.
2. **OCR Image Quality**:
   - Handwritten text, curved book bindings, or low-resolution scans may result in OCR errors (such as missed viramas or confused similar characters like व/ब or ध/घ). Use the **Step 2: Review & Edit** text area to correct characters before running linguistic analysis.
3. **Sanskrit Sandhi & Compound Words**:
   - Sanskrit compounds (samasa) merge word boundaries without spaces. While verified library verses provide expert human segmentation, arbitrary custom text is split conservatively; unrecognized compounds are labeled as unrecorded rather than guessing false meanings.
4. **Meter Detection Scope**:
   - The prosody analyzer strictly validates classical Anushtubh (Shloka) and calculates general syllable weight. If a verse has irregular meter or non-standard pada boundaries, the analyzer reports "Partial analysis" or "Unable to determine reliably".

---

## Attributions & Licensing

- **Verses & Concepts**: Classical public-domain Sanskrit literature (*Bhagavad Gita*, *Upanishads*, *Hitopadesha*, *Panchatantra*, *Chanakya Niti*, *Pingala's Chandas Shastra*).
- **Translations**: Traditional public-domain translations (Swami Swarupananda, 1909) and project-authored scholarly paraphrases.
- **License**: MIT License. Open-source educational project.

## Demo Login

LipiLens currently has **no username/password login requirement** and does not ship with demo user accounts. Open `http://127.0.0.1:5000` after starting the Flask application to explore the verse library, OCR workflow, Sanskrit analysis and quiz.

- No demo email or password is required.
- AI-powered features require your own privately configured `GEMINI_API_KEY` or `OPENAI_API_KEY`.
- Never commit API keys or add them to this README.
