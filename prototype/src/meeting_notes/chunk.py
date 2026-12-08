"""The Chunk record for one searchable passage of a transcript.

Exports:
Chunk -- immutable record of a passage made of consecutive cues
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    """A passage of a transcript made of one or more consecutive cues.

    Chunks are the units that are embedded and searched. Each chunk
    remembers which cues it covers, so that an answer can point back to
    the transcript.

    Attributes:
    position -- position of the chunk in the meeting, starting at 1
    first_cue -- cue index of the first cue in the chunk
    last_cue -- cue index of the last cue in the chunk
    start_seconds -- start time of the earliest cue
    end_seconds -- end time of the latest cue
    text -- the cues as text, one line per cue, with speaker names

    Public methods:
    contains_cue -- tell whether a cue lies within the chunk
    """

    position: int
    first_cue: int
    last_cue: int
    start_seconds: float
    end_seconds: float
    text: str

    def contains_cue(self, cue_index: int) -> bool:
        """Return True if the cue lies within this chunk.

        Arguments:
        cue_index -- cue index to look for
        """
        return self.first_cue <= cue_index <= self.last_cue
