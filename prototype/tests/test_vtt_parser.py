"""Tests for VttParser, ordered by the ZOMBIES checklist."""

from pathlib import Path

import pytest

from meeting_notes.segment import Segment
from meeting_notes.transcript_parser import (
    TranscriptFormatError,
    TranscriptParser,
    VttParser,
)

SAMPLE_MEETING = (
    Path(__file__).resolve().parents[2]
    / "data" / "samples" / "kundenportal-meeting.vtt"
)


@pytest.fixture
def parser() -> VttParser:
    """Return a fresh parser for each test."""
    return VttParser()


# Zero

@pytest.mark.parametrize("text", ["", "\n\n", "   \n\t\n", "﻿"])
def test_parse_text_without_content_raises_error(
        parser: VttParser, text: str) -> None:
    """Reject a file that has no content at all."""
    with pytest.raises(TranscriptFormatError, match="empty"):
        parser.parse(text)


def test_parse_header_only_returns_no_segments(parser: VttParser) -> None:
    """Accept a valid file that has no cues."""
    text = "WEBVTT\n"

    segments = parser.parse(text)

    assert segments == []


# One

def test_parse_single_cue_returns_one_segment(parser: VttParser) -> None:
    """Read every field of a single cue."""
    text = (
        "WEBVTT\n"
        "\n"
        "1\n"
        "00:00:04.000 --> 00:00:08.400\n"
        "<v Sandra Keller>Fangen wir an.</v>\n"
    )

    segments = parser.parse(text)

    assert segments == [
        Segment(
            cue_index=1,
            speaker="Sandra Keller",
            start_seconds=4.0,
            end_seconds=8.4,
            text="Fangen wir an.",
        )
    ]


# Many

def test_parse_several_cues_keeps_file_order(parser: VttParser) -> None:
    """Number the cues by position and keep their order."""
    text = (
        "WEBVTT\n"
        "\n"
        "00:00:01.000 --> 00:00:02.000\n"
        "<v Anna>Eins.</v>\n"
        "\n"
        "00:00:03.000 --> 00:00:04.000\n"
        "<v Luca>Zwei.</v>\n"
        "\n"
        "00:00:05.000 --> 00:00:06.000\n"
        "<v Anna>Drei.</v>\n"
    )

    segments = parser.parse(text)

    assert [s.cue_index for s in segments] == [1, 2, 3]
    assert [s.speaker for s in segments] == ["Anna", "Luca", "Anna"]
    assert [s.text for s in segments] == ["Eins.", "Zwei.", "Drei."]


def test_parse_sample_meeting_returns_all_cues(parser: VttParser) -> None:
    """Read the sample meeting with all its cues and speakers."""
    text = SAMPLE_MEETING.read_text(encoding="utf-8")

    segments = parser.parse(text)

    assert len(segments) == 122
    assert len({s.speaker for s in segments}) == 5
    assert segments[0].cue_index == 1
    assert segments[-1].cue_index == 122


def test_parse_overlapping_cues_are_accepted(parser: VttParser) -> None:
    """Keep cues that overlap or are out of order, in file order."""
    text = (
        "WEBVTT\n"
        "\n"
        "00:00:10.000 --> 00:00:15.000\n"
        "<v Anna>Später.</v>\n"
        "\n"
        "00:00:05.000 --> 00:00:12.000\n"
        "<v Luca>Früher.</v>\n"
    )

    segments = parser.parse(text)

    assert [s.start_seconds for s in segments] == [10.0, 5.0]


# Boundaries

@pytest.mark.parametrize(
    ("timestamp", "expected_seconds"),
    [
        ("00:00:00.000", 0.0),
        ("00:00.000", 0.0),
        ("01:02.500", 62.5),
        ("01:02:03.250", 3723.25),
        ("00:59:59.999", 3599.999),
        ("100:00:00.000", 360000.0),
    ],
)
def test_parse_valid_timestamp_is_converted_to_seconds(
        parser: VttParser, timestamp: str, expected_seconds: float) -> None:
    """Convert timestamps with and without hours to seconds."""
    text = f"WEBVTT\n\n{timestamp} --> 200:00:00.000\nText.\n"

    segments = parser.parse(text)

    assert segments[0].start_seconds == pytest.approx(expected_seconds)


