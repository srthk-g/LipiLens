# LipiLens --- Project Specification

**Project name:** LipiLens\
**Subtitle:** Sanskrit Text Recognition, Translation & Poetry Analysis
Platform\
**Project type:** Full-stack web application / college mini-project\
**Primary goal:** Help users digitize Sanskrit text from images or
scans, correct the extracted text, and explore translations, word
meanings, and supported poetic-meter analysis.

------------------------------------------------------------------------

## 1. Instructions to the AI Coding Agent

Build the complete LipiLens application from scratch in the current
workspace. Do not stop after producing a plan, mockup, or partial code
snippets. Create all required files, install or document dependencies as
appropriate, run the application and available tests, diagnose errors,
and fix them.

Before editing, inspect the current workspace. Preserve useful existing
work if present, but if it is empty, create the project structure below.
Make sensible implementation decisions without asking the user to
approve every step. Prioritize a coherent, runnable MVP over unnecessary
complexity.

If a feature cannot be implemented reliably, provide a clearly labeled
partial result and explain the limitation in the UI or README. Never
fabricate OCR confidence, translations, linguistic certainty, source
references, or successful test results.

## 2. Project Overview

LipiLens is a web application for learning from and digitally preserving
Sanskrit text. A user can upload a photograph or scan containing
Sanskrit in Devanagari script. The application extracts text using OCR,
lets the user review and correct recognition errors, and then presents
supported analysis.

The main workflow is:

1.  Upload an image containing Sanskrit text.
2.  Validate the file and preview the image.
3.  Run OCR to extract Devanagari text.
4.  Show the extracted text in an editable text area.
5.  Let the user correct OCR mistakes.
6.  Analyze the corrected text.
7.  Display available translation, word-level meanings, source details,
    and Chandas results where supported.
8.  Save or export the text and results.

Users must also be able to paste or type Sanskrit text directly, without
uploading an image.

## 3. Problem Statement

Sanskrit literature preserved in manuscripts, books, and scanned
documents can be difficult to digitize, translate, and analyze. Manual
transcription is time-consuming, OCR can misrecognize Devanagari
characters, and linguistic resources are often spread across separate
sources. This limits the accessibility and digital preservation of
Sanskrit literature.

## 4. Proposed Solution

Develop LipiLens, a web application that uses OCR to extract Sanskrit
text from uploaded images or scans and provides an editable
transcription workflow, English translation where reliable data is
available, word-by-word meanings, and poetic-meter analysis for
supported verses. The platform will include a searchable verse library,
interactive syllable visualization, learning quizzes, and export
options. It will clearly distinguish verified stored information from
automated or uncertain analysis.

## 5. Target Users

-   Students learning Sanskrit or Indian Knowledge Systems.
-   Teachers and researchers exploring Sanskrit verses.
-   People digitizing printed Sanskrit materials.
-   Users who want to understand the structure and meaning of known
    Sanskrit verses.

The MVP should focus on printed or clearly photographed Devanagari text.
It must not claim reliable recognition of every historical manuscript,
handwritten page, or damaged scan.

## 6. Technology Stack

Use this stack unless a concrete compatibility issue requires a
documented alternative:

-   **Frontend:** HTML5, CSS3, Bootstrap 5, vanilla JavaScript.
-   **Backend:** Python 3.11+ and Flask.
-   **Database:** SQLite.
-   **OCR:** Tesseract OCR through `pytesseract`, using the installed
    `hin` language model as a starting point for Devanagari. Check for
    `san` language data if available, but do not assume it is installed.
-   **Image processing:** Pillow; optionally OpenCV only if needed.
-   **Charts/visuals:** CSS and vanilla JavaScript; avoid large
    dependencies unless useful.
-   **Testing:** pytest and Flask test client.
-   **Version control:** Git-ready `.gitignore`.

Do not require paid APIs, API keys, cloud services, or an internet
connection for the core app to run locally. Google Fonts may be used as
a progressive enhancement, but provide a sensible system-font fallback.

### OCR setup and graceful fallback

Tesseract is a system executable, not just a Python package. The README
must explain how to install Tesseract and its language data on Windows,
macOS, and Ubuntu/Debian. The application must check whether the
executable and requested language data are available.

