"""Tests for MeetingSummariser, ordered by the ZOMBIES checklist."""

import json

import pytest

from fake_language_model import FakeLanguageModel
from meeting_notes.chunk import Chunk
from meeting_notes.chunker import Chunker
from meeting_notes.language_model import LanguageModelError
from meeting_notes.meeting_summary import (
    ActionItem,
    Decision,
    MeetingSummary,
    SectionNotes,
    Task,
)
from meeting_notes.segment import Segment
from meeting_notes.summariser import SECTION_SCHEMA, MeetingSummariser

# Four segments of three words each. With a limit of six words and no
# overlap they form two sections: cues 1-2 and cues 3-4.
SEGMENTS = [
    Segment(1, "Anna", 0.0, 5.0, "Punkt Nummer eins"),
    Segment(2, "Luca", 6.0, 10.0, "Punkt Nummer zwei"),
    Segment(3, "Anna", 70.0, 75.0, "Punkt Nummer drei"),
    Segment(4, "Luca", 76.0, 80.0, "Punkt Nummer vier"),
]
FIRST_SECTION = Chunk(
    1, 1, 2, 0.0, 10.0, "Anna: Punkt Nummer eins\nLuca: Punkt Nummer zwei")
SECOND_SECTION = Chunk(
    2, 3, 4, 70.0, 80.0, "Anna: Punkt Nummer drei\nLuca: Punkt Nummer vier")
OVERVIEW = "Die Sitzung legte den Termin fest."


def section_reply(
        summary: str = "Besprochen wurde der Termin.",
        decisions: list[object] | None = None,
        action_items: list[object] | None = None) -> str:
    """Return a model reply with notes on one section.

    Arguments:
    summary -- the summary of the section
    decisions -- the decisions (default: none)
    action_items -- the action item entries (default: none)
    """
    return json.dumps({
        "decisions": decisions or [],
        "action_items": action_items or [],
        "summary": summary,
    })


def task_entry(owner: str, task: str, due: str) -> dict[str, str]:
    """Return an action item entry as the model would write it.

    Arguments:
    owner -- name of the person
    task -- what the person will do
    due -- the deadline, or an empty text
    """
    return {"owner": owner, "task": task, "due": due}


def make_summariser(
        model: FakeLanguageModel, max_words: int = 6,
        language: str = "German") -> MeetingSummariser:
    """Return a summariser with small sections that do not overlap.

    Arguments:
    model -- the language model the summariser uses
    max_words -- word limit of a section (default 6)
    language -- language of the summary (default "German")
    """
    chunker = Chunker(max_words=max_words, overlap_cues=0)
    return MeetingSummariser(model, chunker, language)


# Zero

def test_summarise_no_segments_returns_empty_summary() -> None:
    """Return an empty summary without calling the language model."""
    model = FakeLanguageModel()

    summary = make_summariser(model).summarise([])

    assert summary == MeetingSummary("", (), (), ())
    assert model.calls == []


def test_summarise_sections_without_items_have_empty_lists() -> None:
    """Return the overview alone when nothing was decided."""
    model = FakeLanguageModel(section_reply(), section_reply(), OVERVIEW)

    summary = make_summariser(model).summarise(SEGMENTS)

    assert summary.text == OVERVIEW
    assert summary.decisions == ()
    assert summary.action_items == ()


# One

def test_summarise_one_section_uses_its_summary_as_overview() -> None:
    """Return the notes of the only section after a single call."""
    model = FakeLanguageModel(section_reply(
        "Es ging um den Kundenbrief.",
        ["Versand im Januar."],
        [task_entry("Luca Meier", "Brief entwerfen", "12. Dezember")]))

    summary = make_summariser(model, max_words=100).summarise(SEGMENTS)

    section = summary.section_notes[0].section
    expected_task = Task("Luca Meier", "Brief entwerfen", "12. Dezember")
    assert len(model.calls) == 1
    assert (section.first_cue, section.last_cue) == (1, 4)
    assert summary.text == "Es ging um den Kundenbrief."
    assert summary.decisions == (Decision("Versand im Januar.", (section,)),)
    assert summary.action_items == (ActionItem(expected_task, (section,)),)


