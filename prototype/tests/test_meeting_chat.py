"""Tests for MeetingChat, ordered by the ZOMBIES checklist."""

import json
from collections.abc import Iterator

import pytest

from fake_embedder import FakeEmbedder
from fake_language_model import FakeLanguageModel
from meeting_notes.answer import Answer, Citation
from meeting_notes.chunk import Chunk
from meeting_notes.language_model import LanguageModelError
from meeting_notes.meeting_chat import (
    NOT_FOUND_TEXTS,
    REPLY_SCHEMA,
    MeetingChat,
)
from meeting_notes.retriever import Retriever
from meeting_notes.vector_store import VectorStore

QUESTION = "Wann ist der Go-live?"
NOT_FOUND_GERMAN = "Die Sitzung enthält keine Antwort auf diese Frage."

# Three passages whose vectors make the retriever rank them 2, 3, 1
# for the question vector [1.0, 0.0].
CHUNKS = [
    Chunk(1, 1, 2, 4.0, 20.0, "Sandra Keller: Geplant war der 15. Januar."),
    Chunk(2, 3, 4, 65.0, 90.5, "Petra Hofstetter: Go-live ist neu am 9. "
                               "Februar."),
    Chunk(3, 5, 6, 3725.0, 3740.0, "Sandra Keller: Ist notiert."),
]
VECTORS = [[0.0, 1.0], [1.0, 0.0], [1.0, 1.0]]


def make_reply(found: bool, answer: str, sources: list[object]) -> str:
    """Return a model reply in the expected JSON form.

    Arguments:
    found -- value of the found flag
    answer -- the answer text
    sources -- the passage numbers the model names
    """
    return json.dumps({"found": found, "answer": answer, "sources": sources})


def make_chat(
        store: VectorStore, model: FakeLanguageModel,
        passage_count: int = 3) -> MeetingChat:
    """Return a chat over the three stored passages.

    Arguments:
    store -- the store to fill with the passages
    model -- the language model the chat uses
    passage_count -- number of passages given to the model
    """
    store.add_chunks(1, CHUNKS)
    store.add_embeddings(
        "fake-model", [chunk.text for chunk in CHUNKS], VECTORS)
    retriever = Retriever(FakeEmbedder({QUESTION: [1.0, 0.0]}), store)
    return MeetingChat(retriever, model, passage_count)


@pytest.fixture
def store() -> Iterator[VectorStore]:
    """Provide an empty in-memory store and close it afterwards."""
    with VectorStore() as vector_store:
        yield vector_store


# Zero

def test_ask_meeting_without_passages_finds_nothing(
        store: VectorStore) -> None:
    """Report "not found" without calling the language model."""
    model = FakeLanguageModel()
    chat = MeetingChat(Retriever(FakeEmbedder(), store), model)

    answer = chat.ask(1, QUESTION)

    assert answer == Answer(QUESTION, NOT_FOUND_GERMAN, False, (), ())
    assert model.calls == []


def test_ask_reply_without_sources_is_not_confirmed(
        store: VectorStore) -> None:
    """Keep an answer that names no source, but mark it unconfirmed."""
    model = FakeLanguageModel(make_reply(True, "Am 9. Februar.", []))

    answer = make_chat(store, model).ask(1, QUESTION)

    assert answer.found is True
    assert answer.text == "Am 9. Februar."
    assert answer.citations == ()
    assert answer.sources_confirmed is False
    assert len(answer.consulted) == 3


# One

def test_ask_returns_answer_with_its_cited_passage(
        store: VectorStore) -> None:
    """Return the model's answer with the passage it named."""
    model = FakeLanguageModel(make_reply(True, "Am 9. Februar.", [2]))

    answer = make_chat(store, model).ask(1, QUESTION)

    assert answer.question == QUESTION
    assert answer.text == "Am 9. Februar."
    assert answer.found is True
    assert answer.citations == (Citation(2, CHUNKS[1]),)
    assert answer.sources_confirmed is True


# Many

def test_ask_numbers_passages_in_meeting_order(store: VectorStore) -> None:
    """Show the passages to the model in the order of the meeting."""
    model = FakeLanguageModel(make_reply(True, "Am 9. Februar.", [1, 3]))

    answer = make_chat(store, model).ask(1, QUESTION)

    assert answer.consulted == (
        Citation(1, CHUNKS[0]),
        Citation(2, CHUNKS[1]),
        Citation(3, CHUNKS[2]),
    )
    assert answer.citations == (
        Citation(1, CHUNKS[0]), Citation(3, CHUNKS[2]))


def test_ask_builds_prompt_from_passages_and_question(
        store: VectorStore) -> None:
    """Give the model instructions, schema, passages and question."""
    model = FakeLanguageModel(make_reply(True, "Am 9. Februar.", [2]))

    make_chat(store, model).ask(1, QUESTION)

    instructions, prompt, schema = model.calls[0]
    assert 'Write "answer" in German' in instructions
    assert "<passages>" in instructions
    assert schema == REPLY_SCHEMA
    assert prompt == (
        "<passages>\n"
        "[1] (00:00:04 - 00:00:20)\n"
        "Sandra Keller: Geplant war der 15. Januar.\n"
        "\n"
        "[2] (00:01:05 - 00:01:30)\n"
        "Petra Hofstetter: Go-live ist neu am 9. Februar.\n"
        "\n"
        "[3] (01:02:05 - 01:02:20)\n"
        "Sandra Keller: Ist notiert.\n"
        "</passages>\n"
        "\n"
        "Question: Wann ist der Go-live?\n"
        "\n"
        "Reply in German."
    )


# Boundaries

