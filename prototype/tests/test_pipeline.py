"""Tests for the functions that put the prototype together.

Creating the parts needs no running Ollama server; only using them
does. These tests therefore create the parts and call nothing.
"""

from collections.abc import Iterator

import pytest

from meeting_notes.indexer import MeetingIndexer
from meeting_notes.meeting_chat import MeetingChat
from meeting_notes.pipeline import (
    create_chat,
    create_indexer,
    create_summariser,
    create_transcriber,
)
from meeting_notes.summariser import MeetingSummariser
from meeting_notes.transcriber import Transcriber
from meeting_notes.vector_store import VectorStore


@pytest.fixture
def store() -> Iterator[VectorStore]:
    """Provide an empty in-memory store and close it afterwards."""
    with VectorStore() as vector_store:
        yield vector_store


def test_create_indexer_returns_an_indexer(store: VectorStore) -> None:
    """Build an indexer from the settings without contacting Ollama."""
    indexer = create_indexer(store)

    assert isinstance(indexer, MeetingIndexer)


def test_create_chat_returns_a_chat(store: VectorStore) -> None:
    """Build a chat from the settings without contacting Ollama."""
    chat = create_chat(store)

    assert isinstance(chat, MeetingChat)


def test_created_chat_answers_empty_meeting_without_models(
        store: VectorStore) -> None:
    """Report "not found" for a meeting that was never indexed."""
    answer = create_chat(store).ask(1, "Wann ist der Go-live?")

    assert answer.found is False


def test_create_chat_rejects_passage_count_below_one(
        store: VectorStore) -> None:
    """Refuse a passage count that gives the model no passages."""
    with pytest.raises(ValueError, match="passage_count"):
        create_chat(store, passage_count=0)


def test_create_summariser_returns_a_summariser() -> None:
    """Build a summariser from the settings without calling Ollama."""
    summariser = create_summariser()

    assert isinstance(summariser, MeetingSummariser)


def test_created_summariser_handles_empty_meeting_without_model() -> None:
    """Return an empty summary for a meeting without segments."""
    summary = create_summariser().summarise([])

    assert summary.text == ""


def test_create_transcriber_returns_a_transcriber() -> None:
    """Build a transcriber from the settings without loading a model."""
    transcriber = create_transcriber()

    assert isinstance(transcriber, Transcriber)
