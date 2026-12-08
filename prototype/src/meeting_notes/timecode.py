"""Showing a time within a meeting as text.

Exports:
format_timecode -- return seconds as hours, minutes and seconds
"""


def format_timecode(seconds: float) -> str:
    """Return a time within a meeting as "HH:MM:SS".

    Arguments:
    seconds -- time counted from the start of the meeting

    Fractions of a second are dropped.

    Raise ValueError if seconds is negative.
    """
    if seconds < 0:
        raise ValueError("seconds must not be negative.")

    whole_seconds = int(seconds)
    hours, remainder = divmod(whole_seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"
