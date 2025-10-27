// Dashboard functionality
class Dashboard {
    constructor() {
        this.modal = document.getElementById('addWordsModal');
        this.addWordsBtn = document.getElementById('addWordsBtn');
        this.closeModalBtn = document.getElementById('closeModal');
        this.cancelBtn = document.getElementById('cancelBtn');
        this.saveWordsBtn = document.getElementById('saveWordsBtn');
        this.wordsInput = document.getElementById('wordsInput');
        this.startSessionBtn = document.getElementById('startSessionBtn');

        this.init();
    }

    init() {
        this.attachEventListeners();
        this.loadDashboardData();
    }

    attachEventListeners() {
        // Modal controls
        this.addWordsBtn.addEventListener('click', () => this.openModal());
        this.closeModalBtn.addEventListener('click', () => this.closeModal());
        this.cancelBtn.addEventListener('click', () => this.closeModal());
        this.saveWordsBtn.addEventListener('click', () => this.saveWords());

        // Close modal on outside click
        this.modal.addEventListener('click', (e) => {
            if (e.target === this.modal) {
                this.closeModal();
            }
        });

        // Start session
        this.startSessionBtn.addEventListener('click', () => this.startSession());

        // Enter key to save words
        this.wordsInput.addEventListener('keydown', (e) => {
            if (e.ctrlKey && e.key === 'Enter') {
                this.saveWords();
            }
        });
    }

    openModal() {
        this.modal.classList.add('active');
        this.wordsInput.focus();
    }

    closeModal() {
        this.modal.classList.remove('active');
        this.wordsInput.value = '';
    }

    async saveWords() {
        const text = this.wordsInput.value.trim();
        if (!text) {
            alert('Please enter at least one word');
            return;
        }

        const words = text
            .split('\n')
            .map(w => w.trim())
            .filter(w => w.length > 0);

        if (words.length === 0) {
            alert('Please enter valid words');
            return;
        }

        try {
            const response = await fetch('/api/words', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ words }),
            });

            if (response.ok) {
                const addedWords = await response.json();
                this.closeModal();
                this.loadDashboardData();
                this.showNotification(`Added ${addedWords.length} word(s) successfully!`);
            } else {
                throw new Error('Failed to add words');
            }
        } catch (error) {
            console.error('Error adding words:', error);
            alert('Failed to add words. Please try again.');
        }
    }

    async startSession() {
        // Check if there are words available
        try {
            const response = await fetch('/api/words');
            const words = await response.json();

            if (words.length === 0) {
                alert('Please add some words before starting a practice session!');
                this.openModal();
                return;
            }

            window.location.href = '/session';
        } catch (error) {
            console.error('Error checking words:', error);
            alert('Failed to start session. Please try again.');
        }
    }

    async loadDashboardData() {
        await Promise.all([
            this.loadOverallStats(),
            this.loadRecentSessions(),
            this.loadWordStats(),
        ]);
    }

    async loadOverallStats() {
        try {
            const response = await fetch('/api/stats');
            const stats = await response.json();

            document.getElementById('totalWords').textContent = stats.total_words;
            document.getElementById('totalCorrect').textContent = stats.total_correct;
            document.getElementById('accuracy').textContent = `${stats.overall_accuracy}%`;
            document.getElementById('totalSessions').textContent = stats.total_sessions;
            document.getElementById('currentStreak').textContent = stats.current_streak;
            document.getElementById('bestStreak').textContent = stats.best_streak;
        } catch (error) {
            console.error('Error loading overall stats:', error);
        }
    }

    async loadRecentSessions() {
        try {
            const response = await fetch('/api/sessions?limit=5');
            const sessions = await response.json();

            const container = document.getElementById('recentSessions');

            if (sessions.length === 0) {
                container.innerHTML = '<p class="empty-state">No sessions yet. Start practicing to see your history!</p>';
                return;
            }

            container.innerHTML = sessions.map(session => this.createSessionItem(session)).join('');
        } catch (error) {
            console.error('Error loading recent sessions:', error);
        }
    }

    createSessionItem(session) {
        const date = new Date(session.start_time);
        const formattedDate = date.toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });

        return `
            <div class="session-item">
                <div class="session-info">
                    <div class="session-date">${formattedDate}</div>
                    <div class="session-stats-inline">
                        <div class="session-stat-item">
                            Words: <span>${session.total_words}</span>
                        </div>
                        <div class="session-stat-item">
                            Correct: <span>${session.correct_count}</span>
                        </div>
                        <div class="session-stat-item">
                            Accuracy: <span>${session.accuracy}%</span>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    async loadWordStats() {
        try {
            const response = await fetch('/api/stats/words');
            const wordStats = await response.json();

            const container = document.getElementById('wordStats');

            if (wordStats.length === 0) {
                container.innerHTML = '<p class="empty-state">Add some words to get started!</p>';
                return;
            }

            container.innerHTML = wordStats.map(word => this.createWordStatItem(word)).join('');
        } catch (error) {
            console.error('Error loading word stats:', error);
        }
    }

    createWordStatItem(word) {
        let accuracyClass = 'low';
        if (word.accuracy >= 80) accuracyClass = 'high';
        else if (word.accuracy >= 50) accuracyClass = 'medium';

        const lastPracticed = word.last_practiced
            ? new Date(word.last_practiced).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
            : 'Never';

        return `
            <div class="word-stat-item">
                <div class="word-stat-header">
                    <span class="word-text">${word.word}</span>
                    <span class="word-accuracy ${accuracyClass}">${word.accuracy}%</span>
                </div>
                <div class="word-stat-details">
                    <span>Attempts: ${word.total_attempts}</span>
                    <span>Correct: ${word.correct_attempts}</span>
                    <span>Last: ${lastPracticed}</span>
                </div>
            </div>
        `;
    }

    showNotification(message) {
        // Create a simple notification
        const notification = document.createElement('div');
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: linear-gradient(135deg, #00d9ff 0%, #00bcd4 100%);
            color: #0a1929;
            padding: 1rem 1.5rem;
            border-radius: 12px;
            font-weight: 600;
            box-shadow: 0 4px 20px rgba(0, 217, 255, 0.3);
            z-index: 2000;
            animation: fadeInDown 0.3s ease;
        `;
        notification.textContent = message;
        document.body.appendChild(notification);

        setTimeout(() => {
            notification.style.animation = 'fadeInUp 0.3s ease reverse';
            setTimeout(() => notification.remove(), 300);
        }, 3000);
    }
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new Dashboard();
});
