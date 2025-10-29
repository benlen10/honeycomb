from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import random

import database
import phonetic
import spaced_repetition

# Initialize FastAPI app
app = FastAPI(title="Spelling Practice App")

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Initialize database on startup
database.init_db()


# Pydantic models for request/response
class WordInput(BaseModel):
    words: List[str]


class AttemptInput(BaseModel):
    word_id: int
    session_id: int
    user_input: str


class SessionResponse(BaseModel):
    session_id: int
    word_pool: List[dict]


# Global session state (in production, use proper session management)
active_sessions = {}


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    """Serve the main application page."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/words/add")
async def add_words(word_input: WordInput):
    """
    Add new words to the database.

    Accepts a list of words and generates phonetic breakdowns for each.
    """
    if not word_input.words:
        raise HTTPException(status_code=400, detail="No words provided")

    # Process each word and generate phonetic breakdown
    words_with_phonetics = []
    for word in word_input.words:
        word = word.strip()
        if not word:
            continue

        phonetic_breakdown = phonetic.get_phonetic_breakdown(word)
        words_with_phonetics.append({
            'word': word,
            'phonetic_breakdown': phonetic_breakdown
        })

    # Add to database
    added_count = database.add_words(words_with_phonetics)

    return {
        "success": True,
        "added_count": added_count,
        "total_submitted": len(word_input.words)
    }


@app.get("/api/words")
async def get_words():
    """Get all words with their statistics."""
    words = database.get_all_words()

    # Add colored syllables for each word
    for word in words:
        syllable_data = phonetic.get_syllable_colors(word['phonetic_breakdown'])
        word['syllable_colors'] = syllable_data

    return {"words": words}


@app.post("/api/session/start")
async def start_session():
    """
    Start a new practice session.

    Returns initial word pool (3 words that need review or are new).
    """
    session_id = database.create_session()

    # Get words that need review or haven't been mastered
    all_words = database.get_all_words()

    # Filter for words that need practice
    words_needing_practice = []
    for word in all_words:
        stats = database.get_word_stats(word['id'])

        # Include if: not mastered, or needs review (spaced repetition), or newly added
        if not stats['is_mastered']:
            words_needing_practice.append(word)
        elif stats['next_review'] and datetime.fromisoformat(stats['next_review']) <= datetime.now():
            words_needing_practice.append(word)

    # If no words need practice, suggest adding more
    if not words_needing_practice:
        return {
            "session_id": session_id,
            "word_pool": [],
            "message": "No words need practice! Add more words to get started."
        }

    # Determine pool size based on mastery status
    # Start with 3 words, expand as words are mastered
    unmastered_count = len([w for w in words_needing_practice if not database.get_word_stats(w['id'])['is_mastered']])

    # Calculate how many words should be in pool based on mastery
    if unmastered_count <= 3:
        pool_size = 3
    elif unmastered_count <= 6:
        pool_size = 6
    else:
        pool_size = min(unmastered_count, 9)  # Cap at 9 for now

    # Select words for the pool (prioritize least practiced first)
    words_needing_practice.sort(key=lambda w: database.get_word_stats(w['id'])['total_attempts'])
    word_pool = words_needing_practice[:pool_size]

    # Add colored syllables
    for word in word_pool:
        syllable_data = phonetic.get_syllable_colors(word['phonetic_breakdown'])
        word['syllable_colors'] = syllable_data

    # Store session state
    active_sessions[session_id] = {
        'word_pool': [w['id'] for w in word_pool],
        'current_word_index': 0,
        'word_queue': []
    }

    return {
        "session_id": session_id,
        "word_pool": word_pool
    }


@app.get("/api/session/{session_id}/next-word")
async def get_next_word(session_id: int):
    """
    Get the next word in the session.

    Uses intelligent ordering to ensure proper spacing and mastery tracking.
    """
    if session_id not in active_sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    session = active_sessions[session_id]

    # If queue is empty, shuffle the pool
    if not session['word_queue']:
        session['word_queue'] = session['word_pool'].copy()
        random.shuffle(session['word_queue'])

    # Get next word from queue
    word_id = session['word_queue'].pop(0)

    # Get word details
    all_words = database.get_all_words()
    word = next((w for w in all_words if w['id'] == word_id), None)

    if not word:
        raise HTTPException(status_code=404, detail="Word not found")

    # Add colored syllables
    syllable_data = phonetic.get_syllable_colors(word['phonetic_breakdown'])
    word['syllable_colors'] = syllable_data

    return {"word": word}


@app.post("/api/session/attempt")
async def submit_attempt(attempt: AttemptInput):
    """
    Submit a spelling attempt for a word.

    Returns whether the attempt was correct and updates statistics.
    """
    # Get the word
    all_words = database.get_all_words()
    word = next((w for w in all_words if w['id'] == attempt.word_id), None)

    if not word:
        raise HTTPException(status_code=404, detail="Word not found")

    # Check if correct (case-insensitive)
    is_correct = attempt.user_input.strip().lower() == word['word'].lower()

    # Record the attempt
    database.record_attempt(attempt.word_id, attempt.session_id, attempt.user_input, is_correct)

    # Get updated stats
    stats = database.get_word_stats(attempt.word_id)

    # If incorrect, add word back to queue for re-attempt
    if not is_correct and attempt.session_id in active_sessions:
        session = active_sessions[attempt.session_id]
        # Insert back into queue (not immediately, but after 1-2 other words)
        insert_position = min(2, len(session['word_queue']))
        session['word_queue'].insert(insert_position, attempt.word_id)

    # Calculate if word is mastered
    is_mastered = spaced_repetition.calculate_mastery(
        stats['total_attempts'],
        stats['correct_attempts'],
        min_attempts=5,
        threshold=0.8
    )

    # Update spaced repetition if mastered
    if is_mastered and not stats['is_mastered']:
        # Get recent attempts for quality calculation
        session_attempts = database.get_session_attempts(attempt.session_id)
        recent_attempts = [a['is_correct'] for a in session_attempts if a['word_id'] == attempt.word_id]
        quality = spaced_repetition.get_quality_from_accuracy(is_correct, recent_attempts)

        next_review, ease_factor, interval = spaced_repetition.calculate_next_review(
            stats['ease_factor'],
            stats['interval'],
            quality
        )

        database.update_word_spaced_repetition(
            attempt.word_id,
            next_review,
            ease_factor,
            interval,
            is_mastered=True
        )

        # Check if we should expand the pool
        if attempt.session_id in active_sessions:
            expand_pool_if_needed(attempt.session_id)

    elif not is_mastered and stats['total_attempts'] >= 5:
        # Update spaced repetition even if not mastered
        recent_attempts = []
        quality = 0 if not is_correct else 3

        next_review, ease_factor, interval = spaced_repetition.calculate_next_review(
            stats['ease_factor'],
            stats['interval'],
            quality
        )

        database.update_word_spaced_repetition(
            attempt.word_id,
            next_review,
            ease_factor,
            interval,
            is_mastered=False
        )

    # Return result with phonetic breakdown if incorrect
    result = {
        "is_correct": is_correct,
        "correct_word": word['word'],
        "phonetic_breakdown": word['phonetic_breakdown'],
        "syllable_colors": phonetic.get_syllable_colors(word['phonetic_breakdown']),
        "is_mastered": is_mastered,
        "accuracy": stats['correct_attempts'] / stats['total_attempts'] if stats['total_attempts'] > 0 else 0,
        "total_attempts": stats['total_attempts']
    }

    return result


def expand_pool_if_needed(session_id: int):
    """Check if we should add 3 more words to the pool based on mastery."""
    if session_id not in active_sessions:
        return

    session = active_sessions[session_id]
    current_pool = session['word_pool']

    # Check mastery status of current pool
    mastered_count = 0
    for word_id in current_pool:
        stats = database.get_word_stats(word_id)
        if stats and stats['is_mastered']:
            mastered_count += 1

    # If most words are mastered, expand pool
    mastery_threshold = len(current_pool) * 0.7  # 70% of pool mastered

    if mastered_count >= mastery_threshold:
        # Get words not in current pool
        all_words = database.get_all_words()
        available_words = [
            w for w in all_words
            if w['id'] not in current_pool and not database.get_word_stats(w['id'])['is_mastered']
        ]

        # Add up to 3 new words
        available_words.sort(key=lambda w: database.get_word_stats(w['id'])['total_attempts'])
        new_words = available_words[:3]

        for word in new_words:
            session['word_pool'].append(word['id'])


@app.post("/api/session/{session_id}/end")
async def end_session(session_id: int):
    """End a practice session and return statistics."""
    database.end_session(session_id)

    # Get session stats
    attempts = database.get_session_attempts(session_id)

    # Calculate statistics
    total_words = len(set(a['word_id'] for a in attempts))
    total_attempts = len(attempts)
    correct_attempts = sum(1 for a in attempts if a['is_correct'])
    accuracy = (correct_attempts / total_attempts * 100) if total_attempts > 0 else 0

    # Get words practiced
    words_practiced = {}
    for attempt in attempts:
        word_id = attempt['word_id']
        if word_id not in words_practiced:
            words_practiced[word_id] = {
                'word': attempt['word'],
                'attempts': 0,
                'correct': 0
            }
        words_practiced[word_id]['attempts'] += 1
        if attempt['is_correct']:
            words_practiced[word_id]['correct'] += 1

    # Clean up session state
    if session_id in active_sessions:
        del active_sessions[session_id]

    return {
        "session_id": session_id,
        "total_words": total_words,
        "total_attempts": total_attempts,
        "correct_attempts": correct_attempts,
        "accuracy": round(accuracy, 1),
        "words_practiced": list(words_practiced.values())
    }


@app.get("/api/stats/sessions")
async def get_session_history():
    """Get recent session history."""
    sessions = database.get_session_history(limit=10)

    # Format timestamps
    for session in sessions:
        if session['start_time']:
            session['start_time'] = session['start_time']
        if session['end_time']:
            session['end_time'] = session['end_time']
        if session['words_attempted'] > 0:
            session['accuracy'] = round((session['words_correct'] / session['words_attempted']) * 100, 1)
        else:
            session['accuracy'] = 0

    return {"sessions": sessions}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
