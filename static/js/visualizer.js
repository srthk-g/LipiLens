// LipiLens Interactive Syllable Visualizer
document.addEventListener('DOMContentLoaded', () => {
    const detailModalEl = document.getElementById('syllableDetailModal');
    let detailModal = null;
    if (detailModalEl && typeof bootstrap !== 'undefined') {
        detailModal = new bootstrap.Modal(detailModalEl);
    }

    const modalSyllableText = document.getElementById('modal-syllable-text');
    const modalSyllableWeight = document.getElementById('modal-syllable-weight');
    const modalSyllableSymbol = document.getElementById('modal-syllable-symbol');
    const modalSyllableRule = document.getElementById('modal-syllable-rule');

    // Attach click and enter/space keypress listeners to syllable badges
    document.addEventListener('click', (e) => {
        const badge = e.target.closest('.syllable-badge');
        if (badge) {
            handleSyllableSelect(badge);
        }
    });

    document.addEventListener('keydown', (e) => {
        if ((e.key === 'Enter' || e.key === ' ') && e.target.classList.contains('syllable-badge')) {
            e.preventDefault();
            handleSyllableSelect(e.target);
        }
    });

    function handleSyllableSelect(badge) {
        const text = badge.getAttribute('data-text') || badge.querySelector('.syllable-text')?.textContent;
        const weight = badge.getAttribute('data-weight');
        const symbol = badge.getAttribute('data-symbol');
        const rule = badge.getAttribute('data-rule');

        if (detailModal) {
            if (modalSyllableText) modalSyllableText.textContent = text;
            if (modalSyllableWeight) {
                modalSyllableWeight.textContent = weight;
                modalSyllableWeight.className = weight === 'Guru' ? 'badge bg-warning text-dark' : 'badge bg-info text-dark';
            }
            if (modalSyllableSymbol) modalSyllableSymbol.textContent = `Symbol: ${symbol}`;
            if (modalSyllableRule) modalSyllableRule.textContent = rule;
            detailModal.show();
        } else {
            // Fallback alert/toast if modal element is not in DOM
            alert(`Syllable: ${text}\nClassification: ${weight} (${symbol})\nProsody Rule: ${rule}`);
        }
    }
});
