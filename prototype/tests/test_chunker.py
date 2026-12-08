"""Tests for Chunker and Chunk, ordered by the ZOMBIES checklist."""

from pathlib import Path

import pytest

from meeting_notes.chunk import Chunk
from meeting_notes.chunker import Chunker
from meeting_notes.segment import Segment
from meeting_notes.transcript_parser import VttParser

SAMPLE_MEETING = (
    Path(__file__).resolve().parents[2]
    / "data" / "samples" / "kundenportal-meeting.vtt"
)


def make_segment(
        cue_index: int, word_count: int = 3,
        speaker: str | None = "Anna") -> Segment:
    """Return a segment whose text has the given number of words.

    Arguments:
    cue_index -- cue index; also used for the start time in seconds
    word_count -- number of words in the text (default 3)
    speaker -- speaker of the segment (default "Anna")
    """
    return Segment(
        cue_index=cue_index,
        speaker=speaker,
        start_seconds=float(cue_index),
        end_seconds=float(cue_index) + 0.5,
        text=" ".join(["Wort"] * word_count),
    )


def cue_ranges(chunks: list[Chunk]) -> list[tuple[int, int]]:
    """Return the first and last cue of each chunk.

    Arguments:
    chunks -- the chunks to describe
    """
    return [(chunk.first_cue, chunk.last_cue) for chunk in chunks]


# Zero

def test_chunk_no_segments_returns_no_chunks() -> None:
    """Return an empty list for a meeting without segments."""
    chunks = Chunker().chunk([])

    assert chunks == []


# One

def test_chunk_one_segment_returns_one_chunk() -> None:
    """Build a chunk with all details of a single segment."""
    segment = Segment(7, "Petra Hofstetter", 12.0, 15.5, "Stimmt für alle.")

    chunks = Chunker().chunk([segment])

    assert chunks == [
        Chunk(
            position=1,
            first_cue=7,
            last_cue=7,
            start_seconds=12.0,
            end_seconds=15.5,
            text="Petra Hofstetter: Stimmt für alle.",
        )
    ]


def test_chunk_segment_without_speaker_has_plain_line() -> None:
    """Leave out the speaker prefix when the speaker is unknown."""
    segment = make_segment(1, speaker=None)

    chunks = Chunker().chunk([segment])

    assert chunks[0].text == "Wort Wort Wort"


# Many

def test_chunk_segments_within_limit_form_one_chunk() -> None:
    """Put all segments in one chunk when they fit the word limit."""
    segments = [make_segment(1), make_segment(2), make_segment(3)]

    chunks = Chunker(max_words=9).chunk(segments)

    assert cue_ranges(chunks) == [(1, 3)]
    assert chunks[0].text == (
        "Anna: Wort Wort Wort\nAnna: Wort Wort Wort\nAnna: Wort Wort Wort")
    assert chunks[0].start_seconds == 1.0
    assert chunks[0].end_seconds == 3.5


def test_chunk_consecutive_chunks_share_one_segment() -> None:
    """Repeat the last segment of a chunk at the start of the next."""
    segments = [make_segment(index) for index in range(1, 6)]

    chunks = Chunker(max_words=6, overlap_cues=1).chunk(segments)

    assert cue_ranges(chunks) == [(1, 2), (2, 3), (3, 4), (4, 5)]
    assert [chunk.position for chunk in chunks] == [1, 2, 3, 4]


def test_chunk_sample_meeting_covers_every_cue() -> None:
    """Cover all cues of the sample meeting with several chunks."""
    segments = VttParser().parse(SAMPLE_MEETING.read_text(encoding="utf-8"))

    chunks = Chunker(max_words=80).chunk(segments)

    covered = {
        segment.cue_index
        for segment in segments
        if any(chunk.contains_cue(segment.cue_index) for chunk in chunks)
    }
    assert len(chunks) > 10
    assert len(covered) == 122


# Boundaries

@pytest.mark.parametrize(
    ("max_words", "expected_ranges"),
    [
        (5, [(1, 1), (2, 2)]),
        (6, [(1, 2)]),
        (7, [(1, 2)]),
    ],
)
def test_chunk_word_limit_is_inclusive(
        max_words: int, expected_ranges: list[tuple[int, int]]) -> None:
    """Fill a chunk up to the word limit and not beyond it."""
    segments = [make_segment(1), make_segment(2)]

    chunks = Chunker(max_words=max_words, overlap_cues=0).chunk(segments)

    assert cue_ranges(chunks) == expected_ranges


def test_chunk_segment_over_limit_becomes_its_own_chunk() -> None:
    """Keep a long segment whole in a chunk of its own."""
    segments = [make_segment(1, word_count=50), make_segment(2)]

    chunks = Chunker(max_words=10, overlap_cues=1).chunk(segments)

    assert cue_ranges(chunks) == [(1, 1), (2, 2)]
    assert len(chunks[0].text.split()) == 51


def test_chunk_without_overlap_shares_no_segment() -> None:
    """Give each segment to exactly one chunk when overlap is zero."""
    segments = [make_segment(index) for index in range(1, 6)]

    chunks = Chunker(max_words=6, overlap_cues=0).chunk(segments)

    assert cue_ranges(chunks) == [(1, 2), (3, 4), (5, 5)]


def test_chunk_large_overlap_still_moves_forward() -> None:
    """Finish when the overlap is as large as the chunks themselves."""
    segments = [make_segment(index) for index in range(1, 5)]

    chunks = Chunker(max_words=6, overlap_cues=10).chunk(segments)

    assert cue_ranges(chunks) == [(1, 2), (2, 3), (3, 4)]


def test_chunk_last_chunk_is_not_only_a_repetition() -> None:
    """End with the chunk that reaches the last segment."""
    segments = [make_segment(1), make_segment(2)]

    chunks = Chunker(max_words=6, overlap_cues=1).chunk(segments)

    assert cue_ranges(chunks) == [(1, 2)]


@pytest.mark.parametrize(
    ("cue_index", "expected"),
    [(2, False), (3, True), (4, True), (5, True), (6, False)],
)
def test_contains_cue_includes_first_and_last_cue(
        cue_index: int, expected: bool) -> None:
    """Treat the first and last cue of a chunk as part of it."""
    chunk = Chunk(1, 3, 5, 0.0, 1.0, "Text")

    assert chunk.contains_cue(cue_index) is expected


# Interfaces

def test_chunk_default_settings_group_short_segments() -> None:
    """Group short segments when no settings are given."""
    segments = [make_segment(index) for index in range(1, 11)]

    chunks = Chunker().chunk(segments)

    assert cue_ranges(chunks) == [(1, 10)]


# Exceptions

@pytest.mark.parametrize("max_words", [0, -1])
def test_chunker_rejects_word_limit_below_one(max_words: int) -> None:
    """Refuse a word limit that allows no words."""
    with pytest.raises(ValueError, match="max_words"):
        Chunker(max_words=max_words)


def test_chunker_rejects_negative_overlap() -> None:
    """Refuse a negative number of overlapping segments."""
    with pytest.raises(ValueError, match="overlap_cues"):
        Chunker(overlap_cues=-1)
