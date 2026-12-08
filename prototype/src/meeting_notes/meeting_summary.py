"""The records for the summary of a meeting.

Exports:
Task -- something a person has to do, with an optional deadline
SectionNotes -- what was extracted from one section of a transcript
Decision -- a decision of the meeting, with the sections behind it
ActionItem -- a task of the meeting, with the sections behind it
MeetingSummary -- summary, decisions and action items of a meeting
"""

from dataclasses import dataclass

from meeting_notes.chunk import Chunk


@dataclass(frozen=True)
class Task:
    """Something a person has to do.

    Attributes:
    owner -- name of the person, or None when nobody was named
    description -- what has to be done
    due -- the deadline as stated in the meeting, or None
    """

    owner: str | None
    description: str
    due: str | None


@dataclass(frozen=True)
class SectionNotes:
    """What was extracted from one section of a transcript.

    Attributes:
    section -- the section of the transcript, with its cues and times
    summary -- what was discussed in the section
    decisions -- the decisions found in the section
    tasks -- the tasks found in the section
    """

    section: Chunk
    summary: str
    decisions: tuple[str, ...]
    tasks: tuple[Task, ...]


@dataclass(frozen=True)
class Decision:
    """A decision of the meeting.

    Attributes:
    text -- what was decided
    sections -- the sections of the transcript it comes from; empty
        when the model named no valid section
    """

    text: str
    sections: tuple[Chunk, ...]


@dataclass(frozen=True)
class ActionItem:
    """A task that came out of the meeting.

    Attributes:
    task -- who has to do what by when
    sections -- the sections of the transcript it comes from; empty
        when the model named no valid section
    """

    task: Task
    sections: tuple[Chunk, ...]


@dataclass(frozen=True)
class MeetingSummary:
    """Summary, decisions and action items of a meeting.

    Attributes:
    text -- the summary of the whole meeting
    decisions -- the decisions, each one once
    action_items -- the tasks, each one once
    section_notes -- what each section yielded before combining, kept
        so that the combined result can be checked
    """

    text: str
    decisions: tuple[Decision, ...]
    action_items: tuple[ActionItem, ...]
    section_notes: tuple[SectionNotes, ...]
