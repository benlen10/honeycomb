// Practice Session functionality with Web Speech API
class PracticeSession {
    constructor() {
        this.words = [];
        this.currentIndex = 0;
        this.sessionId = null;
        this.correctCount = 0;
        this.incorrectCount = 0;
        this.currentWord = null;

        // Speech synthesis
        this.synth = window.speechSynthesis;
        this.utterance = null;

        // DOM elements
        this.loadingState = document.getElementById('loadingState');
        this.noWordsState = document.getElementById('noWordsState');
        this.practiceContent = document.getElementById('practiceContent');
        this.completedState = document.getElementById('completedState');

        this.playAudioBtn = document.getElementById('playAudioBtn');
        this.spellingInput = document.getElementById('spellingInput');
        this.submitBtn = document.getElementById('submitBtn');
        this.skipBtn = document.getElementById('skipBtn');
        this.feedback = document.getElementById('feedback');

        this.currentWordNumber = document.getElementById('currentWordNumber');
        this.totalWordsCount = document.getElementById('totalWordsCount');
        this.progressElement = document.getElementById('progress');
        this.correctElement = document.getElementById('correct');
        this.incorrectElement = document.getElementById('incorrect');
        this.sessionAccuracyElement = document.getElementById('sessionAccuracy');
        this.progressBar = document.getElementById('progressBar');

        this.init();
    }

    async init() {
        await this.loadWords();
        if (this.words.length > 0) {
            await this.createSession();
            this.attachEventListeners();
            this.startPractice();
        }
    }

    async loadWords() {
        try {
            const response = await fetch('/api/words');
            this.words = await response.json();

            if (this.words.length === 0) {
                this.showNoWordsState();
            }
        } catch (error) {
            console.error('Error loading words:', error);
            alert('Failed to load words. Please try again.');
        }
    }

