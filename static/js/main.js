// LipiLens Main JavaScript
document.addEventListener('DOMContentLoaded', () => {
    // Bookmarking system using localStorage
    const BOOKMARKS_KEY = 'lipilens_bookmarked_verses';

    function getBookmarks() {
        try {
            return JSON.parse(localStorage.getItem(BOOKMARKS_KEY)) || [];
        } catch (e) {
            return [];
        }
    }

    function saveBookmarks(bookmarks) {
        localStorage.setItem(BOOKMARKS_KEY, JSON.stringify(bookmarks));
    }

    function isBookmarked(verseId) {
        const bookmarks = getBookmarks();
        return bookmarks.includes(Number(verseId));
    }

    function toggleBookmark(verseId) {
        let bookmarks = getBookmarks();
        verseId = Number(verseId);
        if (bookmarks.includes(verseId)) {
            bookmarks = bookmarks.filter(id => id !== verseId);
        } else {
            bookmarks.push(verseId);
        }
        saveBookmarks(bookmarks);
        updateBookmarkUI();
        return bookmarks.includes(verseId);
    }

    function updateBookmarkUI() {
        const buttons = document.querySelectorAll('.bookmark-btn');
        buttons.forEach(btn => {
            const vid = Number(btn.getAttribute('data-verse-id'));
            if (isBookmarked(vid)) {
                btn.classList.add('bookmarked', 'btn-gold');
                btn.classList.remove('btn-outline-secondary');
                btn.setAttribute('aria-pressed', 'true');
                const label = btn.querySelector('.bookmark-label');
                if (label) label.textContent = 'Saved';
            } else {
                btn.classList.remove('bookmarked', 'btn-gold');
                btn.classList.add('btn-outline-secondary');
                btn.setAttribute('aria-pressed', 'false');
                const label = btn.querySelector('.bookmark-label');
                if (label) label.textContent = 'Save';
            }
        });

        // Filter on library page if "Show Bookmarks Only" is active
        const filterCheckbox = document.getElementById('filter-bookmarks-only');
        if (filterCheckbox && filterCheckbox.checked) {
            filterLibraryByBookmarks();
        }
    }

    function filterLibraryByBookmarks() {
        const bookmarks = getBookmarks();
        const cards = document.querySelectorAll('.verse-card-item');
        cards.forEach(card => {
            const vid = Number(card.getAttribute('data-verse-id'));
            if (bookmarks.includes(vid)) {
                card.style.display = '';
            } else {
                card.style.display = 'none';
            }
        });
    }

    // Attach click listeners to all bookmark buttons
    document.addEventListener('click', (e) => {
        const btn = e.target.closest('.bookmark-btn');
        if (btn) {
            e.preventDefault();
            const vid = btn.getAttribute('data-verse-id');
            if (vid) {
                toggleBookmark(vid);
            }
        }
    });

    const filterCheckbox = document.getElementById('filter-bookmarks-only');
    if (filterCheckbox) {
        filterCheckbox.addEventListener('change', () => {
            if (filterCheckbox.checked) {
                filterLibraryByBookmarks();
            } else {
                const cards = document.querySelectorAll('.verse-card-item');
                cards.forEach(card => card.style.display = '');
            }
        });
    }

    // Initialize bookmark UI on page load
    updateBookmarkUI();

    // Auto-dismiss alert messages after 6s
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(alert => {
        setTimeout(() => {
            try {
                const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
                if (bsAlert) bsAlert.close();
            } catch (err) {}
        }, 6000);
    });
});
