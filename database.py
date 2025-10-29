import sqlite3
from datetime import datetime
from typing import List, Dict, Optional
import json

DATABASE_NAME = "spelling_practice.db"


def get_db_connection():
    """Get a connection to the SQLite database."""
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database with required tables."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Words table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            word TEXT NOT NULL UNIQUE,
            phonetic_breakdown TEXT NOT NULL,
            date_added TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Sessions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            end_time TIMESTAMP,
            words_attempted INTEGER DEFAULT 0,
            words_correct INTEGER DEFAULT 0
        )
    """)

    # Attempts table (detailed record of each attempt)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            word_id INTEGER NOT NULL,
            session_id INTEGER NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            user_input TEXT NOT NULL,
            is_correct BOOLEAN NOT NULL,
            FOREIGN KEY (word_id) REFERENCES words (id),
            FOREIGN KEY (session_id) REFERENCES sessions (id)
        )
    """)

    # Word stats table (for spaced repetition and mastery tracking)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS word_stats (
            word_id INTEGER PRIMARY KEY,
            total_attempts INTEGER DEFAULT 0,
            correct_attempts INTEGER DEFAULT 0,
            last_reviewed TIMESTAMP,
            next_review TIMESTAMP,
            ease_factor REAL DEFAULT 2.5,
            interval INTEGER DEFAULT 0,
            is_mastered BOOLEAN DEFAULT 0,
            first_seen BOOLEAN DEFAULT 1,
            FOREIGN KEY (word_id) REFERENCES words (id)
        )
    """)

    conn.commit()
    conn.close()


def add_words(words_with_phonetics: List[Dict[str, str]]) -> int:
    """Add multiple words to the database.

    Args:
        words_with_phonetics: List of dicts with 'word' and 'phonetic_breakdown' keys

    Returns:
        Number of words successfully added
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    added_count = 0

    for item in words_with_phonetics:
        try:
            cursor.execute(
                "INSERT INTO words (word, phonetic_breakdown) VALUES (?, ?)",
                (item['word'].lower(), item['phonetic_breakdown'])
            )
            word_id = cursor.lastrowid

            # Initialize word stats
            cursor.execute(
                "INSERT INTO word_stats (word_id) VALUES (?)",
                (word_id,)
            )
            added_count += 1
        except sqlite3.IntegrityError:
            # Word already exists, skip
            continue

    conn.commit()
    conn.close()
    return added_count


def get_all_words() -> List[Dict]:
    """Get all words with their stats."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT w.id, w.word, w.phonetic_breakdown, w.date_added,
               ws.total_attempts, ws.correct_attempts, ws.is_mastered,
               ws.next_review, ws.first_seen
        FROM words w
        LEFT JOIN word_stats ws ON w.id = ws.word_id
        ORDER BY w.date_added DESC
    """)

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def create_session() -> int:
    """Create a new practice session.

    Returns:
        Session ID
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO sessions (start_time) VALUES (?)", (datetime.now(),))
    session_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return session_id


def end_session(session_id: int):
    """End a practice session."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE sessions SET end_time = ? WHERE id = ?",
        (datetime.now(), session_id)
    )
    conn.commit()
    conn.close()


def record_attempt(word_id: int, session_id: int, user_input: str, is_correct: bool):
    """Record a spelling attempt."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Record the attempt
    cursor.execute(
        """INSERT INTO attempts (word_id, session_id, user_input, is_correct, timestamp)
           VALUES (?, ?, ?, ?, ?)""",
        (word_id, session_id, user_input, is_correct, datetime.now())
    )

    # Update word stats
    cursor.execute(
        """UPDATE word_stats
           SET total_attempts = total_attempts + 1,
               correct_attempts = correct_attempts + ?,
               last_reviewed = ?,
               first_seen = 0
           WHERE word_id = ?""",
        (1 if is_correct else 0, datetime.now(), word_id)
    )

    # Update session stats
    cursor.execute(
        """UPDATE sessions
           SET words_attempted = words_attempted + 1,
               words_correct = words_correct + ?
           WHERE id = ?""",
        (1 if is_correct else 0, session_id)
    )

    conn.commit()
    conn.close()


def update_word_spaced_repetition(word_id: int, next_review: datetime, ease_factor: float, interval: int, is_mastered: bool):
    """Update spaced repetition parameters for a word."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """UPDATE word_stats
           SET next_review = ?, ease_factor = ?, interval = ?, is_mastered = ?
           WHERE word_id = ?""",
        (next_review, ease_factor, interval, is_mastered, word_id)
    )

    conn.commit()
    conn.close()


def get_word_stats(word_id: int) -> Optional[Dict]:
    """Get stats for a specific word."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """SELECT * FROM word_stats WHERE word_id = ?""",
        (word_id,)
    )

    row = cursor.fetchone()
    conn.close()

    return dict(row) if row else None


def get_session_history(limit: int = 10) -> List[Dict]:
    """Get recent session history."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """SELECT id, start_time, end_time, words_attempted, words_correct
           FROM sessions
           WHERE end_time IS NOT NULL
           ORDER BY start_time DESC
           LIMIT ?""",
        (limit,)
    )

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def get_session_attempts(session_id: int) -> List[Dict]:
    """Get all attempts for a specific session."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """SELECT a.*, w.word, w.phonetic_breakdown
           FROM attempts a
           JOIN words w ON a.word_id = w.id
           WHERE a.session_id = ?
           ORDER BY a.timestamp""",
        (session_id,)
    )

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]