    async createSession() {
        try {
            const response = await fetch('/api/sessions', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
            });

            if (response.ok) {
                const session = await response.json();
                this.sessionId = session.id;
            } else {
                throw new Error('Failed to create session');
            }
        } catch (error) {
            console.error('Error creating session:', error);
            alert('Failed to create session. Please try again.');
        }
    }

    showNoWordsState() {
        this.loadingState.style.display = 'none';
        this.noWordsState.style.display = 'block';
    }

    startPractice() {
        this.loadingState.style.display = 'none';
        this.practiceContent.style.display = 'block';
        this.totalWordsCount.textContent = this.words.length;
        this.updateStats();
        this.loadCurrentWord();
    }

    attachEventListeners() {
        this.playAudioBtn.addEventListener('click', () => this.speakWord());
        this.submitBtn.addEventListener('click', () => this.submitAnswer());
        this.skipBtn.addEventListener('click', () => this.skipWord());

        // Enter to submit
        this.spellingInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.submitAnswer();
            }
        });

        // Practice again button
        const practiceAgainBtn = document.getElementById('practiceAgainBtn');
        if (practiceAgainBtn) {
            practiceAgainBtn.addEventListener('click', () => {
                window.location.reload();
            });
        }
    }

    loadCurrentWord() {
        if (this.currentIndex >= this.words.length) {
            this.completeSession();
            return;
        }

        this.currentWord = this.words[this.currentIndex];
        this.currentWordNumber.textContent = this.currentIndex + 1;
        this.spellingInput.value = '';
        this.feedback.textContent = '';
        this.feedback.className = 'feedback';
        this.spellingInput.focus();

        // Automatically speak the word when loaded
        setTimeout(() => this.speakWord(), 500);
    }

    speakWord() {
        if (!this.currentWord) return;

        // Cancel any ongoing speech
        this.synth.cancel();

        // Create new utterance
        this.utterance = new SpeechSynthesisUtterance(this.currentWord.word);
        this.utterance.rate = 0.8; // Slightly slower for clarity
        this.utterance.pitch = 1;
        this.utterance.volume = 1;

        // Get available voices and prefer English voices
        const voices = this.synth.getVoices();
        const englishVoice = voices.find(voice => voice.lang.startsWith('en-'));
        if (englishVoice) {
            this.utterance.voice = englishVoice;
        }

        // Add visual feedback
        this.playAudioBtn.style.transform = 'scale(0.9)';
        setTimeout(() => {
            this.playAudioBtn.style.transform = 'scale(1)';
        }, 200);

        this.synth.speak(this.utterance);
    }

    async submitAnswer() {
        const userInput = this.spellingInput.value.trim().toLowerCase();

        if (!userInput) {
            this.feedback.textContent = 'Please type your answer';
            this.feedback.className = 'feedback incorrect';
            return;
        }

        const correctWord = this.currentWord.word.toLowerCase();
        const isCorrect = userInput === correctWord;

        // Update counts
        if (isCorrect) {
            this.correctCount++;
            this.feedback.textContent = '✓ Correct!';
            this.feedback.className = 'feedback correct';
        } else {
            this.incorrectCount++;
            this.feedback.textContent = `✗ Incorrect. The correct spelling is: ${this.currentWord.word}`;
            this.feedback.className = 'feedback incorrect';
        }

        // Record attempt
        await this.recordAttempt(userInput, isCorrect);

        // Update stats
        this.updateStats();

        // Disable input temporarily
        this.spellingInput.disabled = true;
        this.submitBtn.disabled = true;

        // Move to next word after delay
        setTimeout(() => {
            this.spellingInput.disabled = false;
            this.submitBtn.disabled = false;
            this.currentIndex++;
            this.loadCurrentWord();
        }, 2000);
    }

    skipWord() {
        // Record as incorrect with empty input
        this.incorrectCount++;
        this.recordAttempt('', false);
        this.updateStats();

        this.currentIndex++;
        this.loadCurrentWord();
    }

    async recordAttempt(userInput, isCorrect) {
        if (!this.sessionId || !this.currentWord) return;

        try {
            await fetch(`/api/attempts?session_id=${this.sessionId}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    word_id: this.currentWord.id,
                    user_input: userInput,
                    is_correct: isCorrect,
                }),
            });
        } catch (error) {
            console.error('Error recording attempt:', error);
        }
    }

    updateStats() {
        const total = this.correctCount + this.incorrectCount;
        const accuracy = total > 0 ? Math.round((this.correctCount / total) * 100) : 0;

        this.progressElement.textContent = `${this.currentIndex} / ${this.words.length}`;
        this.correctElement.textContent = this.correctCount;
        this.incorrectElement.textContent = this.incorrectCount;
        this.sessionAccuracyElement.textContent = `${accuracy}%`;

        // Update progress bar
        const progressPercent = (this.currentIndex / this.words.length) * 100;
        this.progressBar.style.width = `${progressPercent}%`;
    }

    async completeSession() {
        const total = this.correctCount + this.incorrectCount;
        const accuracy = total > 0 ? Math.round((this.correctCount / total) * 100) : 0;

        // Update session in backend
        try {
            await fetch(`/api/sessions/${this.sessionId}`, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    end_time: new Date().toISOString(),
                    total_words: total,
                    correct_count: this.correctCount,
                    accuracy: accuracy,
                }),
            });
        } catch (error) {
            console.error('Error updating session:', error);
        }

        // Show completion state
        this.practiceContent.style.display = 'none';
        this.completedState.style.display = 'block';

        document.getElementById('finalTotal').textContent = total;
        document.getElementById('finalCorrect').textContent = this.correctCount;
        document.getElementById('finalAccuracy').textContent = `${accuracy}%`;

        // Update progress bar to 100%
        this.progressBar.style.width = '100%';
    }
}

// Initialize voices when they're loaded
if (typeof speechSynthesis !== 'undefined' && speechSynthesis.onvoiceschanged !== undefined) {
    speechSynthesis.onvoiceschanged = () => {
        speechSynthesis.getVoices();
    };
}

// Initialize session when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new PracticeSession();
});
