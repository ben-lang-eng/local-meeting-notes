"""Tests for format_timecode."""

import pytest

from meeting_notes.timecode import format_timecode


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        (0, "00:00:00"),
        (0.999, "00:00:00"),
        (1, "00:00:01"),
        (59.9, "00:00:59"),
        (60, "00:01:00"),
        (3599, "00:59:59"),
        (3600, "01:00:00"),
        (3723.25, "01:02:03"),
        (360000, "100:00:00"),
    ],
)
def test_format_timecode_shows_hours_minutes_and_seconds(
        seconds: float, expected: str) -> None:
    """Show a time with two digits each and drop fractions."""
    assert format_timecode(seconds) == expected


@pytest.mark.parametrize("seconds", [-0.001, -1, -3600])
def test_format_timecode_rejects_negative_time(seconds: float) -> None:
    """Refuse a time before the start of the meeting."""
    with pytest.raises(ValueError, match="negative"):
        format_timecode(seconds)
