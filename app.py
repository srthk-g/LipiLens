import os
import json
import re
from flask import (
    Flask, render_template, request, jsonify, redirect, url_for,
    flash, send_from_directory, make_response
)
from config import Config
from repositories.verse_repository import VerseRepository
from services.ocr_service import OCRService
from services.ai_service import AIService
from services.analysis_service import AnalysisService
from services.text_processor import TextProcessor
from data.seed_data import seed_database

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    if not app.config.get('SECRET_KEY'):
        raise RuntimeError("SECRET_KEY must be set in production.")
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.environ.get('FLASK_ENV') == 'production',
        PERMANENT_SESSION_LIFETIME=60 * 60 * 8,
    )

    # Initialize repository and services
    repo = VerseRepository(app.config['DATABASE_PATH'])
    analysis_service = AnalysisService(repo)

    # Ensure upload and instance directories exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(app.config['DATABASE_PATH'])), exist_ok=True)

    # Auto-seed database if empty
    try:
        verses = repo.get_all_verses()
        if not verses:
            seed_database(repo)
    except Exception as e:
        app.logger.warning(f"Database initialization check: {e}")
        try:
            seed_database(repo)
        except Exception as seed_err:
            app.logger.error(f"Seeding failed: {seed_err}")

    # Inject OCR and AI status into templates
    @app.context_processor
    def inject_status():
        return {
            'ocr_status': OCRService.check_availability(),
            'ai_status': AIService.get_status()
        }

    # --- Routes ---

    @app.route('/')
    def index():
        featured_verses = repo.get_all_verses()[:4]
        return render_template('index.html', featured_verses=featured_verses)

    @app.route('/analyze', methods=['GET', 'POST'])
    def analyze():
        if request.method == 'POST':
            text = request.form.get('sanskrit_text', '').strip()
            if not text:
                flash('Please provide Sanskrit text or upload an image to analyze.', 'warning')
                return redirect(url_for('analyze'))
            if len(text) > app.config['MAX_TEXT_LENGTH']:
                flash(f'Input text exceeds maximum allowed length of {app.config["MAX_TEXT_LENGTH"]} characters.', 'danger')
                return redirect(url_for('analyze'))

            result = analysis_service.analyze_text(text)
            return render_template('analysis_result.html', result=result)

        # GET request
        prefill_text = request.args.get('text', '')
        return render_template('analyze.html', prefill_text=prefill_text)

    @app.route('/api/ocr', methods=['POST'])
    def api_ocr():
        if 'image' not in request.files:
            return jsonify({
                'success': False,
                'error_type': 'no_file',
                'message': 'No image file uploaded.'
            }), 400

        file = request.files['image']
        is_valid, err_msg = OCRService.validate_image_file(file)
        if not is_valid:
            return jsonify({
                'success': False,
                'error_type': 'invalid_file',
                'message': err_msg
            }), 400

        # Save temporarily
        filename = OCRService.save_upload(file)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)

        # Run OCR
        ocr_result = OCRService.extract_text(filepath)
        ocr_result['filename'] = filename
        ocr_result['preview_url'] = url_for('uploaded_file', filename=filename)
        ocr_result['ai_configured'] = AIService.is_configured()

        return jsonify(ocr_result)

    @app.route('/api/ocr-correct', methods=['POST'])
    def api_ocr_correct():
        data = request.get_json() or {}
        filename = data.get('filename')
        raw_ocr_text = data.get('ocr_text', '').strip()

        if not filename:
            return jsonify({
                'success': False,
                'error_type': 'missing_filename',
                'message': 'Missing filename for OCR correction.',
                'original_ocr_text': raw_ocr_text,
                'suggested_text': raw_ocr_text,
                'requires_review': True
            }), 400

        # Only accept server-generated UUID filenames; never trust a client path.
        if not isinstance(filename, str) or not re.fullmatch(r'[a-f0-9]{32}\\.(png|jpg|jpeg|webp)', filename):
            return jsonify({
                'success': False,
                'error_type': 'invalid_filename',
                'message': 'Invalid upload reference.',
                'original_ocr_text': raw_ocr_text,
                'suggested_text': raw_ocr_text,
                'requires_review': True
            }), 400

        upload_root = os.path.realpath(app.config['UPLOAD_FOLDER'])
        filepath = os.path.realpath(os.path.join(upload_root, filename))
        if os.path.commonpath([upload_root, filepath]) != upload_root or not os.path.isfile(filepath):
            return jsonify({
                'success': False,
                'error_type': 'image_not_found',
                'message': 'Uploaded image file was not found on server.',
                'original_ocr_text': raw_ocr_text,
                'suggested_text': raw_ocr_text,
                'requires_review': True
            }), 404

        # Run AI vision comparison
        correction_result = AIService.correct_ocr(filepath, raw_ocr_text)
        return jsonify(correction_result)

    @app.route('/api/analyze', methods=['POST'])
    def api_analyze():
        data = request.get_json() or {}
        text = data.get('text', '').strip()
        if not text:
            return jsonify({'success': False, 'error': 'Empty input text.'}), 400
        if len(text) > app.config['MAX_TEXT_LENGTH']:
            return jsonify({'success': False, 'error': f'Text exceeds {app.config["MAX_TEXT_LENGTH"]} characters.'}), 400

        result = analysis_service.analyze_text(text)
        return jsonify(result)

    @app.route('/api/save-verse', methods=['POST'])
    def api_save_verse():
        data = request.get_json() or {}
        sanskrit_text = data.get('sanskrit_text', '').strip()
        if not sanskrit_text:
            return jsonify({'success': False, 'error': 'Empty Sanskrit text.'}), 400

        verse_id = repo.add_verse(
            text_sanskrit=sanskrit_text,
            source_title=data.get('source_title', 'External Source'),
            reference=data.get('reference', 'User Analyzed'),
            translation=data.get('translation', ''),
            explanation=data.get('explanation', ''),
            meter=data.get('meter', 'Unknown'),
            topic=data.get('topic', 'External'),
            translation_source=data.get('translation_source', ''),
            words=data.get('words', [])
        )
        return jsonify({
            'success': True,
            'verse_id': verse_id,
            'message': 'Verse saved to library successfully!'
        })

    @app.route('/uploads/<filename>')
    def uploaded_file(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

    @app.route('/library')
    def library():
        search_query = request.args.get('q', '').strip()
        topic = request.args.get('topic', '').strip()
        meter = request.args.get('meter', '').strip()

        verses = repo.get_all_verses(search_query=search_query, topic=topic, meter=meter)
        topics = repo.get_topics()
        meters = repo.get_meters()

        return render_template(
            'library.html',
            verses=verses,
            topics=topics,
            meters=meters,
            search_query=search_query,
            selected_topic=topic,
            selected_meter=meter
        )

    @app.route('/verse/<int:verse_id>')
    def verse_detail(verse_id):
        verse = repo.get_verse_by_id(verse_id)
        if not verse:
            return render_template('errors/404.html', message='Verse not found in library.'), 404

        # Run Chandas analysis on this verse
        analysis = analysis_service.analyze_text(verse['text_sanskrit'])
        return render_template('verse_detail.html', verse=verse, analysis=analysis)

    @app.route('/quiz')
    def quiz():
        topic = request.args.get('topic')
        questions = repo.get_quiz_questions(topic=topic, limit=10)
        return render_template('quiz.html', questions=questions)

    @app.route('/api/quiz/check', methods=['POST'])
    def api_quiz_check():
        data = request.get_json() or {}
        q_id = data.get('question_id')
        sel = data.get('selected_option')
        if q_id is None or sel is None:
            return jsonify({'success': False, 'error': 'Missing parameters.'}), 400
        result = repo.check_quiz_answer(int(q_id), int(sel))
        return jsonify(result)

    @app.route('/export/<format_type>', methods=['POST'])
    def export_analysis(format_type):
        data = request.form.get('analysis_data', '')
        if not data:
            return redirect(url_for('analyze'))

        try:
            analysis = json.loads(data)
        except Exception:
            return "Invalid export data", 400

        sanskrit = analysis.get('input_text', '')
        source = analysis.get('source_title', 'Unknown')
        ref = analysis.get('reference', '')
        translation = analysis.get('translation', '')
        meter = analysis.get('meter_name', 'Unknown')
        status = analysis.get('analysis_status', 'Unknown')
        words = analysis.get('words', [])

        if format_type.lower() == 'json':
            json_str = json.dumps(analysis, indent=2, ensure_ascii=False)
            response = make_response(json_str)
            response.headers['Content-Disposition'] = 'attachment; filename=lipilens_analysis.json'
            response.headers['Content-Type'] = 'application/json; charset=utf-8'
            return response

        elif format_type.lower() == 'txt':
            lines = [
                "===========================================================",
                "                LipiLens Analysis Report",
                "===========================================================",
                f"Source / Reference : {source} ({ref})",
                f"Analysis Status    : {status}",
                f"Detected Meter     : {meter}",
                "-----------------------------------------------------------",
                "Sanskrit Text:",
                sanskrit,
                "-----------------------------------------------------------",
                "English Translation:",
                translation,
                "-----------------------------------------------------------",
                "Word-by-Word Breakdown:"
            ]
            for w in words:
                meaning = w.get('meaning', '')
                grammar = f" ({w.get('grammar_note')})" if w.get('grammar_note') else ""
                lines.append(f" - {w.get('word')}: {meaning}{grammar}")

            lines.append("===========================================================")
            txt_content = "\n".join(lines)
            response = make_response(txt_content)
            response.headers['Content-Disposition'] = 'attachment; filename=lipilens_analysis.txt'
            response.headers['Content-Type'] = 'text/plain; charset=utf-8'
            return response

        return "Unsupported format", 400

    @app.route('/about')
    def about():
        return render_template('about.html')

    # --- Error Handlers ---
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template('errors/500.html'), 500

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='127.0.0.1', port=5000, debug=os.environ.get('FLASK_DEBUG') == '1')
