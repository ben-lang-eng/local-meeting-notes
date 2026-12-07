"""The Segment record for one stretch of speech in a transcript.

Exports:
Segment -- immutable record of who said what, and when
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Segment:
    """One stretch of speech by a single speaker.

    A segment corresponds to one cue of the source transcript. It is
    immutable, so it can be passed between components safely.

    Attributes:
    cue_index -- position of the cue in the transcript, starting at 1
    speaker -- name of the speaker, or None when the cue names nobody
    start_seconds -- start time, counted from the start of the meeting
    end_seconds -- end time, counted from the start of the meeting
    text -- what was said, as plain text without markup
    """

    cue_index: int
    speaker: str | None
    start_seconds: float
    end_seconds: float
    text: str
