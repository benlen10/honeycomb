// Application State
const state = {
    currentView: 'home',
    sessionId: null,
    currentWord: null,
    sessionStats: {
        wordsAttempted: 0,
        correct: 0,
        total: 0
    },
    wordPool: []
};

// Web Speech API
let speechSynthesis = window.speechSynthesis;

// DOM Elements
const elements = {
    // Views
    homeView: document.getElementById('homeView'),
    sessionView: document.getElementById('sessionView'),

    // Buttons
    addWordsBtn: document.getElementById('addWordsBtn'),
    startSessionBtn: document.getElementById('startSessionBtn'),
    playAudioBtn: document.getElementById('playAudioBtn'),
    submitBtn: document.getElementById('submitBtn'),
    endSessionBtn: document.getElementById('endSessionBtn'),

    // Modals
    addWordsModal: document.getElementById('addWordsModal'),
    resultsModal: document.getElementById('resultsModal'),
    closeModalBtn: document.getElementById('closeModalBtn'),
    cancelAddBtn: document.getElementById('cancelAddBtn'),
    confirmAddBtn: document.getElementById('confirmAddBtn'),
    closeResultsBtn: document.getElementById('closeResultsBtn'),
    closeResultsOkBtn: document.getElementById('closeResultsOkBtn'),

    // Inputs
    wordInput: document.getElementById('wordInput'),
    spellingInput: document.getElementById('spellingInput'),

    // Display areas
    phoneticDisplay: document.getElementById('phoneticDisplay'),
    feedbackSection: document.getElementById('feedbackSection'),
    wordList: document.getElementById('wordList'),
    sessionHistory: document.getElementById('sessionHistory'),
    resultsContent: document.getElementById('resultsContent'),

    // Stats
    totalWords: document.getElementById('totalWords'),
    wordsMastered: document.getElementById('wordsMastered'),
    totalSessions: document.getElementById('totalSessions'),
    overallAccuracy: document.getElementById('overallAccuracy'),
    sessionWordsCount: document.getElementById('sessionWordsCount'),
    sessionAccuracy: document.getElementById('sessionAccuracy'),
    sessionCorrect: document.getElementById('sessionCorrect'),
    sessionTotal: document.getElementById('sessionTotal')
};

// Initialize app
async function init() {
    setupEventListeners();
    await loadHomeData();
}

// Event Listeners
function setupEventListeners() {
    // Navigation
    elements.addWordsBtn.addEventListener('click', openAddWordsModal);
    elements.startSessionBtn.addEventListener('click', startSession);
    elements.endSessionBtn.addEventListener('click', endSession);

    // Modals
    elements.closeModalBtn.addEventListener('click', closeAddWordsModal);
    elements.cancelAddBtn.addEventListener('click', closeAddWordsModal);
    elements.confirmAddBtn.addEventListener('click', confirmAddWords);
    elements.closeResultsBtn.addEventListener('click', closeResultsModal);
    elements.closeResultsOkBtn.addEventListener('click', closeResultsModal);

    // Click outside modal to close
    elements.addWordsModal.addEventListener('click', (e) => {
        if (e.target === elements.addWordsModal) closeAddWordsModal();
    });
    elements.resultsModal.addEventListener('click', (e) => {
        if (e.target === elements.resultsModal) closeResultsModal();
    });

    // Session interactions
    elements.playAudioBtn.addEventListener('click', speakWord);
    elements.submitBtn.addEventListener('click', submitAttempt);
    elements.spellingInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') submitAttempt();
    });
}

// View Management
function switchView(view) {
    elements.homeView.classList.remove('active');
    elements.sessionView.classList.remove('active');

    if (view === 'home') {
        elements.homeView.classList.add('active');
        state.currentView = 'home';
    } else if (view === 'session') {
        elements.sessionView.classList.add('active');
        state.currentView = 'session';
    }
}

// Home View Functions
async function loadHomeData() {
    await Promise.all([
        loadWordList(),
        loadSessionHistory(),
        updateHomeStats()
    ]);
}

async function loadWordList() {
    try {
        const response = await fetch('/api/words');
        const data = await response.json();

        if (data.words.length === 0) {
            elements.wordList.innerHTML = '<div class="empty-state"><p>No words yet. Click "Add Words" to get started!</p></div>';
            return;
        }

        elements.wordList.innerHTML = data.words.map(word => {
            const accuracy = word.total_attempts > 0
                ? ((word.correct_attempts / word.total_attempts) * 100).toFixed(0)
                : 0;

            return `
                <div class="word-item">
                    <div class="word-item-header">
                        <span class="word-item-word">${word.word}</span>
                        <span class="word-item-badge ${word.is_mastered ? 'badge-mastered' : 'badge-learning'}">
                            ${word.is_mastered ? 'Mastered' : 'Learning'}
                        </span>
                    </div>
                    <div class="word-item-phonetic">${word.phonetic_breakdown}</div>
                    <div class="word-item-stats">
                        <span>Attempts: ${word.total_attempts || 0}</span>
                        <span>Accuracy: ${accuracy}%</span>
                    </div>
                </div>
            `;
        }).join('');
    } catch (error) {
        console.error('Error loading word list:', error);
    }
}

