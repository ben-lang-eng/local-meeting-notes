"""Tests for TranscriptStore, ordered by the ZOMBIES checklist."""

import sqlite3
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path

import pytest

from meeting_notes.meeting import Meeting
from meeting_notes.segment import Segment
from meeting_notes.transcript_store import (
    MeetingNotFoundError,
    TranscriptStore,
)

IMPORTED_AT = datetime(2025, 12, 2, 9, 30, tzinfo=timezone.utc)


def make_segment(cue_index: int, text: str = "Text.") -> Segment:
    """Return a segment with the given cue index and plain defaults.

    Arguments:
    cue_index -- cue index of the segment
    text -- text of the segment (default "Text.")
    """
    return Segment(
        cue_index=cue_index,
        speaker="Anna Widmer",
        start_seconds=float(cue_index),
        end_seconds=float(cue_index) + 0.5,
        text=text,
    )


@pytest.fixture
def store() -> Iterator[TranscriptStore]:
    """Provide an empty in-memory store and close it afterwards."""
    with TranscriptStore() as transcript_store:
        yield transcript_store


# Zero

def test_new_store_has_no_meetings(store: TranscriptStore) -> None:
    """Start with an empty list of meetings."""
    meetings = store.list_meetings()

    assert meetings == []


def test_add_meeting_without_segments_stores_the_meeting(
        store: TranscriptStore) -> None:
    """Store a meeting that has no segments."""
    meeting_id = store.add_meeting("Leer", "leer.vtt", [], IMPORTED_AT)

    assert store.get_segments(meeting_id) == []
    assert len(store.list_meetings()) == 1


# One

def test_add_meeting_with_one_segment_returns_it_unchanged(
        store: TranscriptStore) -> None:
    """Read back a single segment exactly as it was stored."""
    segment = make_segment(1)

    meeting_id = store.add_meeting("Sitzung", "s.vtt", [segment], IMPORTED_AT)

    assert store.get_segments(meeting_id) == [segment]


def test_list_meetings_returns_the_stored_details(
        store: TranscriptStore) -> None:
    """Read back title, file name and import time of a meeting."""
    meeting_id = store.add_meeting(
        "Sitzung", "s.vtt", [make_segment(1)], IMPORTED_AT)

    meetings = store.list_meetings()

    assert meetings == [
        Meeting(
            meeting_id=meeting_id,
            title="Sitzung",
            source_file="s.vtt",
            imported_at=IMPORTED_AT,
        )
    ]


# Many

def test_get_segments_orders_by_cue_index(store: TranscriptStore) -> None:
    """Return segments by cue index whatever the order of storing."""
    segments = [make_segment(3), make_segment(1), make_segment(2)]

    meeting_id = store.add_meeting("Sitzung", "s.vtt", segments, IMPORTED_AT)

    stored = store.get_segments(meeting_id)
    assert [segment.cue_index for segment in stored] == [1, 2, 3]


def test_meetings_keep_their_own_segments(store: TranscriptStore) -> None:
    """Keep the segments of two meetings apart."""
    first_id = store.add_meeting(
        "Erste", "a.vtt", [make_segment(1, "A")], IMPORTED_AT)
    second_id = store.add_meeting(
        "Zweite", "b.vtt", [make_segment(1, "B")], IMPORTED_AT)

    first = store.get_segments(first_id)
    second = store.get_segments(second_id)

    assert [segment.text for segment in first] == ["A"]
    assert [segment.text for segment in second] == ["B"]


def test_list_meetings_returns_oldest_import_first(
        store: TranscriptStore) -> None:
    """List meetings in the order they were stored."""
    store.add_meeting("Erste", "a.vtt", [], IMPORTED_AT)
    store.add_meeting("Zweite", "b.vtt", [], IMPORTED_AT)

    titles = [meeting.title for meeting in store.list_meetings()]

    assert titles == ["Erste", "Zweite"]


# Boundaries

@pytest.mark.parametrize(
    "segment",
    [
        Segment(1, None, 0.0, 0.0, "Ohne Sprecher, Länge null."),
        Segment(1, "Zoë Müller", 1.5, 2.5, "Grüezi – ça va? 3'200 CHF"),
        Segment(1, "Anna", 359999.999, 360000.0, "Sehr spät."),
        Segment(1, "Anna", 1.0, 2.0, "x" * 10000),
    ],
)
def test_unusual_segment_is_stored_unchanged(
        store: TranscriptStore, segment: Segment) -> None:
    """Store missing speakers, non-ASCII text and extreme values."""
    meeting_id = store.add_meeting("Sitzung", "s.vtt", [segment], IMPORTED_AT)

    assert store.get_segments(meeting_id) == [segment]


# Interfaces

def test_store_keeps_data_in_a_file_between_uses(tmp_path: Path) -> None:
    """Find a stored meeting again after reopening the database file."""
    database_path = tmp_path / "meetings.sqlite"
    with TranscriptStore(database_path) as first_store:
        meeting_id = first_store.add_meeting(
            "Sitzung", "s.vtt", [make_segment(1)], IMPORTED_AT)

    with TranscriptStore(database_path) as second_store:
        segments = second_store.get_segments(meeting_id)

    assert segments == [make_segment(1)]


def test_store_is_closed_after_with_statement() -> None:
    """Refuse further use once the with statement has ended."""
    with TranscriptStore() as closed_store:
        pass

    with pytest.raises(sqlite3.ProgrammingError):
        closed_store.list_meetings()


# Exceptions

@pytest.mark.parametrize("meeting_id", [0, 1, -1, 999])
def test_get_segments_of_unknown_meeting_raises_error(
        store: TranscriptStore, meeting_id: int) -> None:
    """Report a meeting identifier that does not exist."""
    with pytest.raises(MeetingNotFoundError, match=str(meeting_id)):
        store.get_segments(meeting_id)


def test_add_meeting_with_duplicate_cue_index_stores_nothing(
        store: TranscriptStore) -> None:
    """Reject duplicate cue indexes and leave the store unchanged."""
    segments = [make_segment(1), make_segment(1)]

    with pytest.raises(ValueError, match="same cue index"):
        store.add_meeting("Sitzung", "s.vtt", segments, IMPORTED_AT)

    assert store.list_meetings() == []
