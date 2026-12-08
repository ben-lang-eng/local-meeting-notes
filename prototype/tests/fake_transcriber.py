"""A stand-in transcriber for tests that need no model.

Exports:
FakeTranscriber -- returns segments that the test chose beforehand
"""

from pathlib import Path

from meeting_notes.segment import Segment
from meeting_notes.transcriber import Transcriber


class FakeTranscriber(Transcriber):
    """Returns segments that the test chose beforehand.

    Attributes:
    calls -- the audio file of every transcribe call

    Public methods:
    transcribe -- return the chosen segments
    """

    def __init__(
            self,
            segments: list[Segment] | None = None,
            error: Exception | None = None) -> None:
        """Choose what the transcriber returns.

        Arguments:
        segments -- segments to return (default: none)
        error -- error to raise on every call instead (default: none)
        """
        self._segments = segments or []
        self._error = error
        self.calls: list[Path] = []

    def transcribe(self, audio_path: Path) -> list[Segment]:
        """Return the chosen segments and record the call.

        Arguments:
        audio_path -- the recording to transcribe

        Raise the chosen error if the transcriber was given one.
        """
        self.calls.append(audio_path)
        if self._error is not None:
            raise self._error
        return list(self._segments)
