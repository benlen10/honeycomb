from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional


class WordCreate(BaseModel):
    word: str


class WordsCreate(BaseModel):
    words: List[str]


class WordResponse(BaseModel):
    id: int
    word: str
    date_added: datetime

    class Config:
        from_attributes = True


class WordStats(BaseModel):
    word_id: int
    word: str
    total_attempts: int
    correct_attempts: int
    accuracy: float
    last_practiced: Optional[datetime]


class AttemptCreate(BaseModel):
    word_id: int
    user_input: str
    is_correct: bool


class AttemptResponse(BaseModel):
    id: int
    session_id: int
    word_id: int
    user_input: str
    is_correct: bool
    timestamp: datetime

    class Config:
        from_attributes = True


class SessionCreate(BaseModel):
    pass


class SessionUpdate(BaseModel):
    end_time: datetime
    total_words: int
    correct_count: int
    accuracy: float


class SessionResponse(BaseModel):
    id: int
    start_time: datetime
    end_time: Optional[datetime]
    total_words: int
    correct_count: int
    accuracy: float

    class Config:
        from_attributes = True


class OverallStats(BaseModel):
    total_words: int
    total_attempts: int
    total_correct: int
    overall_accuracy: float
    total_sessions: int
    current_streak: int
    best_streak: int
