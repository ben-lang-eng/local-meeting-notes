"""Grouping of transcript segments into searchable chunks.

Exports:
Chunker -- groups consecutive segments into chunks of limited size
"""

from collections.abc import Sequence

from meeting_notes.chunk import Chunk
from meeting_notes.segment import Segment


class Chunker:
    """Groups consecutive segments into chunks of limited size.

    A chunk holds as many whole segments as fit within a word limit. A
    segment is never split, so a segment longer than the limit becomes
    a chunk of its own. Consecutive chunks share their boundary
    segments, so that a thought cut at a boundary can still be found.

    Public methods:
    chunk -- return the chunks for a list of segments
    """

    def __init__(self, max_words: int = 80, overlap_cues: int = 1) -> None:
        """Set the size of the chunks.

        Arguments:
        max_words -- most words of speech in one chunk (default 80)
        overlap_cues -- number of segments that a chunk repeats from
            the end of the chunk before it (default 1)

        Raise ValueError if max_words is below 1 or overlap_cues is
        negative.
        """
        if max_words < 1:
            raise ValueError("max_words must be at least 1.")
        if overlap_cues < 0:
            raise ValueError("overlap_cues must not be negative.")
        self._max_words = max_words
        self._overlap_cues = overlap_cues

    def chunk(self, segments: Sequence[Segment]) -> list[Chunk]:
        """Return the chunks for the segments of one meeting.

        Arguments:
        segments -- the segments in the order they were spoken

        Every segment is part of at least one chunk. The list is empty
        when there are no segments.
        """
        chunks = []
        start = 0
        while start < len(segments):
            end = self._find_end(segments, start)
            chunks.append(
                self._build_chunk(segments[start:end], len(chunks) + 1))
            if end == len(segments):
                break

            # Step back to repeat the boundary segments, but always
            # move forward by at least one segment.
            start = max(end - self._overlap_cues, start + 1)
        return chunks

    def _find_end(self, segments: Sequence[Segment], start: int) -> int:
        """Return the index just past the last segment of a chunk.

        Arguments:
        segments -- all segments of the meeting
        start -- index of the first segment of the chunk

        The chunk always takes the segment at start, then further
        segments as long as the word limit is kept.
        """
        words = self._count_words(segments[start])
        end = start + 1
        while end < len(segments):
            words += self._count_words(segments[end])
            if words > self._max_words:
                break
            end += 1
        return end

    def _count_words(self, segment: Segment) -> int:
        """Return the number of words of speech in a segment.

        Arguments:
        segment -- the segment to measure
        """
        return len(segment.text.split())

    def _build_chunk(
            self, segments: Sequence[Segment], position: int) -> Chunk:
        """Return the chunk made of the given segments.

        Arguments:
        segments -- the segments of the chunk, at least one
        position -- position of the chunk in the meeting
        """
        return Chunk(
            position=position,
            first_cue=segments[0].cue_index,
            last_cue=segments[-1].cue_index,
            start_seconds=min(s.start_seconds for s in segments),
            end_seconds=max(s.end_seconds for s in segments),
            text="\n".join(self._format_line(s) for s in segments),
        )

    def _format_line(self, segment: Segment) -> str:
        """Return a segment as one line of chunk text.

        Arguments:
        segment -- the segment to format

        The line starts with the speaker's name when it is known.
        """
        if segment.speaker is None:
            return segment.text
        return f"{segment.speaker}: {segment.text}"
