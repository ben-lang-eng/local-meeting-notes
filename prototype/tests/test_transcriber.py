"""Tests for WhisperTranscriber, with a stand-in speech model."""

from dataclasses import dataclass
from pathlib import Path

import pytest

from meeting_notes.segment import Segment
from meeting_notes.transcriber import (
    Transcriber,
    TranscriptionError,
    WhisperTranscriber,
)


@dataclass
class Piece:
    """A piece of speech as the speech model returns it.

    Attributes:
    start -- start time in seconds
    end -- end time in seconds
    text -- the recognised text, usually with a leading space
    """

    start: float
    end: float
    text: str


class StubModel:
    """A stand-in for the speech model that returns set pieces.

    Attributes:
    calls -- path and options of every transcribe call

    Public methods:
    transcribe -- return the set pieces and record the call
    """

    def __init__(
            self, pieces: list[Piece] | None = None,
            failing: bool = False) -> None:
        """Choose what the model returns.

        Arguments:
        pieces -- the pieces of speech to return (default: none)
        failing -- raise an error on every call when True
        """
        self._pieces = pieces or []
        self._failing = failing
        self.calls: list[tuple[str, dict[str, object]]] = []

    def transcribe(
            self, audio: str,
            **options: object) -> tuple[list[Piece], object]:
        """Return the set pieces and record the call.

        Arguments:
        audio -- path of the audio file
        options -- the options the transcriber passes on

        Raise ValueError if the model was created as failing.
        """
        self.calls.append((audio, options))
        if self._failing:
            raise ValueError("Invalid data found when processing input")
        return self._pieces, None


@pytest.fixture
def audio_file(tmp_path: Path) -> Path:
    """Provide a file that stands for a recording."""
    path = tmp_path / "sitzung.wav"
    path.write_bytes(b"not real audio")
    return path


# Zero

def test_transcribe_recording_without_speech_returns_nothing(
        audio_file: Path) -> None:
    """Return no segments when the model recognises no speech."""
    transcriber = WhisperTranscriber(model=StubModel())

    segments = transcriber.transcribe(audio_file)

    assert segments == []


# One

def test_transcribe_one_piece_returns_one_segment(audio_file: Path) -> None:
    """Turn a piece of speech into a segment without a speaker."""
    model = StubModel([Piece(0.5, 3.25, " Grüezi mitenand.")])
    transcriber = WhisperTranscriber(model=model)

    segments = transcriber.transcribe(audio_file)

    assert segments == [Segment(1, None, 0.5, 3.25, "Grüezi mitenand.")]


# Many

def test_transcribe_numbers_segments_in_spoken_order(
        audio_file: Path) -> None:
    """Number the segments from 1 in the order they were spoken."""
    model = StubModel([
        Piece(0.0, 2.0, " Eins."),
        Piece(2.0, 4.0, " Zwei."),
        Piece(4.0, 6.0, " Drei."),
    ])
    transcriber = WhisperTranscriber(model=model)

    segments = transcriber.transcribe(audio_file)

    assert [s.cue_index for s in segments] == [1, 2, 3]
    assert [s.text for s in segments] == ["Eins.", "Zwei.", "Drei."]


# Boundaries

def test_transcribe_leaves_out_pieces_without_text(audio_file: Path) -> None:
    """Skip empty pieces and number the others without a gap."""
    model = StubModel([
        Piece(0.0, 2.0, " Eins."),
        Piece(2.0, 3.0, "   "),
        Piece(3.0, 4.0, ""),
        Piece(4.0, 6.0, " Zwei."),
    ])
    transcriber = WhisperTranscriber(model=model)

    segments = transcriber.transcribe(audio_file)

    assert [(s.cue_index, s.text) for s in segments] == [
        (1, "Eins."), (2, "Zwei.")]


# Interfaces

def test_transcribe_passes_language_and_skips_silence(
        audio_file: Path) -> None:
    """Tell the model the language and to skip stretches of silence."""
    model = StubModel()
    transcriber = WhisperTranscriber(language="de", model=model)

    transcriber.transcribe(audio_file)

    assert model.calls == [
        (str(audio_file), {"language": "de", "vad_filter": True})]


def test_transcribe_uses_the_language_it_was_given(audio_file: Path) -> None:
    """Pass on another language than the default."""
    model = StubModel()
    transcriber = WhisperTranscriber(language="fr", model=model)

    transcriber.transcribe(audio_file)

    assert model.calls[0][1]["language"] == "fr"


def test_load_with_a_given_model_keeps_that_model(audio_file: Path) -> None:
    """Use the model that was passed in, and load no other."""
    model = StubModel([Piece(0.0, 1.0, " Eins.")])
    transcriber = WhisperTranscriber(model=model)

    transcriber.load()
    segments = transcriber.transcribe(audio_file)

    assert [s.text for s in segments] == ["Eins."]
    assert len(model.calls) == 1


def test_load_without_downloaded_model_reports_it(tmp_path: Path) -> None:
    """Report a missing model when loading, before any transcription."""
    transcriber = WhisperTranscriber(model_size=str(tmp_path / "fehlt"))

    with pytest.raises(
            TranscriptionError, match="may not have been downloaded"):
        transcriber.load()


# Exceptions

def test_transcribe_missing_file_raises_error(tmp_path: Path) -> None:
    """Report a missing recording before the model is used."""
    model = StubModel()
    transcriber = WhisperTranscriber(model=model)

    with pytest.raises(FileNotFoundError, match="gibt-es-nicht.wav"):
        transcriber.transcribe(tmp_path / "gibt-es-nicht.wav")

    assert model.calls == []


def test_transcribe_reports_file_that_is_not_audio(audio_file: Path) -> None:
    """Name the file and the reason when the model cannot read it."""
    transcriber = WhisperTranscriber(model=StubModel(failing=True))

    with pytest.raises(
            TranscriptionError, match="sitzung.wav.*Invalid data"):
        transcriber.transcribe(audio_file)


def test_transcribe_without_downloaded_model_reports_it(
        audio_file: Path, tmp_path: Path) -> None:
    """Say that the model may not be downloaded, and fetch nothing."""
    missing_model = tmp_path / "kein-modell"
    transcriber = WhisperTranscriber(model_size=str(missing_model))

    with pytest.raises(
            TranscriptionError, match="may not have been downloaded"):
        transcriber.transcribe(audio_file)


def test_transcriber_cannot_be_used_directly() -> None:
    """Refuse to create the abstract base class."""
    with pytest.raises(TypeError):
        Transcriber()