If OCR is unavailable, the rest of the application must still run. Show
a helpful setup message and keep manual paste/type analysis available.
Do not crash the entire app because Tesseract is missing.

## 7. Main Features and Requirements

### 7.1 Homepage

Create a polished, responsive landing page with:

-   LipiLens logo/wordmark.
-   Navigation: Home, Analyze Text, Verse Library, About.
-   Hero headline explaining the app in plain language.
-   Primary CTA: "Upload Sanskrit Text".
-   Secondary CTA: "Explore Verse Library".
-   A short three-step explanation: Upload → Review → Understand.
-   Feature cards for OCR, translation, word meanings, and Chandas.
-   A few featured verses.
-   Footer with project description, technology note, and limitations.

### 7.2 Image and Scan Upload

Support JPG, JPEG, PNG, and WebP images. PDF upload is optional and must
only be implemented if it can be done reliably without making setup
difficult.

Requirements:

-   Drag-and-drop area and browse button.
-   Display image preview before OCR.
-   Validate extension, MIME/content where practical, and maximum file
    size (default 10 MB).
-   Use secure random filenames and never trust user-supplied paths.
-   Store uploads in a controlled upload directory; do not execute or
    render uploaded files as HTML.
-   Handle empty, corrupt, unsupported, or oversized uploads with clear
    errors.
-   Provide a button to run OCR.
-   Show a progress/loading state during processing.
-   Preserve the uploaded image and OCR text only as needed for the
    current session or saved record.
-   Add a way to clear/reset the current upload.

### 7.3 OCR Extraction

-   Use `pytesseract` and Pillow to preprocess the image with grayscale
    conversion and optional contrast/threshold adjustments.
-   Run OCR with Devanagari/Hindi language data when available.
-   If multiple OCR languages are configured, allow configuration
    through environment variables.
-   Preserve Devanagari Unicode characters.
-   Display the OCR result in an editable text area.
-   Allow the user to copy, clear, and re-run OCR after changing the
    image.
-   If OCR returns no text, explain possible reasons and offer manual
    entry.
-   If OCR language data is missing, show exact installation guidance
    instead of a Python traceback.
-   Treat OCR output as a draft, not authoritative text. Do not invent a
    numeric confidence score unless a meaningful confidence calculation
    is implemented and documented.

### 7.4 Manual Text Input and Correction

Provide a dedicated "Type or paste Sanskrit" route or tab. Users can:

-   Paste or type Devanagari Sanskrit.
-   Edit OCR output before analysis.
-   Analyze text without uploading an image.
-   Clear the text.
-   See validation messages for empty or excessively long input.
-   Use an example verse to try the app immediately.

Set a sensible input limit, such as 10,000 characters, and document it.

### 7.5 Analysis Results

The results page should show:

1.  Corrected Sanskrit text.
2.  Source/reference when known.
3.  English translation if a verified translation is available in the
    local database.
4.  A simple explanation where a reviewed explanation is available.
5.  Word-by-word breakdown for supported text.
6.  Chandas/meter analysis when supported and validated.
7.  Literary observations only when curated or reliably detected.
8.  A clear analysis status such as "Curated entry", "Rule-based
    result", "Partial analysis", or "Unable to determine reliably".

Do not silently attach the translation of a similar verse to arbitrary
input. If the exact verse is not in the curated database, state that no
verified translation is available. It is acceptable to offer
dictionary-based partial meanings, clearly labeled as such.

### 7.6 Verse Library

Include a searchable library of at least 20 curated verse records if
reliable content can be assembled. It is better to include fewer
verified records than many invented or poorly sourced ones.

Each record should support:

-   Sanskrit text.
-   Normalized/search text where helpful.
-   Source title and chapter/verse reference.
-   Author/tradition when known; otherwise leave unknown.
-   English translation.
-   Simple explanation.
-   Meter, if verified.
-   Source/attribution note.
-   Optional topic/category.
-   Word-level breakdown and quiz questions where available.

Seed the database idempotently: restarting the app must not create
duplicate records. Use well-known public-domain texts and reliable,
attributable references. Record the source/translator for each
translation when known. Do not copy copyrighted translations in bulk
without permission. Where licensing or verification is uncertain, use a
project-authored paraphrase and label it accordingly.

