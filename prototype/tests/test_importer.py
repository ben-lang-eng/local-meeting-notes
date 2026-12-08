"""Tests for the import functions, ordered by the ZOMBIES checklist."""

from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path

import pytest

from fake_transcriber import FakeTranscriber
from meeting_notes.importer import (
    EmptyTranscriptError,
    import_recording,
    import_transcript,
)
from meeting_notes.segment import Segment
from meeting_notes.transcriber import TranscriptionError
from meeting_notes.transcript_parser import TranscriptFormatError
from meeting_notes.transcript_store import TranscriptStore

SAMPLE_MEETING = (
    Path(__file__).resolve().parents[2]
    / "data" / "samples" / "kundenportal-meeting.vtt"
)
IMPORTED_AT = datetime(2025, 12, 2, 9, 30, tzinfo=timezone.utc)
ONE_CUE = (
    "WEBVTT\n"
    "\n"
    "00:00:01.000 --> 00:00:02.000\n"
    "<v Anna Widmer>Grüezi.</v>\n"
)
SPOKEN = [
    Segment(1, None, 0.0, 2.5, "Guten Morgen zusammen."),
    Segment(2, None, 2.5, 6.0, "Wir beginnen mit dem Budget."),
]
RECORDING = Path("Wochensitzung.mp3")


@pytest.fixture
def store() -> Iterator[TranscriptStore]:
    """Provide an empty in-memory store and close it afterwards."""
    with TranscriptStore() as transcript_store:
        yield transcript_store


# Zero

@pytest.mark.parametrize("content", ["", "\n\n"])
def test_import_file_without_content_stores_nothing(
        store: TranscriptStore, tmp_path: Path, content: str) -> None:
    """Reject a file with no content and leave the store unchanged."""
    path = tmp_path / "leer.vtt"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(TranscriptFormatError, match="empty"):
        import_transcript(path, store)

    assert store.list_meetings() == []


def test_import_transcript_without_speech_stores_nothing(
        store: TranscriptStore, tmp_path: Path) -> None:
    """Reject a valid file with no cues and store nothing."""
    path = tmp_path / "still.vtt"
    path.write_text("WEBVTT\n", encoding="utf-8")

    with pytest.raises(EmptyTranscriptError, match="no speech"):
        import_transcript(path, store)

    assert store.list_meetings() == []


# One

def test_import_one_cue_stores_meeting_and_segment(
        store: TranscriptStore, tmp_path: Path) -> None:
    """Store the meeting details and the segment of a small file."""
    path = tmp_path / "Wochensitzung.vtt"
    path.write_text(ONE_CUE, encoding="utf-8")

    meeting_id = import_transcript(path, store, IMPORTED_AT)

    meeting = store.list_meetings()[0]
    segments = store.get_segments(meeting_id)
    assert meeting.meeting_id == meeting_id
    assert meeting.title == "Wochensitzung"
    assert meeting.source_file == "Wochensitzung.vtt"
    assert meeting.imported_at == IMPORTED_AT
    assert [segment.text for segment in segments] == ["Grüezi."]


# Many

def test_import_sample_meeting_stores_all_segments(
        store: TranscriptStore) -> None:
    """Store every cue of the sample meeting."""
    meeting_id = import_transcript(SAMPLE_MEETING, store, IMPORTED_AT)

    segments = store.get_segments(meeting_id)
    assert len(segments) == 122
    assert segments[38].speaker == "Petra Hofstetter"
    assert "9. Februar" in segments[38].text


def test_import_same_file_twice_creates_two_meetings(
        store: TranscriptStore, tmp_path: Path) -> None:
    """Treat each import as a separate meeting."""
    path = tmp_path / "sitzung.vtt"
    path.write_text(ONE_CUE, encoding="utf-8")

    first_id = import_transcript(path, store, IMPORTED_AT)
    second_id = import_transcript(path, store, IMPORTED_AT)

    assert first_id != second_id
    assert len(store.list_meetings()) == 2


# Interfaces

def test_import_without_time_records_a_time(
        store: TranscriptStore, tmp_path: Path) -> None:
    """Record an import time when the caller gives none."""
    path = tmp_path / "sitzung.vtt"
    path.write_text(ONE_CUE, encoding="utf-8")

    import_transcript(path, store)

    assert store.list_meetings()[0].imported_at.tzinfo is not None


