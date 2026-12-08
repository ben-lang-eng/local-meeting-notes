"""Parsers that turn transcript files into segments.

Exports:
TranscriptFormatError -- raised when text cannot be read as a transcript
TranscriptParser -- abstract base class shared by all parsers
VttParser -- parser for WebVTT transcripts
"""

import html
import re
from abc import ABC, abstractmethod

from meeting_notes.segment import Segment


class TranscriptFormatError(ValueError):
    """Raised when text cannot be read as a transcript."""


class TranscriptParser(ABC):
    """Common interface of all transcript parsers.

    A subclass reads one file format. Callers depend only on parse(),
    so a new format is added by writing a new subclass.
    """

    @abstractmethod
    def parse(self, text: str) -> list[Segment]:
        """Return the segments contained in a transcript.

        Arguments:
        text -- full content of the transcript file

        Return the segments in the order they appear in the file. The
        list is empty when the transcript is valid but has no speech.

        Raise TranscriptFormatError if the text is not a valid
        transcript in the format this parser reads.
        """


class VttParser(TranscriptParser):
    """Parser for WebVTT transcripts, as exported by meeting tools.

    Each cue becomes one segment. The speaker is taken from the voice
    tag of the cue, for example "<v Anna Widmer>". Cues are numbered by
    their position in the file, because cue identifiers are optional
    and are not always numbers.
    """

    _HEADER = "WEBVTT"
    _ARROW = "-->"
    _SKIPPED_BLOCKS = ("NOTE", "STYLE", "REGION")
    _TIMESTAMP = re.compile(r"(?:(\d+):)?([0-5]\d):([0-5]\d)\.(\d{3})")
    _VOICE_TAG = re.compile(r"<v(?:\.[^\s>]+)*[ \t]+([^>]+)>")
    _ANY_TAG = re.compile(r"<[^>]*>")

    def parse(self, text: str) -> list[Segment]:
        """Return the segments contained in a WebVTT transcript.

        Arguments:
        text -- full content of the .vtt file

        Return one segment per cue that contains text, in file order.
        Cues without text are left out, but still count towards the
        numbering. The list is empty when the file has no cues.

        Raise TranscriptFormatError if the text is empty, lacks the
        WEBVTT header, or contains a cue with missing or invalid times.
        """
        lines = self._clean_lines(text)

        if not any(line.strip() for line in lines):
            raise TranscriptFormatError("The file is empty.")
        if not self._is_header(lines[0]):
            raise TranscriptFormatError(
                "The file does not start with the WEBVTT header.")

        # The first block is the header; every later block is either
        # a cue or a block that carries no speech.
        blocks = self._split_blocks(lines)[1:]
        cue_blocks = [
            block for block in blocks
            if not block[0].startswith(self._SKIPPED_BLOCKS)
        ]

        segments = []
        for position, block in enumerate(cue_blocks, start=1):
            segment = self._parse_cue(block, position)
            if segment is not None:
                segments.append(segment)
        return segments

    def _clean_lines(self, text: str) -> list[str]:
        """Return the lines of text with uniform line endings.

        Arguments:
        text -- raw content of the file

        A leading byte order mark is removed, and Windows and old Mac
        line endings are treated like Unix ones.
        """
        without_mark = text.removeprefix("﻿")
        unified = without_mark.replace("\r\n", "\n").replace("\r", "\n")
        return unified.split("\n")

    def _is_header(self, line: str) -> bool:
        """Return True if line is a valid WebVTT header line.

        Arguments:
        line -- first line of the file

        The header is the word WEBVTT, optionally followed by a space
        or tab and free text.
        """
        if line == self._HEADER:
            return True
        return line.startswith((self._HEADER + " ", self._HEADER + "\t"))

    def _split_blocks(self, lines: list[str]) -> list[list[str]]:
        """Return the lines grouped into blocks.

        Arguments:
        lines -- all lines of the file

        A block is a run of non-blank lines. Blank lines separate
        blocks and are not part of any block.
        """
        blocks = []
        current = []
        for line in lines:
            if line.strip():
                current.append(line)
            elif current:
                blocks.append(current)
                current = []
        if current:
            blocks.append(current)
        return blocks

    def _parse_cue(self, block: list[str], position: int) -> Segment | None:
        """Return the segment for one cue block.

        Arguments:
        block -- the lines of the cue
        position -- position of the cue in the file, starting at 1

        Return None when the cue contains no text.

        Raise TranscriptFormatError if the cue has no timing line, an
        invalid time, or an end time before its start time.
        """
        # The timing line is the first line, or the second when the
        # cue starts with an identifier.
        if self._ARROW in block[0]:
            timing_line, text_lines = block[0], block[1:]
        elif len(block) > 1 and self._ARROW in block[1]:
            timing_line, text_lines = block[1], block[2:]
        else:
            raise TranscriptFormatError(
                f"Cue {position} has no line with start and end time.")

        start_text, _, rest = timing_line.partition(self._ARROW)
        end_text = rest.split()[0] if rest.split() else ""
        start_seconds = self._parse_timestamp(start_text.strip(), position)
        end_seconds = self._parse_timestamp(end_text, position)
        if end_seconds < start_seconds:
            raise TranscriptFormatError(
                f"Cue {position} ends before it starts.")

        speaker, text = self._extract_speaker_and_text(text_lines)
        if not text:
            return None
        return Segment(
            cue_index=position,
            speaker=speaker,
            start_seconds=start_seconds,
            end_seconds=end_seconds,
            text=text,
        )

    def _parse_timestamp(self, value: str, position: int) -> float:
        """Return a WebVTT timestamp as seconds.

        Arguments:
        value -- timestamp such as "00:01:02.500" or "01:02.500"
        position -- position of the cue, used in the error message

        Raise TranscriptFormatError if value is not a valid timestamp.
        """
        match = self._TIMESTAMP.fullmatch(value)
        if match is None:
            raise TranscriptFormatError(
                f"Cue {position} has an invalid time: '{value}'.")

        hours, minutes, seconds, millis = match.groups()
        return (
            int(hours or 0) * 3600
            + int(minutes) * 60
            + int(seconds)
            + int(millis) / 1000
        )

    def _extract_speaker_and_text(
            self, text_lines: list[str]) -> tuple[str | None, str]:
        """Return the speaker and the plain text of a cue.

        Arguments:
        text_lines -- the lines of the cue after its timing line

        The speaker is the name in the first voice tag, or None when
        there is no voice tag. The text has all tags removed, and line
        breaks and repeated spaces replaced by single spaces. Character
        references such as "&amp;" are resolved in speaker and text.
        """
        raw = " ".join(text_lines)

        voice = self._VOICE_TAG.search(raw)
        speaker = (
            html.unescape(voice.group(1)).strip() if voice else None)

        without_tags = self._ANY_TAG.sub("", raw)
        text = " ".join(html.unescape(without_tags).split())
        return speaker, text
