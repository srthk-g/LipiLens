# LipiLens — Incremental Upgrade Specification
## AI-Assisted Sanskrit OCR Correction and External Verse Analysis

**Important context:** LipiLens has already been implemented using the original `project.md`. This document specifies an incremental upgrade to the existing codebase. It is NOT a request to rebuild the application.

The existing project uses Python, Flask, SQLite, HTML/CSS/Bootstrap, JavaScript, and Tesseract OCR. Preserve the current architecture, visual style, database, and working features unless a small, justified change is required.

## 1. Objective

Improve LipiLens in two ways:

1. For uploaded Sanskrit images, retain Tesseract as the initial OCR engine, then use a vision-capable AI model to compare the original image with the OCR text and suggest corrections.
2. Allow users to analyze arbitrary Sanskrit text pasted or typed into the app, even when the verse is not present in the predefined library.

The final analysis for an external verse should use the same results layout and sections as the existing library verse page.

## 2. Mandatory implementation rules

- Inspect the existing codebase and original `project.md` before editing.
- Identify existing OCR, AI, analysis, library, and results-page implementations.
- Reuse working code and UI components. Extend existing routes/services when practical.
- Do not create a second app, duplicate the results page, or replace the current design.
- Do not remove or break the existing verse library, quizzes, bookmarks, history, login, or other working features.
- Do not change the database schema unless needed. If a schema change is necessary, implement a safe migration that preserves existing data.
- Do not stop after writing a plan. Implement the changes, run available tests, and report what was actually tested.
- Never promise perfect OCR or perfect Sanskrit analysis.

## 3. Updated user workflows

### A. Image upload workflow

1. User uploads an image containing Sanskrit text.
2. Validate the upload and run the existing Tesseract OCR.
3. Send the original image and OCR result to a vision-capable AI model for comparison.
4. The AI returns a suggested transcription, possible corrections, and uncertainty notes.
5. Show the original OCR output and suggested transcription in a review interface.
6. Highlight changed or uncertain words/characters where feasible.
7. Let the user accept the suggestion, edit it manually, or keep the original OCR output.
8. Only after the user confirms the text, allow them to run Sanskrit analysis.
9. Render the analysis using the same components and visual style as the existing library results page.

The original image and raw OCR result must remain available during review. Never silently replace the OCR result with the AI's suggestion.

### B. Pasted or manually entered Sanskrit workflow

1. User pastes or types Sanskrit into an editable text area.
2. User selects **Analyze**.
3. Send the text directly to the existing or newly implemented AI analysis backend. Do not require a library match.
4. Render the results using the existing library-style results layout.
5. Preserve the user's original text and clearly distinguish it from any optional normalized text or suggested correction.

Do not force pasted text through OCR.

### C. Existing library workflow

Existing library verses must continue to work. Prefer curated and verified library data for known entries. External text must be analyzable even when it has no database record. If practical, let the user save an external analysis to their library, but saving must not be required for analysis.

## 4. AI-assisted OCR correction

### Inputs to the correction model

Provide the vision-capable model with:
- The original uploaded image.
- The raw Tesseract OCR output.
- An instruction to compare the visible characters with the OCR output and use Sanskrit context only as supporting evidence.

Use an official, supported SDK and a model that actually supports image/vision input. Make the provider and model configurable through environment variables. Do not assume every text model accepts images.

### Required correction response

Use a predictable, validated JSON structure. Adapt field names to the existing project where practical. The response should include:

- `original_ocr_text`: exact Tesseract output.
- `suggested_text`: the model's proposed transcription.
- `changes`: a list of proposed changes, each with the original fragment, suggested fragment, and brief reason.
- `uncertain_fragments`: list of words/characters that cannot be read confidently.
- `notes`: concise explanation of important limitations.
- `requires_review`: boolean, normally true for AI-suggested corrections.

If structured output is supported by the selected model, use it. Validate the response on the server before sending it to the frontend. If parsing or validation fails, preserve the OCR result and show a useful error; do not lose the user's text.

### Correction principles

The model must:
- Prioritize what is visually present in the image over what would make the verse more familiar or grammatically elegant.
- Preserve Devanagari Unicode, vowel marks, conjunct consonants, punctuation, and line breaks when possible.
- Avoid replacing unusual or unfamiliar Sanskrit words merely because a more common word fits the context.
- Never invent missing text or complete a partial verse without clearly marking it as a guess.
- Distinguish visually supported corrections from context-based suggestions.
- Mark unreadable or ambiguous fragments as uncertain instead of confidently guessing.
- Never claim 100% accuracy or present model confidence as a calibrated probability.

The interface must let users keep the raw OCR result. A user should be able to edit the suggested text before confirming it.

## 5. Sanskrit analysis for arbitrary text

Reuse and improve any AI analysis service that already exists. Avoid creating duplicate AI clients or duplicate analysis routes.

The analysis backend should accept arbitrary Sanskrit input, not just library IDs, and return a stable response structure with these sections where supported:

1. Original Sanskrit text.
2. Transliteration.
3. English translation.
4. Simple explanation of the overall meaning.
5. Word-by-word meanings.
6. Grammatical observations where reliably identifiable.
7. Chandas/meter analysis when the text supports it, including syllable breakdown and reasoning where practical.
8. Literary observations when relevant.
9. Source/attribution only when supported; otherwise use “Source not verified.”
10. Uncertainty and verification notes.

