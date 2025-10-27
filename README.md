# Spelling Practice Web App (Honeycomb)

A modern, interactive web application to help users practice frequently misspelled words with audio pronunciation and comprehensive statistics tracking.

## Features

- **Interactive Dashboard**: View your progress with beautiful stat cards showing total words, accuracy, practice sessions, and streaks
- **Easy Word Management**: Add multiple words at once by pasting them (one per line)
- **Audio Pronunciation**: Practice sessions use the browser's Web Speech API to pronounce words
- **Real-time Feedback**: Instant visual feedback on correct/incorrect spellings with smooth animations
- **Comprehensive Statistics**: Track per-word performance, session history, accuracy rates, and practice streaks
- **Beautiful UI**: Modern design with a dark blue and cyan color palette, smooth transitions, and micro-interactions

## Technology Stack

- **Backend**: FastAPI with SQLAlchemy ORM
- **Database**: SQLite (local database)
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Audio**: Web Speech API (browser-based text-to-speech)
- **Design**: Inter font family, CSS Grid/Flexbox, CSS animations

## Project Structure

```
honeycomb/
├── backend/
│   ├── __init__.py
│   ├── database.py          # SQLAlchemy database configuration
│   ├── models.py            # Database models (Word, Session, Attempt)
│   ├── schemas.py           # Pydantic validation schemas
│   └── main.py              # FastAPI application and routes
├── static/
│   ├── css/
│   │   └── styles.css       # Complete styling with dark blue/cyan theme
│   └── js/
│       ├── dashboard.js     # Dashboard functionality
│       └── session.js       # Practice session with Web Speech API
├── templates/
│   ├── index.html           # Dashboard page
│   └── session.html         # Practice session page
├── requirements.txt
├── README.md
└── spelling.db              # SQLite database (created on first run)
```

## Installation

1. **Clone or navigate to the project directory**:
   ```bash
   cd /Users/blenington/GitHub/honeycomb
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

1. **Start the FastAPI server**:
   ```bash
   uvicorn backend.main:app --reload
   ```

2. **Open your browser** and navigate to:
   ```
   http://localhost:8000
   ```

3. **Start practicing**:
   - Click "Add Words" to paste a list of words (one per line)
   - Click "Start Practice Session" to begin
   - Listen to the audio pronunciation and type the word
   - Review your stats on the dashboard

## Usage Guide

### Adding Words

1. Click the "Add Words" button on the dashboard
2. Paste your words into the textarea (one word per line)
3. Click "Add Words" to save them to the database
4. Duplicate words are automatically handled

### Practice Session

1. Click "Start Practice Session" from the dashboard
2. Click the audio button or wait for automatic playback
3. Type the word you heard in the input field
4. Press Enter or click "Submit" to check your answer
5. Get instant feedback and move to the next word
6. View your session results at the end

### Statistics

The dashboard displays:
- **Total Words**: Number of words in your practice list
- **Words Mastered**: Number of correctly spelled words
- **Overall Accuracy**: Your all-time accuracy percentage
- **Practice Sessions**: Total number of completed sessions
- **Current Streak**: Consecutive days with practice sessions
- **Best Streak**: Your longest practice streak

### Per-Word Statistics

Each word shows:
- Total attempts
- Correct attempts
- Accuracy percentage (color-coded: red < 50%, yellow 50-79%, green ≥ 80%)
- Last practiced date

## Design Details

### Color Palette
- **Dark Blue**: `#0a1929`, `#0f2744`, `#1e3a5f` (backgrounds, cards)
- **Cyan**: `#00d9ff`, `#00bcd4` (accents, CTAs, highlights)
- **Success**: `#00e676` (correct answers)
- **Error**: `#ff5252` (incorrect answers)

### Typography
- **Headings**: Inter (Google Fonts)
- **Body**: System font stack for optimal performance

### Animations
- Fade in/out transitions
- Slide up animations for cards
- Bounce effects for success states
- Shake animations for errors
- Smooth hover states with transforms
- Progress bar animations

## API Endpoints

### Words
- `GET /api/words` - Get all words
- `POST /api/words` - Add new words
- `DELETE /api/words/{word_id}` - Delete a word

### Sessions
- `POST /api/sessions` - Create a new session
- `GET /api/sessions` - Get session history
- `PATCH /api/sessions/{session_id}` - Update session

### Attempts
- `POST /api/attempts` - Record a spelling attempt

### Statistics
- `GET /api/stats` - Get overall statistics
- `GET /api/stats/words` - Get per-word statistics

## Browser Compatibility

The Web Speech API is supported in:
- Chrome/Edge (best support)
- Safari
- Firefox (limited support)

For the best experience, use Chrome or Edge.

## Development

### Running in Development Mode
```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### Database
The SQLite database (`spelling.db`) is automatically created on first run. To reset the database, simply delete the file and restart the application.

**Privacy Note**: The database file is excluded from version control via `.gitignore`. Your personal spelling words and practice statistics remain local and private.

## Future Enhancements

Potential features to add:
- Custom word lists/categories
- Import/export functionality
- Difficulty levels
- Timed challenges
- Multiplayer mode
- Mobile app version
- Voice input for answers
- Word definitions and usage examples

## License

This project is open source and available for personal and educational use.

---

**Happy Spelling Practice!** 📚✨
