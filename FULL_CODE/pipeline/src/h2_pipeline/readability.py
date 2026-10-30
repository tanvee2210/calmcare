"""readability.py - Deterministic Flesch-Kincaid Grade Level Calculator."""
import re

def count_syllables(word: str) -> int:
    word = word.lower().strip()
    if not word:
        return 0
    if len(word) <= 3:
        return 1
    # Remove trailing non-letters
    word = re.sub(r"[^a-z]", "", word)
    if not word:
        return 0
    # Common exception endings
    word = re.sub(r"(?:[^laeiouy]|ed|es|e)$", "", word)
    if not word:
        return 1
    # Count vowel sequences
    syllables = len(re.findall(r"[aeiouy]+", word))
    return max(1, syllables)

def flesch_kincaid_grade_level(text: str) -> float:
    # Clean text
    clean_text = text.strip()
    if not clean_text:
        return 0.0

    # Split into sentences (by period, exclamation, question mark, or newline)
    sentences = [s.strip() for s in re.split(r"[.!?\n]+", clean_text) if s.strip()]
    num_sentences = max(1, len(sentences))

    # Split into words
    words = [w for w in re.findall(r"\b[A-Za-z0-9]+(?:'[A-Za-z]+)?\b", clean_text) if not w.isnumeric()]
    num_words = max(1, len(words))

    # Count syllables
    num_syllables = sum(count_syllables(w) for w in words)

    # Standard Flesch-Kincaid Formula:
    # 0.39 * (words / sentences) + 11.8 * (syllables / words) - 15.59
    score = 0.39 * (num_words / num_sentences) + 11.8 * (num_syllables / num_words) - 15.59
    return round(max(0.0, score), 1)

def compute_readability(text: str) -> dict:
    grade = flesch_kincaid_grade_level(text)
    return {
        "metric": "flesch_kincaid_grade (English plain text)",
        "score": grade
    }
