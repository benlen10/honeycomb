from datetime import datetime, timedelta
from typing import Tuple


def calculate_mastery(total_attempts: int, correct_attempts: int, min_attempts: int = 5, threshold: float = 0.8) -> bool:
    """
    Determine if a word is mastered based on accuracy threshold.

    Args:
        total_attempts: Total number of attempts for the word
        correct_attempts: Number of correct attempts
        min_attempts: Minimum attempts required to evaluate mastery (default: 5)
        threshold: Accuracy threshold for mastery (default: 0.8 = 80%)

    Returns:
        True if word is mastered, False otherwise
    """
    if total_attempts < min_attempts:
        return False

    accuracy = correct_attempts / total_attempts
    return accuracy >= threshold


def calculate_next_review(
    current_ease_factor: float,
    current_interval: int,
    quality: int
) -> Tuple[datetime, float, int]:
    """
    Calculate next review date using SM-2 spaced repetition algorithm.

    Args:
        current_ease_factor: Current ease factor (starts at 2.5)
        current_interval: Current interval in days (starts at 0)
        quality: Quality of recall (0-5)
                 0-2: incorrect
                 3: correct with difficulty
                 4: correct with hesitation
                 5: perfect recall

    Returns:
        Tuple of (next_review_date, new_ease_factor, new_interval)
    """
    # Update ease factor based on quality
    new_ease_factor = current_ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))

    # Ensure ease factor doesn't go below 1.3
    if new_ease_factor < 1.3:
        new_ease_factor = 1.3

    # Calculate new interval
    if quality < 3:
        # Incorrect answer - reset interval to 0 (review soon)
        new_interval = 0
    else:
        if current_interval == 0:
            new_interval = 1
        elif current_interval == 1:
            new_interval = 6
        else:
            new_interval = round(current_interval * new_ease_factor)

    # Calculate next review date
    next_review = datetime.now() + timedelta(days=new_interval)

    return next_review, new_ease_factor, new_interval


def get_quality_from_accuracy(is_correct: bool, recent_attempts: list) -> int:
    """
    Determine quality score (0-5) based on current correctness and recent performance.

    Args:
        is_correct: Whether the current attempt was correct
        recent_attempts: List of recent attempt results (boolean)

    Returns:
        Quality score from 0-5
    """
    if not is_correct:
        return 0

    # If correct, determine quality based on recent performance
    if len(recent_attempts) < 3:
        return 4  # Default to "correct with hesitation" if not enough data

    # Calculate recent accuracy
    recent_correct = sum(1 for attempt in recent_attempts[-5:] if attempt)
    recent_total = len(recent_attempts[-5:])
    recent_accuracy = recent_correct / recent_total

    if recent_accuracy >= 0.9:
        return 5  # Perfect recall
    elif recent_accuracy >= 0.7:
        return 4  # Correct with hesitation
    else:
        return 3  # Correct with difficulty