def test_parse_cue_with_equal_start_and_end_is_accepted(
        parser: VttParser) -> None:
    """Accept a cue of zero length."""
    text = "WEBVTT\n\n00:00:05.000 --> 00:00:05.000\nText.\n"

    segments = parser.parse(text)

    assert segments[0].start_seconds == segments[0].end_seconds


def test_parse_cue_ending_before_start_raises_error(
        parser: VttParser) -> None:
    """Reject a cue whose end time is before its start time."""
    text = "WEBVTT\n\n00:00:05.000 --> 00:00:04.999\nText.\n"

    with pytest.raises(TranscriptFormatError, match="Cue 1 ends before"):
        parser.parse(text)


@pytest.mark.parametrize(
    "timestamp",
    [
        "00:60:00.000",
        "00:00:60.000",
        "-00:00:05.000",
        "00:00:05",
        "00:00:05,000",
        "00:00:05.00",
        "five",
    ],
)
def test_parse_invalid_timestamp_raises_error(
        parser: VttParser, timestamp: str) -> None:
    """Reject a timestamp that is out of range or malformed."""
    text = f"WEBVTT\n\n{timestamp} --> 00:10:00.000\nText.\n"

    with pytest.raises(TranscriptFormatError, match="Cue 1 has an invalid"):
        parser.parse(text)


# Interfaces

def test_parse_cue_without_speaker_has_no_speaker(parser: VttParser) -> None:
    """Return None as speaker when the cue has no voice tag."""
    text = "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nNur Text.\n"

    segments = parser.parse(text)

    assert segments[0].speaker is None
    assert segments[0].text == "Nur Text."


def test_parse_text_identifier_is_numbered_by_position(
        parser: VttParser) -> None:
    """Number a cue by position when its identifier is not a number."""
    text = (
        "WEBVTT\n"
        "\n"
        "intro-a1b2\n"
        "00:00:01.000 --> 00:00:02.000\n"
        "<v Anna>Hallo.</v>\n"
    )

    segments = parser.parse(text)

    assert segments[0].cue_index == 1
    assert segments[0].text == "Hallo."


def test_parse_multi_line_cue_is_joined_with_spaces(
        parser: VttParser) -> None:
    """Join the lines of a cue into one line of text."""
    text = (
        "WEBVTT\n"
        "\n"
        "00:00:01.000 --> 00:00:04.000\n"
        "<v Anna>Erste Zeile\n"
        "zweite Zeile.</v>\n"
    )

    segments = parser.parse(text)

    assert segments[0].text == "Erste Zeile zweite Zeile."


def test_parse_markup_and_references_are_resolved(parser: VttParser) -> None:
    """Remove tags and resolve character references in the text."""
    text = (
        "WEBVTT\n"
        "\n"
        "00:00:01.000 --> 00:00:04.000\n"
        "<v.loud Anna Widmer>Kosten &amp; <b>Termine</b></v>\n"
    )

    segments = parser.parse(text)

    assert segments[0].speaker == "Anna Widmer"
    assert segments[0].text == "Kosten & Termine"


def test_parse_references_in_speaker_name_are_resolved(
        parser: VttParser) -> None:
    """Resolve character references in the name of the speaker."""
    text = (
        "WEBVTT\n"
        "\n"
        "00:00:01.000 --> 00:00:04.000\n"
        "<v Meier &amp; Söhne>Guten Tag.</v>\n"
    )

    segments = parser.parse(text)

    assert segments[0].speaker == "Meier & Söhne"