def test_import_accepts_upper_case_extension(
        store: TranscriptStore, tmp_path: Path) -> None:
    """Choose the parser whatever the case of the file extension."""
    path = tmp_path / "SITZUNG.VTT"
    path.write_text(ONE_CUE, encoding="utf-8")

    meeting_id = import_transcript(path, store, IMPORTED_AT)

    assert len(store.get_segments(meeting_id)) == 1


# Exceptions

@pytest.mark.parametrize("file_name", ["notizen.docx", "sitzung.srt", "ohne"])
def test_import_unsupported_file_type_raises_error(
        store: TranscriptStore, tmp_path: Path, file_name: str) -> None:
    """Reject a file type for which there is no parser."""
    path = tmp_path / file_name
    path.write_text(ONE_CUE, encoding="utf-8")

    with pytest.raises(TranscriptFormatError, match="not supported"):
        import_transcript(path, store)

    assert store.list_meetings() == []


def test_import_file_in_other_encoding_raises_error(
        store: TranscriptStore, tmp_path: Path) -> None:
    """Reject a file that is not saved as UTF-8."""
    path = tmp_path / "latin1.vtt"
    path.write_bytes(ONE_CUE.encode("latin-1"))

    with pytest.raises(TranscriptFormatError, match="UTF-8"):
        import_transcript(path, store)

    assert store.list_meetings() == []


def test_import_missing_file_raises_error(
        store: TranscriptStore, tmp_path: Path) -> None:
    """Report a file that does not exist."""
    path = tmp_path / "gibt-es-nicht.vtt"

    with pytest.raises(FileNotFoundError):
        import_transcript(path, store)


def test_import_file_with_invalid_cue_stores_nothing(
        store: TranscriptStore, tmp_path: Path) -> None:
    """Reject a file with a broken cue and leave the store unchanged."""
    path = tmp_path / "kaputt.vtt"
    path.write_text(
        ONE_CUE + "\n00:00:03.000 --> kaputt\nText.\n", encoding="utf-8")

    with pytest.raises(TranscriptFormatError, match="Cue 2"):
        import_transcript(path, store)

    assert store.list_meetings() == []


# Recordings

def test_import_recording_without_speech_stores_nothing(
        store: TranscriptStore) -> None:
    """Refuse a recording in which no speech was recognised."""
    transcriber = FakeTranscriber(segments=[])

    with pytest.raises(EmptyTranscriptError, match="no speech"):
        import_recording(RECORDING, transcriber, store)

    assert store.list_meetings() == []


def test_import_recording_stores_the_spoken_segments(
        store: TranscriptStore) -> None:
    """Store what the transcriber heard, in spoken order."""
    transcriber = FakeTranscriber(SPOKEN)

    meeting_id = import_recording(RECORDING, transcriber, store)

    assert store.get_segments(meeting_id) == SPOKEN


def test_import_recording_names_the_meeting_after_the_file(
        store: TranscriptStore) -> None:
    """Take title and source file from the name of the recording."""
    transcriber = FakeTranscriber(SPOKEN)

    import_recording(
        Path("uploads") / "Wochensitzung.mp3", transcriber, store,
        IMPORTED_AT)

    meeting = store.list_meetings()[0]
    assert meeting.title == "Wochensitzung"
    assert meeting.source_file == "Wochensitzung.mp3"
    assert meeting.imported_at == IMPORTED_AT


def test_import_recording_transcribes_the_given_file(
        store: TranscriptStore) -> None:
    """Hand the recording to the transcriber exactly once."""
    transcriber = FakeTranscriber(SPOKEN)

    import_recording(RECORDING, transcriber, store)

    assert transcriber.calls == [RECORDING]


def test_import_recording_that_cannot_be_transcribed_stores_nothing(
        store: TranscriptStore) -> None:
    """Pass the error of the transcriber on and store no meeting."""
    transcriber = FakeTranscriber(
        error=TranscriptionError("The audio could not be transcribed."))

    with pytest.raises(TranscriptionError):
        import_recording(RECORDING, transcriber, store)

    assert store.list_meetings() == []
