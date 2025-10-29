import nltk
from typing import List, Optional
import re

# Download CMU dictionary on first run
try:
    from nltk.corpus import cmudict
    d = cmudict.dict()
except LookupError:
    nltk.download('cmudict')
    from nltk.corpus import cmudict
    d = cmudict.dict()


def get_phonetic_breakdown(word: str) -> str:
    """
    Get phonetic breakdown of a word using CMU Pronouncing Dictionary.

    Args:
        word: The word to break down

    Returns:
        Phonetic breakdown with syllables separated by ' - '
        Example: "unfortunately" -> "UN - FOR - TU - NATE - LY"
    """
    word_lower = word.lower()

    # Try to get pronunciation from CMU dict
    pronunciations = d.get(word_lower, None)

    if pronunciations:
        # Use the first pronunciation
        phones = pronunciations[0]

        # Convert phonemes to syllables
        syllables = phones_to_syllables(phones)

        # Convert back to letters for display
        return format_syllables(word, syllables)
    else:
        # Fallback to simple syllable splitting if word not in CMU dict
        return fallback_syllabify(word)


def phones_to_syllables(phones: List[str]) -> List[List[str]]:
    """
    Convert phoneme list to syllable groupings.

    Args:
        phones: List of phonemes from CMU dict

    Returns:
        List of syllables, each syllable is a list of phonemes
    """
    syllables = []
    current_syllable = []

    for phone in phones:
        current_syllable.append(phone)

        # Check if this phoneme has stress marker (vowels have stress: 0, 1, or 2)
        if any(char.isdigit() for char in phone):
            # This is a vowel (nucleus of syllable), end the syllable
            syllables.append(current_syllable)
            current_syllable = []

    # Add any remaining consonants to the last syllable
    if current_syllable and syllables:
        syllables[-1].extend(current_syllable)
    elif current_syllable:
        syllables.append(current_syllable)

    return syllables


def format_syllables(word: str, syllables: List[List[str]]) -> str:
    """
    Format syllables for display using original word spelling.

    This attempts to map phoneme syllables back to letter groupings.

    Args:
        word: Original word
        syllables: List of phoneme syllables

    Returns:
        Formatted string like "UN - FOR - TU - NATE - LY"
    """
    # For simplicity, use fallback syllabification
    # Mapping phonemes back to exact letters is complex
    return fallback_syllabify(word)


def fallback_syllabify(word: str) -> str:
    """
    Simple fallback syllabification based on common English patterns.

    Args:
        word: Word to syllabify

    Returns:
        Syllabified word with ' - ' separators
    """
    word = word.upper()

    # Common prefixes and suffixes
    prefixes = ['UN', 'RE', 'IN', 'DIS', 'EN', 'NON', 'PRE', 'POST', 'ANTI', 'DE', 'OVER', 'MIS', 'SUB', 'INTER', 'FORE', 'SUPER', 'TRANS', 'SEMI', 'UNDER', 'AUTO']
    suffixes = ['LY', 'ED', 'ING', 'TION', 'SION', 'NESS', 'MENT', 'FUL', 'LESS', 'ABLE', 'IBLE', 'AL', 'OUS', 'IVE', 'ER', 'EST', 'ISH', 'ITY', 'SHIP', 'WARD']

    # Try to identify prefix
    prefix_match = None
    for prefix in prefixes:
        if word.startswith(prefix) and len(word) > len(prefix):
            prefix_match = prefix
            break

    # Try to identify suffix
    suffix_match = None
    for suffix in suffixes:
        if word.endswith(suffix) and len(word) > len(suffix):
            suffix_match = suffix
            break

    # Build syllable breakdown
    parts = []

    remaining = word
    if prefix_match:
        parts.append(prefix_match)
        remaining = remaining[len(prefix_match):]

    # Split remaining by vowel groups (simple heuristic)
    if remaining:
        if suffix_match and remaining.endswith(suffix_match):
            core = remaining[:-len(suffix_match)]
            if core:
                # Split core into chunks
                core_parts = split_by_vowels(core)
                parts.extend(core_parts)
            parts.append(suffix_match)
        else:
            parts.extend(split_by_vowels(remaining))

    return ' - '.join(parts) if parts else word


def split_by_vowels(text: str) -> List[str]:
    """
    Split text into chunks based on vowel patterns.

    Args:
        text: Text to split

    Returns:
        List of text chunks
    """
    if not text:
        return []

    vowels = set('AEIOU')
    chunks = []
    current = ''

    i = 0
    while i < len(text):
        current += text[i]

        # If we hit a vowel and there's more text
        if text[i] in vowels:
            # Look ahead for consonant cluster
            j = i + 1
            while j < len(text) and text[j] not in vowels:
                j += 1

            # Add consonants until next vowel
            consonant_cluster = text[i+1:j]

            if consonant_cluster:
                # Split consonant cluster (usually after first consonant)
                if len(consonant_cluster) == 1:
                    current += consonant_cluster
                    i = j
                else:
                    # Take first consonant with current syllable
                    current += consonant_cluster[0]
                    chunks.append(current)
                    current = consonant_cluster[1:]
                    i = j
            else:
                chunks.append(current)
                current = ''
                i += 1
        else:
            i += 1

    if current:
        if chunks:
            chunks[-1] += current
        else:
            chunks.append(current)

    return chunks


def get_syllable_colors(syllables_str: str) -> List[dict]:
    """
    Generate color assignments for each syllable.

    Args:
        syllables_str: Syllabified string like "UN - FOR - TU - NATE - LY"

    Returns:
        List of dicts with 'syllable' and 'color' keys
    """
    colors = ['#06b6d4', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981', '#3b82f6']  # Cyan, purple, pink, amber, green, blue
    syllables = [s.strip() for s in syllables_str.split(' - ')]

    return [
        {'syllable': syl, 'color': colors[i % len(colors)]}
        for i, syl in enumerate(syllables)
    ]