def test_parse_non_ascii_text_is_preserved(parser: VttParser) -> None:
    """Keep umlauts and other non-ASCII characters unchanged."""
    text = (
        "WEBVTT\n"
        "\n"
        "00:00:01.000 --> 00:00:04.000\n"
        "<v Zoë Müller>Grüezi, Säntis für CHF 3'200 – ça va?</v>\n"
    )

    segments = parser.parse(text)

    assert segments[0].speaker == "Zoë Müller"
    assert segments[0].text == "Grüezi, Säntis für CHF 3'200 – ça va?"


def test_parse_note_and_style_blocks_are_ignored(parser: VttParser) -> None:
    """Skip blocks that carry no speech."""
    text = (
        "WEBVTT\n"
        "\n"
        "NOTE Exportiert am 2. Dezember\n"
        "\n"
        "STYLE\n"
        "::cue { color: white }\n"
        "\n"
        "00:00:01.000 --> 00:00:02.000\n"
        "<v Anna>Hallo.</v>\n"
    )

    segments = parser.parse(text)

    assert len(segments) == 1
    assert segments[0].cue_index == 1


def test_parse_cue_settings_after_times_are_ignored(
        parser: VttParser) -> None:
    """Read the times when layout settings follow them."""
    text = (
        "WEBVTT\n"
        "\n"
        "00:00:01.000 --> 00:00:02.000 align:start position:10%\n"
        "<v Anna>Hallo.</v>\n"
    )

    segments = parser.parse(text)

    assert segments[0].end_seconds == 2.0


def test_parse_windows_line_endings_and_byte_order_mark(
        parser: VttParser) -> None:
    """Read a file saved on Windows with a byte order mark."""
    text = (
        "﻿WEBVTT\r\n"
        "\r\n"
        "00:00:01.000 --> 00:00:02.000\r\n"
        "<v Anna>Hallo.</v>\r\n"
    )

    segments = parser.parse(text)

    assert segments[0].text == "Hallo."


def test_parse_cue_without_text_is_left_out(parser: VttParser) -> None:
    """Leave out an empty cue but keep the numbering of the others."""
    text = (
        "WEBVTT\n"
        "\n"
        "00:00:01.000 --> 00:00:02.000\n"
        "<v Anna></v>\n"
        "\n"
        "00:00:03.000 --> 00:00:04.000\n"
        "<v Luca>Zwei.</v>\n"
    )

    segments = parser.parse(text)

    assert [s.cue_index for s in segments] == [2]


# Exceptions

@pytest.mark.parametrize(
    "text",
    [
        "00:00:01.000 --> 00:00:02.000\nHallo.\n",
        "WEBVTTX\n",
        "1\n00:00:01,000 --> 00:00:02,000\nHallo.\n",
    ],
)
def test_parse_text_without_header_raises_error(
        parser: VttParser, text: str) -> None:
    """Reject a file that does not start with the WEBVTT header."""
    with pytest.raises(TranscriptFormatError, match="WEBVTT header"):
        parser.parse(text)


def test_parse_block_without_times_raises_error(parser: VttParser) -> None:
    """Reject a cue that has no line with start and end time."""
    text = "WEBVTT\n\n1\n<v Anna>Hallo.</v>\n"

    with pytest.raises(TranscriptFormatError, match="Cue 1 has no line"):
        parser.parse(text)


def test_parse_error_names_the_position_of_the_cue(
        parser: VttParser) -> None:
    """Name the failing cue in the error message."""
    text = (
        "WEBVTT\n"
        "\n"
        "00:00:01.000 --> 00:00:02.000\n"
        "<v Anna>Gut.</v>\n"
        "\n"
        "00:00:03.000 --> kaputt\n"
        "<v Luca>Schlecht.</v>\n"
    )

    with pytest.raises(TranscriptFormatError, match="Cue 2"):
        parser.parse(text)


def test_transcript_parser_cannot_be_used_directly() -> None:
    """Refuse to create the abstract base class."""
    with pytest.raises(TypeError):
        TranscriptParser()
