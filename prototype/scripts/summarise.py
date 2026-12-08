"""Summarise a transcript file from the terminal.

The transcript is read and split into sections. The language model
takes notes on each section and writes a short overview; the decisions
and action items of all sections are then listed with their times.

The script needs a running Ollama server with the language model
named in meeting_notes/settings.py. A run takes a few minutes.

Usage, from the prototype folder:

    PYTHONPATH=src python scripts/summarise.py TRANSCRIPT

Example:

    PYTHONPATH=src python scripts/summarise.py \\
        ../data/samples/kundenportal-meeting.vtt
"""

import argparse
import sys
from pathlib import Path

from meeting_notes.chunk import Chunk
from meeting_notes.importer import EmptyTranscriptError, import_transcript
from meeting_notes.language_model import LanguageModelError
from meeting_notes.meeting_summary import MeetingSummary
from meeting_notes.pipeline import create_summariser
from meeting_notes.timecode import format_timecode
from meeting_notes.transcript_parser import TranscriptFormatError
from meeting_notes.transcript_store import TranscriptStore


def summarise_file(transcript: Path) -> MeetingSummary:
    """Return the summary of a transcript file.

    Arguments:
    transcript -- path of the transcript file

    Raise the errors of import and of the language model.
    """
    with TranscriptStore() as store:
        meeting_id = import_transcript(transcript, store)
        segments = store.get_segments(meeting_id)
    return create_summariser().summarise(segments)


def format_sources(sections: tuple[Chunk, ...]) -> str:
    """Return the times of the sections an item comes from.

    Arguments:
    sections -- the sections of the transcript behind an item
    """
    if not sections:
        return "source not confirmed"
    return ", ".join(
        f"{format_timecode(section.start_seconds)}"
        f" - {format_timecode(section.end_seconds)}"
        for section in sections
    )


def print_summary(summary: MeetingSummary) -> None:
    """Print a summary with its decisions and action items.

    Arguments:
    summary -- the summary to show
    """
    print(f"Summary\n\n{summary.text}\n")

    print("Decisions\n")
    for decision in summary.decisions:
        print(f"- {decision.text}\n  [{format_sources(decision.sections)}]")

    print("\nAction items\n")
    for item in summary.action_items:
        task = item.task
        owner = task.owner or "nobody named"
        due = f", due {task.due}" if task.due else ""
        print(
            f"- {owner}: {task.description}{due}\n"
            f"  [{format_sources(item.sections)}]")


def main() -> int:
    """Summarise the transcript given on the command line.

    Return 0 on success and 1 when an error was reported.
    """
    parser = argparse.ArgumentParser(
        description="Summarise a meeting transcript.")
    parser.add_argument("transcript", type=Path, help="path of a .vtt file")
    arguments = parser.parse_args()

    try:
        summary = summarise_file(arguments.transcript)
    except (FileNotFoundError, TranscriptFormatError, EmptyTranscriptError,
            LanguageModelError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print_summary(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
