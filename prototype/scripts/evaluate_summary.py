"""Summarise the sample meeting and write a report for checking by hand.

The report shows the summary, then the expected decisions and action
items of the sample meeting beside those the model produced. Two
things are judged by a person: whether each expected item appears
(completeness), and whether each produced item is supported by the
transcript (faithfulness). The summary of each section is listed at
the end.

The script needs a running Ollama server with the language model
named in meeting_notes/settings.py. A run takes a few minutes.

Usage, from the prototype folder:

    PYTHONPATH=src python scripts/evaluate_summary.py REPORT_FILE
"""

import argparse
import json
import time
from pathlib import Path

from meeting_notes.chunk import Chunk
from meeting_notes.meeting_summary import MeetingSummary, Task
from meeting_notes.pipeline import create_summariser
from meeting_notes.settings import LANGUAGE_MODEL, SUMMARY_SECTION_WORDS
from meeting_notes.transcript_parser import VttParser

SAMPLE_FOLDER = Path(__file__).resolve().parents[2] / "data" / "samples"
TRANSCRIPT_FILE = SAMPLE_FOLDER / "kundenportal-meeting.vtt"
QUESTIONS_FILE = SAMPLE_FOLDER / "kundenportal-questions.json"


def format_cues(sections: tuple[Chunk, ...]) -> str:
    """Return the cue ranges of the sections an item comes from.

    Arguments:
    sections -- the sections of the transcript behind an item
    """
    if not sections:
        return "not confirmed"
    return ", ".join(
        f"{section.first_cue}-{section.last_cue}" for section in sections)


def format_task(task: Task) -> str:
    """Return a task as "owner: description (due)".

    Arguments:
    task -- the task to show
    """
    owner = task.owner or "nobody named"
    due = task.due or "no deadline"
    return f"{owner}: {task.description} ({due})"


def format_expected(expected: dict[str, object]) -> list[str]:
    """Return the report lines for the expected items.

    Arguments:
    expected -- the content of the question file
    """
    lines = [
        "## Expected decisions",
        "",
        "| Decision | Cues | Found? |",
        "|---|---|---|",
    ]
    for decision in expected["decisions"]:
        lines.append(f"| {decision['text']} | {decision['passages']} | |")

    lines += [
        "",
        "## Expected action items",
        "",
        "| Owner | Task | Due | Cues | Found? |",
        "|---|---|---|---|---|",
    ]
    for item in expected["action_items"]:
        lines.append(
            f"| {item['owner']} | {item['task']} | {item['due'] or '-'}"
            f" | {item['passages']} | |")
    return lines + [""]


def format_produced(summary: MeetingSummary) -> list[str]:
    """Return the report lines for what the model produced.

    Arguments:
    summary -- the summary of the sample meeting
    """
    lines = [
        "## Summary",
        "",
        summary.text,
        "",
        "## Produced decisions",
        "",
        "| Decision | Cues | Supported? |",
        "|---|---|---|",
    ]
    for decision in summary.decisions:
        lines.append(
            f"| {decision.text} | {format_cues(decision.sections)} | |")

    lines += [
        "",
        "## Produced action items",
        "",
        "| Action item | Cues | Supported? |",
        "|---|---|---|",
    ]
    for item in summary.action_items:
        lines.append(
            f"| {format_task(item.task)} | {format_cues(item.sections)} | |")
    return lines + [""]


def format_section_notes(summary: MeetingSummary) -> list[str]:
    """Return the report lines for the notes on each section.

    Arguments:
    summary -- the summary of the sample meeting
    """
    lines = ["## Notes on each section", ""]
    for number, notes in enumerate(summary.section_notes, start=1):
        section = notes.section
        lines += [
            f"### Part {number}, cues {section.first_cue}-{section.last_cue}",
            "",
            notes.summary,
            "",
            "Decisions:",
            "",
        ]
        lines += [f"- {text}" for text in notes.decisions] or ["- none"]
        lines += ["", "Action items:", ""]
        lines += [
            f"- {format_task(task)}" for task in notes.tasks] or ["- none"]
        lines.append("")
    return lines


def main() -> None:
    """Summarise the sample meeting and write the report file."""
    parser = argparse.ArgumentParser(
        description="Summarise the sample meeting and write a report.")
    parser.add_argument("report", type=Path, help="file to write")
    arguments = parser.parse_args()

    segments = VttParser().parse(TRANSCRIPT_FILE.read_text(encoding="utf-8"))
    expected = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))

    started = time.monotonic()
    summary = create_summariser().summarise(segments)
    seconds = time.monotonic() - started

    lines = [
        "# Summary evaluation",
        "",
        f"- Language model: `{LANGUAGE_MODEL}`",
        f"- Section size: {SUMMARY_SECTION_WORDS} words;"
        f" sections: {len(summary.section_notes)}",
        f"- Time: {seconds:.0f} s",
        f"- Produced: {len(summary.decisions)} decisions and"
        f" {len(summary.action_items)} action items",
        f"- Expected: {len(expected['decisions'])} decisions and"
        f" {len(expected['action_items'])} action items",
        "",
        "The columns \"Found?\" and \"Supported?\" are filled in by hand.",
        "",
    ]
    lines += format_produced(summary)
    lines += format_expected(expected)
    lines += format_section_notes(summary)
    arguments.report.write_text("\n".join(lines), encoding="utf-8")
    print(f"Report written to {arguments.report} after {seconds:.0f} s")


if __name__ == "__main__":
    main()