async function loadSessionHistory() {
    try {
        const response = await fetch('/api/stats/sessions');
        const data = await response.json();

        if (data.sessions.length === 0) {
            elements.sessionHistory.innerHTML = '<div class="empty-state"><p>No sessions yet. Start practicing to see your history!</p></div>';
            return;
        }

        elements.sessionHistory.innerHTML = data.sessions.map(session => {
            const date = new Date(session.start_time).toLocaleDateString();
            const time = new Date(session.start_time).toLocaleTimeString();

            return `
                <div class="session-item">
                    <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem;">
                        <span style="font-weight: 600;">${date} at ${time}</span>
                        <span style="color: var(--color-accent-cyan); font-weight: 600;">${session.accuracy}%</span>
                    </div>
                    <div style="color: var(--color-text-muted); font-size: 0.875rem;">
                        ${session.words_correct}/${session.words_attempted} correct
                    </div>
                </div>
            `;
        }).join('');
    } catch (error) {
        console.error('Error loading session history:', error);
    }
}

async function updateHomeStats() {
    try {
        const [wordsResponse, sessionsResponse] = await Promise.all([
            fetch('/api/words'),
            fetch('/api/stats/sessions')
        ]);

        const wordsData = await wordsResponse.json();
        const sessionsData = await sessionsResponse.json();

        // Calculate stats
        const totalWords = wordsData.words.length;
        const masteredWords = wordsData.words.filter(w => w.is_mastered).length;
        const totalSessions = sessionsData.sessions.length;

        let overallAccuracy = 0;
        if (sessionsData.sessions.length > 0) {
            const totalAttempts = sessionsData.sessions.reduce((sum, s) => sum + s.words_attempted, 0);
            const totalCorrect = sessionsData.sessions.reduce((sum, s) => sum + s.words_correct, 0);
            overallAccuracy = totalAttempts > 0 ? ((totalCorrect / totalAttempts) * 100).toFixed(1) : 0;
        }

        elements.totalWords.textContent = totalWords;
        elements.wordsMastered.textContent = masteredWords;
        elements.totalSessions.textContent = totalSessions;
        elements.overallAccuracy.textContent = `${overallAccuracy}%`;
    } catch (error) {
        console.error('Error updating home stats:', error);
    }
}

// Modal Functions
function openAddWordsModal() {
    elements.addWordsModal.classList.add('active');
    elements.wordInput.value = '';
    elements.wordInput.focus();
}

function closeAddWordsModal() {
    elements.addWordsModal.classList.remove('active');
}

function closeResultsModal() {
    elements.resultsModal.classList.remove('active');
    switchView('home');
    loadHomeData();
}

async function confirmAddWords() {
    const text = elements.wordInput.value.trim();
    if (!text) return;

    const words = text.split('\n')
        .map(w => w.trim())
        .filter(w => w.length > 0);

    if (words.length === 0) return;

    try {
        const response = await fetch('/api/words/add', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ words })
        });

        const data = await response.json();

        if (data.success) {
            closeAddWordsModal();
            await loadHomeData();
        }
    } catch (error) {
        console.error('Error adding words:', error);
        alert('Error adding words. Please try again.');
    }
}

// Session Functions
async function startSession() {
    try {
        const response = await fetch('/api/session/start', {
            method: 'POST'
        });

        const data = await response.json();

        if (data.word_pool.length === 0) {
            alert(data.message || 'No words available for practice. Add some words first!');
            return;
        }

        state.sessionId = data.session_id;
        state.wordPool = data.word_pool;
        state.sessionStats = {
            wordsAttempted: state.wordPool.length,
            correct: 0,
            total: 0
        };

        switchView('session');
        updateSessionStats();
        await loadNextWord();
    } catch (error) {
        console.error('Error starting session:', error);
        alert('Error starting session. Please try again.');
    }
}

async function loadNextWord() {
    try {
        const response = await fetch(`/api/session/${state.sessionId}/next-word`);
        const data = await response.json();

        state.currentWord = data.word;

        // Clear input and feedback
        elements.spellingInput.value = '';
        elements.spellingInput.className = 'spelling-input';
        elements.feedbackSection.innerHTML = '';

        // Show phonetic breakdown if first time seeing word
        if (state.currentWord.first_seen) {
            displayPhonetic(state.currentWord.syllable_colors);
        } else {
            elements.phoneticDisplay.innerHTML = '';
        }

        // Auto-play word
        speakWord();

        // Focus input
        elements.spellingInput.focus();
    } catch (error) {
        console.error('Error loading next word:', error);
        // Session might be complete
        endSession();
    }
}