Provide search and filters by source, topic, and meter where data is
available. A user should be able to open a verse and view its analysis.

### 7.7 Word-by-Word Analysis

Implement a curated word dictionary and verse-specific breakdowns for
supported library entries.

For each word, display:

-   Sanskrit form as it appears.
-   Meaning.
-   Grammatical note if reviewed.
-   Optional root or morphological note if supported.
-   Whether the meaning is curated or a best-effort dictionary lookup.

Important linguistic constraints:

-   Sanskrit sandhi can merge words and alter their surface forms.
-   Splitting a verse on spaces is not sufficient for correct Sanskrit
    segmentation.
-   Do not claim complete grammatical parsing unless implemented and
    tested.
-   For known verses, prefer curated word-by-word segmentation.
-   For arbitrary input, use a conservative tokenizer and report unknown
    words rather than inventing meanings.

### 7.8 Chandas Analyzer

Implement a conservative, testable rule-based analyzer for a limited
initial scope. Start with the common Anushtubh/Shloka structure and
expand only if the implementation can be validated.

The analyzer should:

-   Normalize punctuation and whitespace.
-   Preserve Sanskrit Unicode.
-   Identify vowel nuclei and approximate syllabic units using
    documented rules.
-   Classify Laghu/Guru using applicable Sanskrit prosody rules,
    including long vowels and relevant syllable-closing conditions.
-   Support explicit pada boundaries when known, and avoid pretending
    arbitrary line breaks are authoritative.
-   Count syllables per pada.
-   Compare the pattern with supported meter rules.
-   Return a structured result containing meter name, counts, syllable
    pattern, explanation, and confidence/status category.
-   Return "Unable to determine reliably" when the input is outside
    supported rules or segmentation is uncertain.
-   Never declare a meter solely because the text resembles a known
    verse.
-   Keep the algorithm separate from Flask route code.

Use unit tests with manually verified sample verses and edge cases.
Clearly document that Sanskrit prosody can involve rules and exceptions
beyond a simple syllable-count heuristic.

### 7.9 Interactive Syllable Visualizer

-   Display syllables in readable Devanagari.
-   Visually distinguish Laghu and Guru using accessible colors and text
    labels/icons; do not rely on color alone.
-   Clicking a syllable should show its classification and the rule
    applied.
-   Display the pada grouping and syllable count.
-   Show a legend.
-   If analysis is partial, visibly label the visualization as partial.
-   Make the visualizer responsive and keyboard accessible.

### 7.10 Literary Observations

For curated verses, display reviewed notes such as symbolism,
repetition, or contextual interpretation. Clearly label these as
interpretive notes rather than objective machine detection.

For custom text, only show a literary feature when a documented rule
detects it reliably. Otherwise, say that automated literary analysis is
not available for this input.

### 7.11 Quizzes and Learning

Include a small set of curated multiple-choice questions about:

-   Word meanings.
-   Meaning of a verse.
-   Identification of Laghu/Guru.
-   Meter recognition for supported examples.

Show immediate feedback and a short explanation. Do not reveal the
correct answer before the user answers. Include a score/result summary.
Quizzes can work without accounts.

### 7.12 Bookmarks and Saved Results

For the MVP, bookmarks can use browser local storage, or server-side
sessions if appropriate. Do not require account creation unless it is
genuinely needed.

Allow users to:

-   Bookmark library verses.
-   View saved verses.
-   Remove bookmarks.
-   Export analyzed text and results as a downloadable plain-text or
    JSON file.

If persistent user accounts are added, implement password hashing and
secure session settings. Never store plaintext passwords. Accounts are
optional, not a blocker for the MVP.

## 8. UI/UX Direction

The app should feel like a modern learning and research tool inspired by
Indian manuscripts---not a cluttered or overly decorative religious
website.

Visual direction:

-   Warm ivory/cream background.
-   Deep indigo/navy for headings and navigation.
-   Muted antique gold for accents.
-   White cards with subtle borders and shadows.
-   Generous spacing and clear typography.
-   Devanagari-compatible font with fallbacks.
-   Responsive layout for desktop, tablet, and mobile.
-   Clear hover/focus states, readable contrast, accessible labels, and
    keyboard navigation.
