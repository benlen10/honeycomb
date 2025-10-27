from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from fastapi.requests import Request
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from datetime import datetime, timedelta

from backend.database import engine, get_db, Base
from backend.models import Word, Session as SessionModel, Attempt
from backend.schemas import (
    WordCreate,
    WordsCreate,
    WordResponse,
    WordStats,
    AttemptCreate,
    AttemptResponse,
    SessionCreate,
    SessionUpdate,
    SessionResponse,
    OverallStats,
)

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Spelling Practice App")

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# HTML Routes
@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/session", response_class=HTMLResponse)
async def session_page(request: Request):
    return templates.TemplateResponse("session.html", {"request": request})


# API Routes - Words
@app.get("/api/words", response_model=List[WordResponse])
def get_words(db: Session = Depends(get_db)):
    words = db.query(Word).order_by(Word.date_added.desc()).all()
    return words


@app.post("/api/words", response_model=List[WordResponse])
def add_words(words_data: WordsCreate, db: Session = Depends(get_db)):
    added_words = []
    for word_text in words_data.words:
        word_text = word_text.strip().lower()
        if not word_text:
            continue

        # Check if word already exists
        existing_word = db.query(Word).filter(Word.word == word_text).first()
        if not existing_word:
            new_word = Word(word=word_text)
            db.add(new_word)
            db.commit()
            db.refresh(new_word)
            added_words.append(new_word)
        else:
            added_words.append(existing_word)

    return added_words


@app.delete("/api/words/{word_id}")
def delete_word(word_id: int, db: Session = Depends(get_db)):
    word = db.query(Word).filter(Word.id == word_id).first()
    if not word:
        raise HTTPException(status_code=404, detail="Word not found")

    db.delete(word)
    db.commit()
    return {"message": "Word deleted successfully"}


# API Routes - Sessions
@app.post("/api/sessions", response_model=SessionResponse)
def create_session(db: Session = Depends(get_db)):
    new_session = SessionModel()
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    return new_session


@app.patch("/api/sessions/{session_id}", response_model=SessionResponse)
def update_session(session_id: int, session_data: SessionUpdate, db: Session = Depends(get_db)):
    session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    session.end_time = session_data.end_time
    session.total_words = session_data.total_words
    session.correct_count = session_data.correct_count
    session.accuracy = session_data.accuracy

    db.commit()
    db.refresh(session)
    return session


@app.get("/api/sessions", response_model=List[SessionResponse])
def get_sessions(limit: int = 10, db: Session = Depends(get_db)):
    sessions = db.query(SessionModel).order_by(SessionModel.start_time.desc()).limit(limit).all()
    return sessions


# API Routes - Attempts
@app.post("/api/attempts", response_model=AttemptResponse)
def create_attempt(attempt_data: AttemptCreate, session_id: int, db: Session = Depends(get_db)):
    new_attempt = Attempt(
        session_id=session_id,
        word_id=attempt_data.word_id,
        user_input=attempt_data.user_input,
        is_correct=attempt_data.is_correct,
    )
    db.add(new_attempt)
    db.commit()
    db.refresh(new_attempt)
    return new_attempt


# API Routes - Statistics
@app.get("/api/stats", response_model=OverallStats)
def get_overall_stats(db: Session = Depends(get_db)):
    total_words = db.query(Word).count()
    total_attempts = db.query(Attempt).count()
    total_correct = db.query(Attempt).filter(Attempt.is_correct == True).count()
    overall_accuracy = (total_correct / total_attempts * 100) if total_attempts > 0 else 0
    total_sessions = db.query(SessionModel).filter(SessionModel.end_time.isnot(None)).count()

    # Calculate streaks (consecutive days with sessions)
    sessions = db.query(SessionModel).filter(SessionModel.end_time.isnot(None)).order_by(SessionModel.end_time.desc()).all()

    current_streak = 0
    best_streak = 0
    temp_streak = 0

    if sessions:
        session_dates = [s.end_time.date() for s in sessions]
        unique_dates = sorted(set(session_dates), reverse=True)

        # Current streak
        today = datetime.utcnow().date()
        if unique_dates and (unique_dates[0] == today or unique_dates[0] == today - timedelta(days=1)):
            current_streak = 1
            for i in range(1, len(unique_dates)):
                if unique_dates[i] == unique_dates[i-1] - timedelta(days=1):
                    current_streak += 1
                else:
                    break

        # Best streak
        temp_streak = 1
        best_streak = 1
        for i in range(1, len(unique_dates)):
            if unique_dates[i] == unique_dates[i-1] - timedelta(days=1):
                temp_streak += 1
                best_streak = max(best_streak, temp_streak)
            else:
                temp_streak = 1

    return OverallStats(
        total_words=total_words,
        total_attempts=total_attempts,
        total_correct=total_correct,
        overall_accuracy=round(overall_accuracy, 1),
        total_sessions=total_sessions,
        current_streak=current_streak,
        best_streak=best_streak,
    )


@app.get("/api/stats/words", response_model=List[WordStats])
def get_word_stats(db: Session = Depends(get_db)):
    words = db.query(Word).all()
    word_stats = []

    for word in words:
        attempts = db.query(Attempt).filter(Attempt.word_id == word.id).all()
        total_attempts = len(attempts)
        correct_attempts = sum(1 for a in attempts if a.is_correct)
        accuracy = (correct_attempts / total_attempts * 100) if total_attempts > 0 else 0
        last_practiced = max([a.timestamp for a in attempts]) if attempts else None

        word_stats.append(WordStats(
            word_id=word.id,
            word=word.word,
            total_attempts=total_attempts,
            correct_attempts=correct_attempts,
            accuracy=round(accuracy, 1),
            last_practiced=last_practiced,
        ))

    # Sort by accuracy (lowest first) to show words that need practice
    word_stats.sort(key=lambda x: (x.total_attempts == 0, x.accuracy))

    return word_stats