function displayPhonetic(syllableColors) {
    elements.phoneticDisplay.innerHTML = syllableColors.map((item, index) => {
        const separator = index < syllableColors.length - 1
            ? '<span class="phonetic-separator">-</span>'
            : '';
        return `<span class="phonetic-syllable" style="color: ${item.color}">${item.syllable}</span>${separator}`;
    }).join('');
}

function speakWord() {
    if (!state.currentWord) return;

    // Cancel any ongoing speech
    speechSynthesis.cancel();

    // Create utterance
    const utterance = new SpeechSynthesisUtterance(state.currentWord.word);
    utterance.rate = 0.8; // Slightly slower for clarity
    utterance.pitch = 1;
    utterance.volume = 1;

    // Speak
    speechSynthesis.speak(utterance);
}

async function submitAttempt() {
    const userInput = elements.spellingInput.value.trim();
    if (!userInput) return;

    try {
        const response = await fetch('/api/session/attempt', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                word_id: state.currentWord.id,
                session_id: state.sessionId,
                user_input: userInput
            })
        });

        const data = await response.json();

        // Update stats
        state.sessionStats.total++;
        if (data.is_correct) {
            state.sessionStats.correct++;
        }
        updateSessionStats();

        // Show feedback
        if (data.is_correct) {
            showCorrectFeedback(data);
            setTimeout(() => loadNextWord(), 1500);
        } else {
            showIncorrectFeedback(data);
        }
    } catch (error) {
        console.error('Error submitting attempt:', error);
    }
}

function showCorrectFeedback(data) {
    elements.spellingInput.classList.add('correct');
    elements.feedbackSection.className = 'feedback-section feedback-correct';
    elements.feedbackSection.innerHTML = `
        <div class="feedback-message">✓ Correct!</div>
        ${data.is_mastered ? '<div>🎉 Word Mastered!</div>' : ''}
    `;
}

function showIncorrectFeedback(data) {
    elements.spellingInput.classList.add('incorrect');
    elements.feedbackSection.className = 'feedback-section feedback-incorrect';
    elements.feedbackSection.innerHTML = `
        <div class="feedback-message">✗ Incorrect</div>
        <div style="margin-top: 1rem;">Correct spelling:</div>
    `;

    // Show phonetic breakdown with colors
    displayPhonetic(data.syllable_colors);

    // Clear input and allow retry
    setTimeout(() => {
        elements.spellingInput.value = '';
        elements.spellingInput.classList.remove('incorrect');
        elements.spellingInput.focus();
    }, 2000);
}

function updateSessionStats() {
    elements.sessionWordsCount.textContent = state.sessionStats.wordsAttempted;
    elements.sessionCorrect.textContent = state.sessionStats.correct;
    elements.sessionTotal.textContent = state.sessionStats.total;

    const accuracy = state.sessionStats.total > 0
        ? ((state.sessionStats.correct / state.sessionStats.total) * 100).toFixed(1)
        : 0;
    elements.sessionAccuracy.textContent = `${accuracy}%`;
}

async function endSession() {
    if (!state.sessionId) {
        switchView('home');
        return;
    }

    try {
        const response = await fetch(`/api/session/${state.sessionId}/end`, {
            method: 'POST'
        });

        const data = await response.json();

        // Show results modal
        elements.resultsContent.innerHTML = `
            <div class="results-summary">
                <h3>Great work!</h3>
                <div class="results-accuracy">${data.accuracy}%</div>
                <p>${data.correct_attempts} out of ${data.total_attempts} correct</p>
            </div>
            <div class="results-details">
                ${data.words_practiced.map(word => {
                    const wordAccuracy = word.attempts > 0
                        ? ((word.correct / word.attempts) * 100).toFixed(0)
                        : 0;
                    return `
                        <div class="result-detail">
                            <span>${word.word}</span>
                            <span>${word.correct}/${word.attempts} (${wordAccuracy}%)</span>
                        </div>
                    `;
                }).join('')}
            </div>
        `;

        elements.resultsModal.classList.add('active');

        // Reset session state
        state.sessionId = null;
        state.currentWord = null;
        state.sessionStats = {
            wordsAttempted: 0,
            correct: 0,
            total: 0
        };
    } catch (error) {
        console.error('Error ending session:', error);
        switchView('home');
        loadHomeData();
    }
}

// Initialize on load
document.addEventListener('DOMContentLoaded', init);
