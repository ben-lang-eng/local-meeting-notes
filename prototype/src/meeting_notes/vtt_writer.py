"""Writing transcript segments as a WebVTT file.

This is the counterpart of VttParser: what is written here can be read
back by the parser without loss.

Exports:
format_vtt_timestamp -- return seconds as a WebVTT timestamp
format_vtt -- return segments as the text of a WebVTT file
"""

import html
from collections.abc import Sequence

from meeting_notes.segment import Segment


def format_vtt_timestamp(seconds: float) -> str:
    """Return a time as a WebVTT timestamp, "HH:MM:SS.mmm".

    Arguments:
    seconds -- time counted from the start of the recording

    The time is rounded to the nearest millisecond.

    Raise ValueError if seconds is negative.
    """
    if seconds < 0:
        raise ValueError("seconds must not be negative.")

    total_millis = round(seconds * 1000)
    hours, remainder = divmod(total_millis, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


def format_vtt(segments: Sequence[Segment]) -> str:
    """Return segments as the text of a WebVTT file.

    Arguments:
    segments -- the segments to write, in spoken order

    Each segment becomes one cue, numbered with its cue index. The
    speaker goes into a voice tag when it is known. Characters that
    have a meaning in WebVTT are written as character references.
    """
    blocks = ["WEBVTT"]
    for segment in segments:
        text = html.escape(segment.text, quote=False)
        if segment.speaker is not None:
            speaker = html.escape(segment.speaker, quote=False)
            text = f"<v {speaker}>{text}</v>"

        start = format_vtt_timestamp(segment.start_seconds)
        end = format_vtt_timestamp(segment.end_seconds)
        blocks.append(f"{segment.cue_index}\n{start} --> {end}\n{text}")
    return "\n\n".join(blocks) + "\n"