@pytest.mark.parametrize(
    ("passage_count", "expected_positions"),
    [(1, [2]), (2, [2, 3]), (3, [1, 2, 3]), (9, [1, 2, 3])],
)
def test_ask_gives_the_model_the_best_passages_only(
        store: VectorStore, passage_count: int,
        expected_positions: list[int]) -> None:
    """Consult as many of the best passages as the setting allows."""
    model = FakeLanguageModel(make_reply(True, "Am 9. Februar.", [1]))

    answer = make_chat(store, model, passage_count).ask(1, QUESTION)

    positions = [citation.chunk.position for citation in answer.consulted]
    assert positions == expected_positions


@pytest.mark.parametrize(
    ("sources", "expected_numbers"),
    [
        ([2, 2, 2], [2]),
        ([0, 4, -1, 99], []),
        ([3, 1], [1, 3]),
        (["2", 2.0, None, True, 2], [2]),
    ],
)
def test_ask_drops_invalid_and_repeated_source_numbers(
        store: VectorStore, sources: list[object],
        expected_numbers: list[int]) -> None:
    """Keep only source numbers of passages the model was given."""
    model = FakeLanguageModel(make_reply(True, "Am 9. Februar.", sources))

    answer = make_chat(store, model).ask(1, QUESTION)

    numbers = [citation.passage_number for citation in answer.citations]
    assert numbers == expected_numbers


@pytest.mark.parametrize("text", ["", "   "])
def test_ask_found_reply_without_text_counts_as_not_found(
        store: VectorStore, text: str) -> None:
    """Treat an empty answer as "not found" whatever the flag says."""
    model = FakeLanguageModel(make_reply(True, text, [2]))

    answer = make_chat(store, model).ask(1, QUESTION)

    assert answer.found is False
    assert answer.text == NOT_FOUND_GERMAN
    assert answer.citations == ()


# Interfaces

def test_ask_not_found_reply_has_no_citations(store: VectorStore) -> None:
    """Report "not found" with the fixed message and cite nothing."""
    model = FakeLanguageModel(
        make_reply(False, "This was not discussed.", [1, 2]))

    answer = make_chat(store, model).ask(1, "Wer macht das Marketing?")

    assert answer.found is False
    assert answer.text == NOT_FOUND_GERMAN
    assert answer.citations == ()
    assert answer.sources_confirmed is False
    assert len(answer.consulted) == 3


def test_ask_surrounding_spaces_of_the_answer_are_removed(
        store: VectorStore) -> None:
    """Return the answer text without leading or trailing spaces."""
    model = FakeLanguageModel(make_reply(True, "  Am 9. Februar.\n", [2]))

    answer = make_chat(store, model).ask(1, QUESTION)

    assert answer.text == "Am 9. Februar."


def test_ask_in_english_names_english_and_uses_its_message(
        store: VectorStore) -> None:
    """Ask for English answers and report "not found" in English."""
    model = FakeLanguageModel(make_reply(False, "", []))
    store.add_chunks(1, CHUNKS)
    store.add_embeddings(
        "fake-model", [chunk.text for chunk in CHUNKS], VECTORS)
    retriever = Retriever(FakeEmbedder({QUESTION: [1.0, 0.0]}), store)
    chat = MeetingChat(retriever, model, answer_language="English")

    answer = chat.ask(1, QUESTION)

    instructions, prompt, _ = model.calls[0]
    assert 'Write "answer" in English' in instructions
    assert prompt.endswith("Reply in English.")
    assert answer.text == NOT_FOUND_TEXTS["English"]


# Exceptions

@pytest.mark.parametrize("answer_language", ["", "german", "Klingon"])
def test_chat_rejects_unsupported_answer_language(
        store: VectorStore, answer_language: str) -> None:
    """Refuse a language for which there is no fixed message."""
    retriever = Retriever(FakeEmbedder(), store)

    with pytest.raises(ValueError, match="answer_language"):
        MeetingChat(
            retriever, FakeLanguageModel(), answer_language=answer_language)


@pytest.mark.parametrize("question", ["", "   ", "\n"])
def test_ask_rejects_blank_question(
        store: VectorStore, question: str) -> None:
    """Refuse a question without text and call no model."""
    model = FakeLanguageModel()

    with pytest.raises(ValueError, match="blank"):
        make_chat(store, model).ask(1, question)

    assert model.calls == []


@pytest.mark.parametrize(
    "reply",
    [
        "Am 9. Februar.",
        "[1, 2]",
        '{"found": true, "answer": "Am 9. Februar."}',
        '{"found": "yes", "answer": "Am 9. Februar.", "sources": [2]}',
        '{"found": true, "answer": 9, "sources": [2]}',
        '{"found": true, "answer": "Am 9. Februar.", "sources": 2}',
    ],
)
def test_ask_reports_reply_in_unexpected_form(
        store: VectorStore, reply: str) -> None:
    """Reject a reply that is not JSON with the expected fields."""
    model = FakeLanguageModel(reply)

    with pytest.raises(LanguageModelError, match="could not be read"):
        make_chat(store, model).ask(1, QUESTION)


def test_ask_passes_on_failure_of_the_language_model(
        store: VectorStore) -> None:
    """Let the caller see that the model could not answer."""
    model = FakeLanguageModel(failing=True)

    with pytest.raises(LanguageModelError):
        make_chat(store, model).ask(1, QUESTION)


@pytest.mark.parametrize("passage_count", [0, -1])
def test_chat_rejects_passage_count_below_one(
        store: VectorStore, passage_count: int) -> None:
    """Refuse a setting that gives the model no passages."""
    retriever = Retriever(FakeEmbedder(), store)

    with pytest.raises(ValueError, match="passage_count"):
        MeetingChat(retriever, FakeLanguageModel(), passage_count)