-   Use consistent button styles and iconography.
-   Provide empty, loading, success, and error states.
-   Avoid fake progress bars or success messages.
-   Do not use emoji as the primary interface icons.

Suggested pages:

-   `/` --- Home.
-   `/analyze` --- Upload image or enter text.
-   `/library` --- Searchable verse library.
-   `/verse/<id>` --- Curated verse detail and analysis.
-   `/quiz` --- Learning quiz.
-   `/about` --- Project details and limitations.

Routes may be adjusted if a simpler coherent architecture is better.

## 9. Suggested Project Structure

Use a maintainable but beginner-friendly structure such as:

``` text
LipiLens/
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── PROJECT.md
├── .gitignore
├── schema.sql
├── instance/
│   └── .gitkeep
├── uploads/
│   └── .gitkeep
├── data/
│   ├── seed_data.py
│   └── sample_verses.json
├── services/
│   ├── __init__.py
│   ├── ocr_service.py
│   ├── text_processor.py
│   ├── dictionary_service.py
│   ├── chandas_analyzer.py
│   └── analysis_service.py
├── repositories/
│   ├── __init__.py
│   └── verse_repository.py
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── analyze.html
│   ├── analysis_result.html
│   ├── library.html
│   ├── verse_detail.html
│   ├── quiz.html
│   ├── about.html
│   └── errors/
│       ├── 404.html
│       └── 500.html
├── static/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   ├── main.js
│   │   ├── upload.js
│   │   ├── visualizer.js
│   │   └── quiz.js
│   └── images/
└── tests/
    ├── test_routes.py
    ├── test_ocr_service.py
    ├── test_chandas_analyzer.py
    └── test_database.py
```

This structure is a guide, not a reason to overengineer. If a simpler
structure is more reliable, use it and document the decision.

## 10. Database Design

Create tables suitable for the implemented features. Suggested tables:

### `verses`

-   `id` primary key.
-   `text_sanskrit`.
-   `normalized_text`.
-   `source_title`.
-   `reference`.
-   `translation`.
-   `translation_source`.
-   `explanation`.
-   `meter`.
-   `meter_status`.
-   `topic`.
-   `created_at`.

### `word_entries`

-   `id` primary key.
-   `verse_id` nullable foreign key.
-   `word`.
-   `normalized_word`.
-   `meaning`.
-   `grammar_note`.
-   `source_note`.
-   `status` (curated/partial).

### `quiz_questions`

-   `id` primary key.
-   `verse_id` nullable foreign key.
-   `question`.
-   `options_json`.
-   `correct_option`.
-   `explanation`.
-   `topic`.

If saved analyses are stored server-side, add an `analyses` table with
extracted text, corrected text, upload filename/reference, result JSON,
and timestamp. Avoid storing unnecessary personal data. Configure SQLite
foreign keys and use parameterized queries.

## 11. Application Architecture

Keep clear boundaries:

-   **Flask routes:** Validate requests, call services, render pages or
    return JSON.
-   **OCR service:** Image validation, preprocessing, Tesseract
    invocation, error handling.
-   **Text processor:** Unicode normalization and conservative
    tokenization.
-   **Dictionary service:** Curated word lookups and unknown-word
    handling.
-   **Chandas analyzer:** Meter rules and syllable classification.
-   **Analysis service:** Combines library matching, word lookup, and
    meter analysis.
-   **Repository/database layer:** Parameterized database access and
    initialization.
-   **Frontend JavaScript:** Upload preview, asynchronous requests,
    visualizer interactions, and quizzes.

Use JSON for asynchronous OCR/analysis endpoints where useful. Return
structured errors and appropriate HTTP status codes. Never put all logic
into one enormous `app.py`.

## 12. Security and Reliability

-   Restrict allowed upload extensions and maximum size.
-   Generate secure server-side filenames.
-   Never concatenate user input into SQL.
-   Escape user-provided text in HTML templates.
-   Do not accept arbitrary filesystem paths from users.
-   Do not expose tracebacks or secrets in production responses.
-   Use a configurable Flask secret key; provide a development fallback
    only for local development and document that it must be changed for
    deployment.
-   Add CSRF protection for state-changing forms if feasible.
-   Configure secure cookie flags appropriately for deployment.
-   Ensure missing Tesseract or language data does not crash unrelated
    features.