# Many

def test_summarise_joins_the_notes_of_all_sections() -> None:
    """Keep every item with the section it was found in."""
    model = FakeLanguageModel(
        section_reply(
            "Teil eins.", ["Go-live am 1. Februar."],
            [task_entry("Marco", "Tests machen", "")]),
        section_reply(
            "Teil zwei.", ["Go-live am 9. Februar."],
            [task_entry("Sandra", "Protokoll führen", "Freitag")]),
        OVERVIEW,
    )

    summary = make_summariser(model).summarise(SEGMENTS)

    assert len(model.calls) == 3
    assert summary.text == OVERVIEW
    assert summary.decisions == (
        Decision("Go-live am 1. Februar.", (FIRST_SECTION,)),
        Decision("Go-live am 9. Februar.", (SECOND_SECTION,)),
    )
    assert summary.action_items == (
        ActionItem(Task("Marco", "Tests machen", None), (FIRST_SECTION,)),
        ActionItem(
            Task("Sandra", "Protokoll führen", "Freitag"),
            (SECOND_SECTION,)),
    )
    assert summary.section_notes == (
        SectionNotes(
            FIRST_SECTION, "Teil eins.", ("Go-live am 1. Februar.",),
            (Task("Marco", "Tests machen", None),)),
        SectionNotes(
            SECOND_SECTION, "Teil zwei.", ("Go-live am 9. Februar.",),
            (Task("Sandra", "Protokoll führen", "Freitag"),)),
    )


def test_summarise_lists_a_repeated_item_once_with_both_sections() -> None:
    """Merge items that two sections word the same, ignoring case."""
    model = FakeLanguageModel(
        section_reply(
            decisions=["Go-live am 9. Februar."],
            action_items=[task_entry("Sandra", "Vertrag klären", "")]),
        section_reply(
            decisions=["go-live  am 9. februar."],
            action_items=[task_entry("sandra", "Vertrag  klären", "")]),
        OVERVIEW,
    )

    summary = make_summariser(model).summarise(SEGMENTS)

    assert summary.decisions == (
        Decision("Go-live am 9. Februar.", (FIRST_SECTION, SECOND_SECTION)),)
    assert summary.action_items == (
        ActionItem(
            Task("Sandra", "Vertrag klären", None),
            (FIRST_SECTION, SECOND_SECTION)),)


def test_summarise_shows_each_section_to_the_model() -> None:
    """Give the model the text of one section per call, between tags."""
    model = FakeLanguageModel(section_reply(), section_reply(), OVERVIEW)

    make_summariser(model).summarise(SEGMENTS)

    assert model.calls[0][1] == (
        "<transcript>\n"
        "Anna: Punkt Nummer eins\n"
        "Luca: Punkt Nummer zwei\n"
        "</transcript>\n"
        "\n"
        "Write in German."
    )
    assert "Anna: Punkt Nummer drei" in model.calls[1][1]


def test_summarise_writes_overview_from_section_summaries() -> None:
    """Give the model the numbered section summaries, as free text."""
    model = FakeLanguageModel(
        section_reply("Teil eins."), section_reply("Teil zwei."),
        f"  {OVERVIEW}\n")

    summary = make_summariser(model).summarise(SEGMENTS)

    instructions, prompt, schema = model.calls[2]
    assert "three to five sentences in German" in instructions
    assert schema is None
    assert prompt == (
        "<notes>\n"
        "Part 1: Teil eins.\n"
        "Part 2: Teil zwei.\n"
        "</notes>\n"
        "\n"
        "Write the overview in German."
    )
    assert summary.text == OVERVIEW


# Boundaries

