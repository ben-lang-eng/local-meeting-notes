"""Import of transcript files and recordings into the store.

Exports:
EmptyTranscriptError -- raised when a transcript contains no speech
import_transcript -- read a transcript file and store it as a meeting
import_recording -- transcribe a recording and store it as a meeting
"""

from datetime import datetime, timezone
from pathlib import Path

from meeting_notes.transcriber import Transcriber
from meeting_notes.transcript_parser import (
    TranscriptFormatError,
    TranscriptParser,
    VttParser,
)
from meeting_notes.transcript_store import TranscriptStore

# File extension, in lower case, to the parser class that reads it.
_PARSERS: dict[str, type[TranscriptParser]] = {
    ".vtt": VttParser,
}


class EmptyTranscriptError(ValueError):
    """Raised when a valid transcript contains no speech."""


def import_transcript(
        path: Path,
        store: TranscriptStore,
        imported_at: datetime | None = None) -> int:
    """Store a transcript file as a meeting and return its identifier.

    Arguments:
    path -- the transcript file; its extension selects the parser
    store -- where the meeting is saved
    imported_at -- time to record for the import (default: now, in UTC)

    The meeting title is the file name without its extension. Nothing
    is stored when an error is raised.

    Raise FileNotFoundError if the file does not exist.
    Raise TranscriptFormatError if the file type is not supported, the
    file is not UTF-8 text, or its content is not a valid transcript.
    Raise EmptyTranscriptError if the transcript contains no speech.
    """
    parser_class = _PARSERS.get(path.suffix.lower())
    if parser_class is None:
        raise TranscriptFormatError(
            f"Files of type '{path.suffix}' are not supported.")

    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise TranscriptFormatError(
            "The file is not saved as UTF-8 text.") from error

    segments = parser_class().parse(text)
    if not segments:
        raise EmptyTranscriptError("The transcript contains no speech.")

    if imported_at is None:
        imported_at = datetime.now(timezone.utc)
    return store.add_meeting(
        title=path.stem,
        source_file=path.name,
        segments=segments,
        imported_at=imported_at,
    )


def import_recording(
        audio_path: Path,
        transcriber: Transcriber,
        store: TranscriptStore,
        imported_at: datetime | None = None) -> int:
    """Store a recording as a meeting and return its identifier.

    Arguments:
    audio_path -- the recording
    transcriber -- turns the recording into segments
    store -- where the meeting is saved
    imported_at -- time to record for the import (default: now, in UTC)

    The meeting title is the file name without its extension. Nothing
    is stored when an error is raised.

    Raise FileNotFoundError if the file does not exist.
    Raise TranscriptionError if the recording cannot be transcribed.
    Raise EmptyTranscriptError if no speech was recognised.
    """
    segments = transcriber.transcribe(audio_path)
    if not segments:
        raise EmptyTranscriptError("The recording contains no speech.")

    if imported_at is None:
        imported_at = datetime.now(timezone.utc)
    return store.add_meeting(
        title=audio_path.stem,
        source_file=audio_path.name,
        segments=segments,
        imported_at=imported_at,
    )