-   Delete temporary files when no longer needed, or document the
    retention policy.
-   Keep the SQLite database, uploads, environment files, and virtual
    environment out of Git.

## 13. Testing Requirements

Write and run tests for at least:

1.  Homepage returns HTTP 200.
2.  Library page returns HTTP 200.
3.  Database initializes successfully.
4.  Seeding can run twice without duplicate records.
5.  Known verse lookup returns the correct stored entry.
6.  Empty input is rejected with a clear message.
7.  Unicode Devanagari text survives request processing.
8.  Unsupported file types are rejected.
9.  Oversized uploads are rejected.
10. OCR service handles missing Tesseract gracefully.
11. OCR service handles an image with no recognized text.
12. Chandas analyzer returns a documented result for verified test
    examples.
13. Chandas analyzer reports uncertainty for unsupported input.
14. Quiz answer checking works.
15. Export output contains the expected text.

If Tesseract is not available in the environment, tests should mock the
OCR subprocess or service. Do not mark an OCR integration test as passed
unless it actually ran. Clearly separate mocked tests from real OCR
tests.

## 14. Acceptance Criteria

The project is complete when:

-   The app starts locally using documented commands.
-   A user can open the homepage and navigate to all main pages.
-   A user can type/paste Sanskrit text and receive an analysis
    response.
-   A user can upload a valid image, preview it, and run OCR when
    Tesseract is installed.
-   The extracted text is editable before analysis.
-   Known verses display sourced translations and curated word meanings.
-   Unsupported words and uncertain meter analysis are clearly
    identified.
-   The verse library supports search and detail pages.
-   The quiz is functional.
-   The UI works at common desktop and mobile widths.
-   Database initialization and seed scripts are repeatable.
-   Automated tests run and their results are reported honestly.
-   README setup instructions are sufficient for a beginner to run the
    app on Windows.
-   No primary navigation items or main buttons are dead.

## 15. README Requirements

Create a beginner-friendly README containing:

-   Project overview and features.
-   Screenshots section (placeholders only if screenshots have not yet
    been captured).
-   Prerequisites.
-   Python virtual environment setup on Windows PowerShell, macOS, and
    Linux.
-   Dependency installation.
-   Tesseract installation instructions for Windows, macOS, and Linux.
-   How to verify that Tesseract and the required language data are
    available.
-   How to initialize and seed SQLite.
-   How to run the Flask app.
-   Local URL, usually `http://127.0.0.1:5000`.
-   How to run tests.
-   Common troubleshooting for OCR and Unicode issues.
-   Known limitations, especially OCR quality, Sanskrit sandhi,
    translation coverage, and prosody rules.
-   Attribution and licensing notes for text, translations, images,
    fonts, and other datasets.

## 16. Implementation Order for the Agent

Work through these steps autonomously in one overall build task:

1.  Inspect the workspace and report briefly what exists.
2.  Create the project structure and dependency list.
3.  Implement SQLite schema, initialization, and idempotent seed data.
4.  Implement Flask routes and templates.
5.  Build the responsive visual design.
6.  Implement image upload, preview, validation, OCR service, and
    graceful fallback.
7.  Implement editable transcription and manual text input.
8.  Implement library lookup and curated word analysis.
9.  Implement conservative Chandas analysis and tests.
10. Implement the visualizer, quizzes, bookmarks, and export.
11. Write README and configuration.
12. Run tests, fix failures, and start the app if the environment
    permits.
13. Verify main routes and core interactions.
14. Report exactly what works, which tests ran, what requires local
    setup, and any limitations.

Do not stop after any intermediate step. Continue until the full
feasible MVP is implemented.

## 17. Final Response Expected from the Coding Agent

When implementation is finished, provide:

-   A concise summary of what was built.
-   The exact commands to create/activate a virtual environment, install
    dependencies, and run the app on Windows.
-   Instructions to install and verify Tesseract.
-   The local URL.
-   Test results, distinguishing passed tests from tests not run.
-   Known limitations.
-   Any remaining manual setup steps.

**Final priority:** Deliver a complete, visually polished, honest,
runnable MVP. Reliable image-to-text workflow and clear correction of
OCR output are more important than pretending to provide perfect
Sanskrit translation or universal poetic analysis.