def test_summarise_drops_blank_entries_of_a_section() -> None:
    """Leave out decisions and tasks without text; keep blank fields."""
    tasks = [
        task_entry(" ", "Vertrag unterschreiben", " "),
        task_entry("Anna", "  ", "Freitag"),
    ]
    model = FakeLanguageModel(
        section_reply("Teil.", ["", "  ", "Entschieden."], tasks))

    summary = make_summariser(model, max_words=100).summarise(SEGMENTS)

    texts = [decision.text for decision in summary.decisions]
    tasks_found = [item.task for item in summary.action_items]
    assert texts == ["Entschieden."]
    assert tasks_found == [Task(None, "Vertrag unterschreiben", None)]


def test_summarise_keeps_tasks_that_differ_in_owner_or_deadline() -> None:
    """Treat another owner or deadline as another task."""
    model = FakeLanguageModel(
        section_reply(action_items=[
            task_entry("Anna", "Bericht schreiben", "Freitag"),
            task_entry("Luca", "Bericht schreiben", "Freitag"),
        ]),
        section_reply(action_items=[
            task_entry("Anna", "Bericht schreiben", "Montag"),
        ]),
        OVERVIEW,
    )

    summary = make_summariser(model).summarise(SEGMENTS)

    assert len(summary.action_items) == 3


# Interfaces

def test_summarise_passes_instructions_and_schema() -> None:
    """Use the section instructions and schema for every section."""
    model = FakeLanguageModel(section_reply(), section_reply(), OVERVIEW)

    make_summariser(model).summarise(SEGMENTS)

    assert [call[2] for call in model.calls[:2]] == [
        SECTION_SCHEMA, SECTION_SCHEMA]
    assert "Write everything in German." in model.calls[0][0]
    assert '"decisions"' in model.calls[0][0]


def test_summarise_names_the_chosen_language() -> None:
    """Ask for the language given when the summariser was created."""
    model = FakeLanguageModel(section_reply(), section_reply(), OVERVIEW)

    make_summariser(model, language="English").summarise(SEGMENTS)

    assert "Write everything in English." in model.calls[0][0]
    assert model.calls[0][1].endswith("Write in English.")
    assert "sentences in English" in model.calls[2][0]
    assert model.calls[2][1].endswith("Write the overview in English.")


# Exceptions

@pytest.mark.parametrize(
    "reply",
    [
        "Kein JSON.",
        '{"summary": "Text.", "decisions": []}',
        '{"summary": 5, "decisions": [], "action_items": []}',
        '{"summary": "Text.", "decisions": "eine", "action_items": []}',
        '{"summary": "Text.", "decisions": [7], "action_items": []}',
        '{"summary": "Text.", "decisions": [], "action_items": ["x"]}',
        '{"summary": "Text.", "decisions": [],'
        ' "action_items": [{"owner": "A", "task": "B"}]}',
    ],
)
def test_summarise_reports_unreadable_section_reply(reply: str) -> None:
    """Reject notes that are not in the expected form."""
    model = FakeLanguageModel(reply)

    with pytest.raises(LanguageModelError, match="could not be read"):
        make_summariser(model, max_words=100).summarise(SEGMENTS)


def test_summarise_passes_on_failure_of_the_language_model() -> None:
    """Let the caller see that the model could not summarise."""
    model = FakeLanguageModel(failing=True)

    with pytest.raises(LanguageModelError):
        make_summariser(model).summarise(SEGMENTS)


def test_summarise_passes_on_failure_while_writing_the_overview() -> None:
    """Report a failure of the last call, after the notes were taken."""
    model = FakeLanguageModel(section_reply(), section_reply())

    with pytest.raises(LanguageModelError):
        make_summariser(model).summarise(SEGMENTS)


@pytest.mark.parametrize("language", ["", "   "])
def test_summariser_rejects_blank_language(language: str) -> None:
    """Refuse to be created without a language for the summary."""
    with pytest.raises(ValueError, match="language"):
        make_summariser(FakeLanguageModel(), language=language)
