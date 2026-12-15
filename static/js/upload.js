// LipiLens Upload, OCR and AI-assisted Correction Client
document.addEventListener('DOMContentLoaded', () => {
    const dropzone = document.getElementById('upload-dropzone');
    const fileInput = document.getElementById('image-file-input');
    const previewContainer = document.getElementById('preview-container');
    const imagePreview = document.getElementById('image-preview');
    const runOcrBtn = document.getElementById('run-ocr-btn');
    const resetUploadBtn = document.getElementById('reset-upload-btn');
    const ocrLoading = document.getElementById('ocr-loading');
    const ocrLoadingText = document.getElementById('ocr-loading-text');
    const ocrAlert = document.getElementById('ocr-alert');
    const sanskritTextarea = document.getElementById('sanskrit-text-input');
    const charCounter = document.getElementById('char-counter');

    // Raw OCR display elements
    const rawOcrContainer = document.getElementById('raw-ocr-container');
    const rawOcrTextDisplay = document.getElementById('raw-ocr-text-display');
    const copyRawOcrBtn = document.getElementById('copy-raw-ocr-btn');

    // AI Correction Panel elements
    const aiCorrectionPanel = document.getElementById('ai-correction-panel');
    const aiNotes = document.getElementById('ai-notes');
    const aiChangesList = document.getElementById('ai-changes-list');
    const aiUncertainContainer = document.getElementById('ai-uncertain-container');
    const aiUncertainList = document.getElementById('ai-uncertain-list');
    const useAiSuggestionBtn = document.getElementById('use-ai-suggestion-btn');
    const keepRawOcrBtn = document.getElementById('keep-raw-ocr-btn');

    const analyzeForm = document.getElementById('analyze-form');
    const submitAnalyzeBtn = document.getElementById('submit-analyze-btn');

    let currentFile = null;
    let rawOcrText = "";
    let aiSuggestedText = "";

    if (!dropzone || !fileInput) return;

    // Drag and Drop listeners
    ['dragenter', 'dragover'].forEach(eventName => {
        dropzone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropzone.classList.add('dragover');
        });
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropzone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropzone.classList.remove('dragover');
        });
    });

    dropzone.addEventListener('drop', (e) => {
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileSelect(files[0]);
        }
    });

    dropzone.addEventListener('click', () => {
        fileInput.click();
    });

    fileInput.addEventListener('change', () => {
        if (fileInput.files.length > 0) {
            handleFileSelect(fileInput.files[0]);
        }
    });

    function handleFileSelect(file) {
        const allowedTypes = ['image/jpeg', 'image/png', 'image/webp'];
        if (!allowedTypes.includes(file.type)) {
            showAlert('Unsupported file format. Please upload JPG, PNG, or WebP.', 'danger');
            return;
        }

        if (file.size > 10 * 1024 * 1024) {
            showAlert('File is larger than the 10 MB limit.', 'danger');
            return;
        }

        currentFile = file;
        const reader = new FileReader();
        reader.onload = (e) => {
            imagePreview.src = e.target.result;
            previewContainer.classList.remove('d-none');
            dropzone.classList.add('d-none');
            runOcrBtn.disabled = false;
            hideAlert();
            hideCorrectionPanel();
            if (rawOcrContainer) rawOcrContainer.classList.add('d-none');
        };
        reader.readAsDataURL(file);
    }

    if (resetUploadBtn) {
        resetUploadBtn.addEventListener('click', () => {
            currentFile = null;
            fileInput.value = '';
            imagePreview.src = '';
            previewContainer.classList.add('d-none');
            dropzone.classList.remove('d-none');
            runOcrBtn.disabled = true;
            hideAlert();
            hideCorrectionPanel();
            if (rawOcrContainer) rawOcrContainer.classList.add('d-none');
        });
    }

    if (runOcrBtn) {
        runOcrBtn.addEventListener('click', () => {
            if (!currentFile) return;

            const formData = new FormData();
            formData.append('image', currentFile);

            showLoading('Running Tesseract OCR extraction...');
            runOcrBtn.disabled = true;
            hideAlert();
            hideCorrectionPanel();

            fetch('/api/ocr', {
                method: 'POST',
                body: formData
            })
            .then(res => res.json())
            .then(data => {
                if (!data.success) {
                    hideLoading();
                    runOcrBtn.disabled = false;
                    handleOcrError(data);
                    return;
                }

                // Raw OCR extraction successful
                rawOcrText = data.extracted_text || "";
                if (rawOcrTextDisplay) rawOcrTextDisplay.textContent = rawOcrText;
                if (rawOcrContainer) rawOcrContainer.classList.remove('d-none');

                // Default textarea initially to raw OCR
                sanskritTextarea.value = rawOcrText;
                updateCharCount();

                // If enhanced engine is configured, automatically invoke vision comparison
                if (data.ai_configured && data.filename) {
                    showLoading('Comparing image with extracted text...');
                    runAiCorrection(data.filename, rawOcrText);
                } else {
                    hideLoading();
                    runOcrBtn.disabled = false;
                    showAlert('Tesseract OCR extracted raw text. You can review, edit, or confirm it below before analyzing.', 'info');
                    sanskritTextarea.scrollIntoView({ behavior: 'smooth' });
                }
            })
            .catch(err => {
                hideLoading();
                runOcrBtn.disabled = false;
                showAlert('Network or server error during OCR: ' + err.message, 'danger');
            });
        });
    }

    function runAiCorrection(filename, ocrText) {
        fetch('/api/ocr-correct', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                filename: filename,
                ocr_text: ocrText
            })
        })
        .then(res => res.json())
        .then(data => {
            hideLoading();
            runOcrBtn.disabled = false;

            if (data.success) {
                aiSuggestedText = data.suggested_text || ocrText;
                displayAiSuggestions(data);
                showAlert('Image comparison completed! Review suggested corrections below before confirming.', 'success');
            } else {
                showAlert('Automated comparison could not run: ' + (data.message || 'Unknown error') + '. Raw OCR output is preserved below.', 'warning');
            }
            sanskritTextarea.scrollIntoView({ behavior: 'smooth' });
        })
        .catch(err => {
            hideLoading();
            runOcrBtn.disabled = false;
            showAlert('Comparison request failed: ' + err.message + '. Raw OCR output preserved.', 'warning');
        });
    }

    function displayAiSuggestions(data) {
        if (!aiCorrectionPanel) return;

        if (aiNotes) {
            aiNotes.textContent = data.notes || 'Compared the uploaded image with OCR output.';
        }

        // Render changes
        if (aiChangesList) {
            aiChangesList.innerHTML = '';
            const changes = data.changes || [];
            if (changes.length > 0) {
                changes.forEach(c => {
                    const li = document.createElement('li');
                    li.innerHTML = `<strong>Original:</strong> <span class="sanskrit-text text-danger">${escapeHtml(c.original)}</span> &rarr; 
                                    <strong>Suggested:</strong> <span class="sanskrit-text text-success">${escapeHtml(c.suggested)}</span> 
                                    <span class="text-muted">(${escapeHtml(c.reason || 'visual correction')})</span>`;
                    aiChangesList.appendChild(li);
                });
            } else {
                const li = document.createElement('li');
                li.className = 'text-muted';
                li.textContent = 'No modifications suggested. The OCR extraction appears visually consistent with the image.';
                aiChangesList.appendChild(li);
            }
        }

        // Render uncertain fragments
        if (aiUncertainContainer && aiUncertainList) {
            const uncertains = data.uncertain_fragments || [];
            if (uncertains.length > 0) {
                aiUncertainList.textContent = uncertains.join(', ');
                aiUncertainContainer.classList.remove('d-none');
            } else {
                aiUncertainContainer.classList.add('d-none');
            }
        }

        aiCorrectionPanel.classList.remove('d-none');
    }

    function hideCorrectionPanel() {
        if (aiCorrectionPanel) {
            aiCorrectionPanel.classList.add('d-none');
        }
    }

    // Action: Use AI suggestion
    if (useAiSuggestionBtn) {
        useAiSuggestionBtn.addEventListener('click', () => {
            if (aiSuggestedText && sanskritTextarea) {
                sanskritTextarea.value = aiSuggestedText;
                updateCharCount();
                showAlert('AI suggested text applied to editor. Review and confirm below before analyzing.', 'info');
            }
        });
    }

    // Action: Keep Raw OCR
    if (keepRawOcrBtn) {
        keepRawOcrBtn.addEventListener('click', () => {
            if (rawOcrText && sanskritTextarea) {
                sanskritTextarea.value = rawOcrText;
                updateCharCount();
                showAlert('Original raw Tesseract OCR restored in editor.', 'secondary');
            }
        });
    }

    // Action: Copy Raw OCR
    if (copyRawOcrBtn) {
        copyRawOcrBtn.addEventListener('click', () => {
            if (rawOcrText) {
                navigator.clipboard.writeText(rawOcrText).then(() => {
                    copyRawOcrBtn.textContent = 'Copied!';
                    setTimeout(() => { copyRawOcrBtn.textContent = 'Copy Raw OCR'; }, 2000);
                });
            }
        });
    }

    function handleOcrError(data) {
        let msg = data.message || 'OCR processing failed.';
        if (data.error_type === 'tesseract_binary_missing' || data.error_type === 'language_data_missing') {
            msg += `<div class="mt-2 text-start small">
                <strong>Manual Mode:</strong> You can type or paste Sanskrit text directly into Step 2 to analyze immediately without OCR.<br>
                To enable OCR, check the <a href="/about#ocr-setup" class="alert-link" target="_blank">Setup Instructions</a>.
            </div>`;
        }
        showAlert(msg, 'warning', true);
    }

    function showLoading(text) {
        if (!ocrLoading) return;
        if (ocrLoadingText) ocrLoadingText.textContent = text;
        ocrLoading.classList.remove('d-none');
    }

    function hideLoading() {
        if (ocrLoading) ocrLoading.classList.add('d-none');
    }

    function showAlert(htmlMessage, type, isHtml = false) {
        if (!ocrAlert) return;
        ocrAlert.className = `alert alert-${type} mt-3 mb-3`;
        if (isHtml) {
            ocrAlert.innerHTML = htmlMessage;
        } else {
            ocrAlert.textContent = htmlMessage;
        }
        ocrAlert.classList.remove('d-none');
    }

    function hideAlert() {
        if (ocrAlert) {
            ocrAlert.classList.add('d-none');
            ocrAlert.innerHTML = '';
        }
    }

    function updateCharCount() {
        if (!sanskritTextarea || !charCounter) return;
        const len = sanskritTextarea.value.length;
        charCounter.textContent = `${len} / 10,000 characters`;
        if (len > 10000) {
            charCounter.classList.add('text-danger');
        } else {
            charCounter.classList.remove('text-danger');
        }
    }

    if (sanskritTextarea) {
        sanskritTextarea.addEventListener('input', updateCharCount);
        updateCharCount();
    }

    // Sample verse buttons
    const sampleButtons = document.querySelectorAll('.load-sample-btn');
    sampleButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const sampleText = btn.getAttribute('data-sample-text');
            if (sanskritTextarea && sampleText) {
                sanskritTextarea.value = sampleText;
                updateCharCount();
                sanskritTextarea.focus();
                showAlert('Sample verse loaded into editor. You can edit it or click "Analyze Confirmed Sanskrit Text".', 'info');
            }
        });
    });

    // Clear text button
    const clearTextBtn = document.getElementById('clear-text-btn');
    if (clearTextBtn && sanskritTextarea) {
        clearTextBtn.addEventListener('click', () => {
            sanskritTextarea.value = '';
            updateCharCount();
            hideAlert();
        });
    }

    // Prevent duplicate submission on form submit
    if (analyzeForm && submitAnalyzeBtn) {
        analyzeForm.addEventListener('submit', () => {
            submitAnalyzeBtn.disabled = true;
            submitAnalyzeBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status"></span>Analyzing...';
        });
    }

    function escapeHtml(str) {
        if (!str) return '';
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }
});
