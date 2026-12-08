"""The records for an answer to a question about a meeting.

Exports:
Citation -- one passage of the transcript that an answer refers to
Answer -- the answer to a question, with the passages behind it
"""

from dataclasses import dataclass

from meeting_notes.chunk import Chunk


@dataclass(frozen=True)
class Citation:
    """One passage of the transcript that an answer refers to.

    Attributes:
    passage_number -- number the passage had in the prompt, from 1
    chunk -- the passage itself, with its cues and times
    """

    passage_number: int
    chunk: Chunk


@dataclass(frozen=True)
class Answer:
    """The answer to a question, with the passages behind it.

    Attributes:
    question -- the question that was asked
    text -- the answer, or a statement that the meeting has none
    found -- True if the meeting contains an answer
    citations -- the passages the model named as its sources
    consulted -- all passages the model was given, in meeting order

    Public properties:
    sources_confirmed -- tell whether the answer names valid sources
    """

    question: str
    text: str
    found: bool
    citations: tuple[Citation, ...]
    consulted: tuple[Citation, ...]

    @property
    def sources_confirmed(self) -> bool:
        """Return True if the answer names at least one valid source.

        An answer that was found but names no valid source should be
        shown with a warning, together with the consulted passages.
        """
        return self.found and len(self.citations) > 0
