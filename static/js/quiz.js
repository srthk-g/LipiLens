// LipiLens Quiz Client
document.addEventListener('DOMContentLoaded', () => {
    const questionCards = document.querySelectorAll('.quiz-question-card');
    if (!questionCards.length) return;

    let score = 0;
    let answeredCount = 0;
    const totalQuestions = questionCards.length;

    const scoreDisplay = document.getElementById('quiz-score-badge');
    const finalResultBox = document.getElementById('quiz-final-result');
    const finalScoreText = document.getElementById('final-score-text');
    const restartQuizBtn = document.getElementById('restart-quiz-btn');

    questionCards.forEach(card => {
        const qId = card.getAttribute('data-question-id');
        const options = card.querySelectorAll('.quiz-option');
        const feedbackBox = card.querySelector('.quiz-feedback');
        let answered = false;

        options.forEach(opt => {
            opt.addEventListener('click', () => {
                if (answered) return;
                answered = true;
                answeredCount++;

                const selectedIdx = parseInt(opt.getAttribute('data-option-idx'), 10);

                // Send to backend to check
                fetch('/api/quiz/check', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        question_id: qId,
                        selected_option: selectedIdx
                    })
                })
                .then(res => res.json())
                .then(data => {
                    if (!data.success) {
                        feedbackBox.className = 'quiz-feedback alert alert-danger mt-3';
                        feedbackBox.textContent = 'Error checking answer.';
                        feedbackBox.classList.remove('d-none');
                        return;
                    }

                    // Highlight options
                    options.forEach(o => {
                        const oIdx = parseInt(o.getAttribute('data-option-idx'), 10);
                        if (oIdx === data.correct_option) {
                            o.classList.add('correct');
                        } else if (oIdx === selectedIdx && !data.is_correct) {
                            o.classList.add('incorrect');
                        }
                    });

                    // Update score
                    if (data.is_correct) {
                        score++;
                        feedbackBox.className = 'quiz-feedback alert alert-success mt-3';
                        feedbackBox.innerHTML = `<strong>Correct!</strong> ${data.explanation}`;
                    } else {
                        feedbackBox.className = 'quiz-feedback alert alert-warning mt-3';
                        feedbackBox.innerHTML = `<strong>Incorrect.</strong> ${data.explanation}`;
                    }
                    feedbackBox.classList.remove('d-none');

                    if (scoreDisplay) {
                        scoreDisplay.textContent = `Score: ${score} / ${answeredCount}`;
                    }

                    // Check if all answered
                    if (answeredCount === totalQuestions && finalResultBox) {
                        finalScoreText.textContent = `You scored ${score} out of ${totalQuestions} (${Math.round((score/totalQuestions)*100)}%)!`;
                        finalResultBox.classList.remove('d-none');
                        finalResultBox.scrollIntoView({ behavior: 'smooth' });
                    }
                })
                .catch(err => {
                    feedbackBox.className = 'quiz-feedback alert alert-danger mt-3';
                    feedbackBox.textContent = 'Network error: ' + err.message;
                    feedbackBox.classList.remove('d-none');
                });
            });
        });
    });

    if (restartQuizBtn) {
        restartQuizBtn.addEventListener('click', () => {
            window.location.reload();
        });
    }
});