Rules:
- Do not fabricate a translation, word meaning, grammar rule, meter, or source attribution to fill a field.
- Do not assume every Sanskrit passage is a complete verse or follows a known meter.
- If a section cannot be analyzed reliably, return an explicit unavailable/uncertain state.
- Clearly distinguish verified library information from AI-generated analysis.
- Preserve the exact user-submitted text separately from any normalization.
- Handle malformed or incomplete AI responses gracefully.

Use the project's existing analysis response format if it is already suitable. Otherwise, define and validate a JSON schema so the frontend can render results consistently.

## 6. Backend integration

Inspect current routes first and extend them rather than duplicating them. Use route names that fit the existing app; suggested responsibilities are:

- Existing image/OCR route: upload validation and Tesseract extraction.
- OCR correction endpoint/service: accepts an uploaded image and OCR text, then returns correction suggestions.
- Existing or new text analysis endpoint: accepts arbitrary Sanskrit text and returns structured analysis.
- Optional save-analysis route: saves an external analysis only when the user explicitly requests it.

The frontend must never call the AI provider directly. All AI requests must go through Flask.

### Configuration

If using the OpenAI API, read configuration from environment variables such as:

- `OPENAI_API_KEY`
- `OPENAI_MODEL` — a model that supports the required text and image input features.

Use the provider's official SDK and current supported request format. Do not hard-code model names throughout the codebase. Never place real secrets in source control, frontend code, logs, or documentation. Add placeholder-only values to `.env.example` if needed.

If the project already uses another AI provider, inspect whether it supports image input and structured responses before deciding whether to retain or change it. Avoid unnecessary provider changes.

## 7. Frontend and design requirements

Keep the current LipiLens visual style and reuse existing templates/components.

For image uploads, provide:
- Upload control and existing preview, if available.
- Raw OCR output.
- Suggested corrected transcription in an editable field.
- A clear way to review changes and uncertain fragments.
- Actions such as **Use Suggested Text**, **Keep Original OCR**, **Edit Text**, and **Analyze Confirmed Text**.
- Loading indicators and useful error messages.

For pasted/manual input, provide:
- An editable Sanskrit text area.
- An **Analyze** button.
- A loading state and validation messages.
- Results rendered using the existing library-style layout.

Ensure Devanagari text displays correctly and that the workflow works on desktop and mobile. Prevent duplicate submissions while a request is in progress. Do not add decorative UI that makes the workflow harder to understand.

## 8. Security, privacy, and cost controls

- Validate file type and file size on the server; do not trust filename extensions alone.
- Use safe upload handling and never execute uploaded content.
- Set sensible text-length limits and AI request timeouts.
- Handle provider errors, rate limits, unavailable credentials, and network failures.
- Do not expose API keys to the browser.
- Avoid logging full images or user text unnecessarily.
- Avoid repeated AI calls when a user has not changed the input; caching may be used if appropriate and safe.
- Do not send an image to an external AI provider without making the app's processing behavior clear to the user.
- Keep all current authentication and authorization checks intact.
- If the API is not configured, show a helpful setup message and preserve basic OCR/manual text functionality rather than crashing.

## 9. Error handling

Provide clear, actionable messages for:
- Unsupported image type or oversized upload.
- No text detected by OCR.
- Missing Tesseract executable or Sanskrit/Devanagari language data.
- AI provider credentials missing.
- AI provider timeout, rate limit, or outage.
- Invalid structured AI response.
- Empty pasted text.
- Uncertain OCR correction.

An AI correction failure must not erase the raw OCR result. The user must still be able to edit the raw output manually and continue where possible.

## 10. Tests and acceptance criteria

Test the actual existing application and add/update automated tests where practical.

The upgrade is complete only when:

1. Existing library verses still open and display correctly.
2. A Sanskrit verse pasted from an external source can be analyzed without a library match.
3. Manually typed Sanskrit can be analyzed without OCR.
4. An uploaded image is processed by the existing Tesseract OCR.
5. The original image and OCR result are compared by a vision-capable AI model when configured.
6. The user sees the raw OCR result and suggested transcription separately.
7. The user can edit, accept, or reject the suggested correction.
8. Analysis uses the user's confirmed text, not a silently modified version.
9. Uncertain words and unsupported claims are visibly flagged.
10. A failed AI request does not lose the original OCR result or user-entered text.
11. Missing credentials and invalid uploads are handled gracefully.
12. Existing library, quiz, bookmark, history, and other working features are not regressed.
13. No API secret is exposed in frontend code or committed files.
14. The UI remains consistent with the existing LipiLens design.

Use at least these test cases:
- A known verse in the library.
- A valid external verse pasted into the app.
- A clear Sanskrit image.
- An image with a likely OCR mistake.
- A low-quality or ambiguous image.
- A partial verse.
- A passage whose source or meter cannot be verified.
- Empty input, invalid file, missing API key, and simulated provider failure.

Do not claim a test passed unless it was actually run.

## 11. Documentation and final report

Update `README.md`, `requirements.txt`, and `.env.example` only as needed. Document the AI provider configuration and any required OCR setup.

When finished, report:
- The existing files and components reused.
- Files changed or added.
- Required environment variables and setup steps.
- Tests actually run and their results.
- Any known limitations or features not completed.

## Final instruction

Implement this as a careful incremental upgrade to the current LipiLens codebase. The core strategy is **Tesseract for initial extraction, vision-capable AI for image-aware correction suggestions, user confirmation, and AI analysis of arbitrary Sanskrit text**. Preserve the original transcription and never silently guess at Sanskrit text.
