"""Tests for the word error rate, ordered by the ZOMBIES checklist."""

import pytest

from meeting_notes.word_error_rate import (
    count_word_errors,
    normalise_words,
    word_error_rate,
)

REFERENCE = "Der Go-live ist am neunten Februar"


# Normalising

@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", []),
        ("   \n", []),
        ("Hallo", ["hallo"]),
        ("Hallo, Welt!", ["hallo", "welt"]),
        ("GROSS und klein", ["gross", "und", "klein"]),
        ("Die Straße", ["die", "strasse"]),
        ("Go-live am 9. Februar", ["go", "live", "am", "9", "februar"]),
        ("Säntis «Zürich» – ça va?", ["säntis", "zürich", "ça", "va"]),
    ],
)
def test_normalise_words_ignores_case_and_punctuation(
        text: str, expected: list[str]) -> None:
    """Return lower-case words without punctuation, with ß as ss."""
    assert normalise_words(text) == expected


# Zero

def test_identical_texts_have_no_errors() -> None:
    """Count nothing when the transcription matches the reference."""
    assert count_word_errors(REFERENCE, REFERENCE) == 0
    assert word_error_rate(REFERENCE, REFERENCE) == 0.0


def test_empty_transcription_misses_every_word() -> None:
    """Count every reference word as an error for an empty result."""
    assert count_word_errors(REFERENCE, "") == 7
    assert word_error_rate(REFERENCE, "") == 1.0


# One

@pytest.mark.parametrize(
    ("hypothesis", "kind"),
    [
        ("Der Go-live ist am zehnten Februar", "replaced"),
        ("Der Go-live ist neunten Februar", "removed"),
        ("Der Go-live ist dann am neunten Februar", "added"),
    ],
)
def test_one_wrong_word_is_one_error(hypothesis: str, kind: str) -> None:
    """Count a replaced, missing or extra word as one error."""
    assert count_word_errors(REFERENCE, hypothesis) == 1, kind
    assert word_error_rate(REFERENCE, hypothesis) == pytest.approx(1 / 7)


# Many

def test_several_errors_are_counted_with_the_fewest_changes() -> None:
    """Count the smallest number of changes that explains the result."""
    hypothesis = "Go-live ist am am zehnten Februar"

    errors = count_word_errors(REFERENCE, hypothesis)

    assert errors == 3


# Boundaries

def test_differences_in_case_and_punctuation_are_no_errors() -> None:
    """Ignore what normalising removes."""
    hypothesis = "der go live IST am neunten februar."

    assert count_word_errors(REFERENCE, hypothesis) == 0


def test_error_rate_can_exceed_one() -> None:
    """Report more errors than reference words for a long result."""
    rate = word_error_rate("ja", "nein das stimmt so nicht")

    assert rate == 5.0


def test_digits_and_number_words_count_as_different() -> None:
    """Treat "9" and "neunten" as an error; the measure is literal."""
    assert count_word_errors("am neunten Februar", "am 9. Februar") == 1


# Exceptions

@pytest.mark.parametrize("reference", ["", "   ", "?!"])
def test_error_rate_needs_a_reference_with_words(reference: str) -> None:
    """Refuse a reference from which no rate can be calculated."""
    with pytest.raises(ValueError, match="no words"):
        word_error_rate(reference, "irgendetwas")
