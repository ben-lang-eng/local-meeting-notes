"""Tests for the functions that write WebVTT."""

import pytest

from meeting_notes.segment import Segment
from meeting_notes.transcript_parser import VttParser
from meeting_notes.vtt_writer import format_vtt, format_vtt_timestamp


# Timestamps

@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        (0, "00:00:00.000"),
        (0.0004, "00:00:00.000"),
        (0.0006, "00:00:00.001"),
        (1.5, "00:00:01.500"),
        (59.9996, "00:01:00.000"),
        (3723.25, "01:02:03.250"),
        (360000, "100:00:00.000"),
    ],
)
def test_format_vtt_timestamp_rounds_to_milliseconds(
        seconds: float, expected: str) -> None:
    """Write hours, minutes, seconds and milliseconds."""
    assert format_vtt_timestamp(seconds) == expected


@pytest.mark.parametrize("seconds", [-0.001, -5])
def test_format_vtt_timestamp_rejects_negative_time(seconds: float) -> None:
    """Refuse a time before the start of the recording."""
    with pytest.raises(ValueError, match="negative"):
        format_vtt_timestamp(seconds)


# Zero

def test_format_vtt_without_segments_is_only_the_header() -> None:
    """Write a valid file that contains no cues."""
    assert format_vtt([]) == "WEBVTT\n"


# One

def test_format_vtt_writes_one_cue_per_segment() -> None:
    """Write number, times and text with the speaker in a voice tag."""
    segment = Segment(1, "Sandra Keller", 4.0, 8.4, "Fangen wir an.")

    text = format_vtt([segment])

    assert text == (
        "WEBVTT\n"
        "\n"
        "1\n"
        "00:00:04.000 --> 00:00:08.400\n"
        "<v Sandra Keller>Fangen wir an.</v>\n"
    )


def test_format_vtt_segment_without_speaker_has_no_voice_tag() -> None:
    """Write the plain text when the speaker is unknown."""
    segment = Segment(1, None, 0.0, 2.0, "Nur Text.")

    text = format_vtt([segment])

    assert text.endswith("00:00:00.000 --> 00:00:02.000\nNur Text.\n")


# Many

def test_format_vtt_separates_cues_with_a_blank_line() -> None:
    """Write several cues in order, each as its own block."""
    segments = [
        Segment(1, None, 0.0, 1.0, "Eins."),
        Segment(2, None, 1.0, 2.0, "Zwei."),
    ]

    text = format_vtt(segments)

    assert text == (
        "WEBVTT\n"
        "\n"
        "1\n00:00:00.000 --> 00:00:01.000\nEins.\n"
        "\n"
        "2\n00:00:01.000 --> 00:00:02.000\nZwei.\n"
    )


# Interfaces

@pytest.mark.parametrize(
    "segments",
    [
        [],
        [Segment(1, None, 0.5, 3.25, "Grüezi – ça va? 3'200 CHF")],
        [Segment(1, "Zoë Müller", 0.0, 2.0, "Kosten & Termine: a < b > c")],
        [
            Segment(1, "Anna", 0.0, 2.5, "Eins."),
            Segment(2, None, 2.5, 4.0, "Zwei."),
            Segment(3, "Luca & Co", 3600.0, 3605.125, "Drei."),
        ],
    ],
)
def test_written_transcript_is_read_back_unchanged(
        segments: list[Segment]) -> None:
    """Give the parser exactly the segments that were written."""
    text = format_vtt(segments)

    assert VttParser().parse(text) == segments
