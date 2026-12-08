"""Tests for VectorStore, ordered by the ZOMBIES checklist."""

import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from meeting_notes.chunk import Chunk
from meeting_notes.vector_store import VectorStore

MODEL = "test-model"


def make_chunk(position: int, text: str | None = None) -> Chunk:
    """Return a chunk at the given position covering one cue.

    Arguments:
    position -- position of the chunk; also its cue index
    text -- text of the chunk (default: a text unique to the position)
    """
    return Chunk(
        position=position,
        first_cue=position,
        last_cue=position,
        start_seconds=float(position),
        end_seconds=float(position) + 0.5,
        text=text if text is not None else f"Anna: Abschnitt {position}",
    )


@pytest.fixture
def store() -> Iterator[VectorStore]:
    """Provide an empty in-memory store and close it afterwards."""
    with VectorStore() as vector_store:
        yield vector_store


# Zero

def test_new_store_has_nothing_for_a_meeting(store: VectorStore) -> None:
    """Return empty results for a meeting that was never stored."""
    assert store.get_chunks(1) == []
    assert store.missing_texts(1, MODEL) == []
    assert store.get_chunk_vectors(1, MODEL) == []


def test_add_no_chunks_removes_the_stored_chunks(store: VectorStore) -> None:
    """Leave a meeting without chunks when given an empty list."""
    store.add_chunks(1, [make_chunk(1)])

    store.add_chunks(1, [])

    assert store.get_chunks(1) == []


# One

def test_add_one_chunk_returns_it_unchanged(store: VectorStore) -> None:
    """Read back a single chunk exactly as it was stored."""
    chunk = Chunk(1, 3, 5, 12.5, 30.25, "Petra: Grüezi – 3'200 CHF")

    store.add_chunks(1, [chunk])

    assert store.get_chunks(1) == [chunk]


def test_chunk_with_vector_is_returned_as_a_pair(store: VectorStore) -> None:
    """Return a chunk together with the vector of its text."""
    chunk = make_chunk(1)
    store.add_chunks(1, [chunk])

    store.add_embeddings(MODEL, [chunk.text], [[0.25, -0.5, 1.0]])

    assert store.get_chunk_vectors(1, MODEL) == [(chunk, [0.25, -0.5, 1.0])]


# Many

def test_get_chunks_orders_by_position(store: VectorStore) -> None:
    """Return chunks by position whatever the order of storing."""
    chunks = [make_chunk(3), make_chunk(1), make_chunk(2)]

    store.add_chunks(1, chunks)

    positions = [chunk.position for chunk in store.get_chunks(1)]
    assert positions == [1, 2, 3]


def test_meetings_keep_their_own_chunks(store: VectorStore) -> None:
    """Keep the chunks of two meetings apart."""
    store.add_chunks(1, [make_chunk(1, "Erste Sitzung")])
    store.add_chunks(2, [make_chunk(1, "Zweite Sitzung")])

    assert [chunk.text for chunk in store.get_chunks(1)] == ["Erste Sitzung"]
    assert [chunk.text for chunk in store.get_chunks(2)] == ["Zweite Sitzung"]


def test_add_chunks_replaces_the_chunks_of_the_meeting(
        store: VectorStore) -> None:
    """Replace earlier chunks of the same meeting, not add to them."""
    store.add_chunks(1, [make_chunk(1), make_chunk(2), make_chunk(3)])

    store.add_chunks(1, [make_chunk(1, "Neu")])

    assert [chunk.text for chunk in store.get_chunks(1)] == ["Neu"]


def test_missing_texts_lists_only_texts_without_vector(
        store: VectorStore) -> None:
    """List the chunk texts that still need to be embedded."""
    chunks = [make_chunk(1), make_chunk(2), make_chunk(3)]
    store.add_chunks(1, chunks)

    store.add_embeddings(MODEL, [chunks[1].text], [[1.0, 0.0]])

    assert store.missing_texts(1, MODEL) == [chunks[0].text, chunks[2].text]


def test_vectors_of_different_embedders_are_kept_apart(
        store: VectorStore) -> None:
    """Return only the vectors of the embedder that is asked for."""
    chunk = make_chunk(1)
    store.add_chunks(1, [chunk])
    store.add_embeddings("model-a", [chunk.text], [[1.0, 0.0]])
    store.add_embeddings("model-b", [chunk.text], [[0.0, 1.0]])

    assert store.get_chunk_vectors(1, "model-a") == [(chunk, [1.0, 0.0])]
    assert store.get_chunk_vectors(1, "model-b") == [(chunk, [0.0, 1.0])]
    assert store.missing_texts(1, "model-c") == [chunk.text]


def test_unchanged_text_keeps_its_vector_after_rechunking(
        store: VectorStore) -> None:
    """Reuse a stored vector when a text reappears in new chunks."""
    kept = make_chunk(1, "Anna: bleibt gleich")
    store.add_chunks(1, [kept, make_chunk(2, "Anna: fällt weg")])
    store.add_embeddings(
        MODEL, [kept.text, "Anna: fällt weg"], [[1.0, 0.0], [0.0, 1.0]])

    store.add_chunks(1, [kept, make_chunk(2, "Anna: ist neu")])

    assert store.missing_texts(1, MODEL) == ["Anna: ist neu"]
    assert store.get_chunk_vectors(1, MODEL) == [(kept, [1.0, 0.0])]


def test_identical_texts_share_one_vector(store: VectorStore) -> None:
    """List a repeated text once and give its vector to both chunks."""
    chunks = [make_chunk(1, "Luca: Notiert."), make_chunk(2, "Luca: Notiert.")]
    store.add_chunks(1, chunks)

    missing = store.missing_texts(1, MODEL)
    store.add_embeddings(MODEL, missing, [[0.5, 0.5]])

    assert missing == ["Luca: Notiert."]
    assert store.get_chunk_vectors(1, MODEL) == [
        (chunks[0], [0.5, 0.5]),
        (chunks[1], [0.5, 0.5]),
    ]


# Boundaries

def test_vector_is_kept_with_single_precision(store: VectorStore) -> None:
    """Return vector values close to those stored, in full length."""
    chunk = make_chunk(1)
    vector = [0.1 * index for index in range(768)]
    store.add_chunks(1, [chunk])

    store.add_embeddings(MODEL, [chunk.text], [vector])

    stored_vector = store.get_chunk_vectors(1, MODEL)[0][1]
    assert stored_vector == pytest.approx(vector, rel=1e-6)


def test_add_embeddings_again_replaces_the_vector(store: VectorStore) -> None:
    """Keep only the latest vector of a text for one embedder."""
    chunk = make_chunk(1)
    store.add_chunks(1, [chunk])
    store.add_embeddings(MODEL, [chunk.text], [[1.0, 0.0]])

    store.add_embeddings(MODEL, [chunk.text], [[0.0, 1.0]])

    assert store.get_chunk_vectors(1, MODEL) == [(chunk, [0.0, 1.0])]


# Interfaces

def test_store_keeps_data_in_a_file_between_uses(tmp_path: Path) -> None:
    """Find chunks and vectors again after reopening the database."""
    database_path = tmp_path / "vectors.sqlite"
    chunk = make_chunk(1)
    with VectorStore(database_path) as first_store:
        first_store.add_chunks(1, [chunk])
        first_store.add_embeddings(MODEL, [chunk.text], [[1.0, 0.0]])

    with VectorStore(database_path) as second_store:
        pairs = second_store.get_chunk_vectors(1, MODEL)

    assert pairs == [(chunk, [1.0, 0.0])]


def test_store_is_closed_after_with_statement() -> None:
    """Refuse further use once the with statement has ended."""
    with VectorStore() as closed_store:
        pass

    with pytest.raises(sqlite3.ProgrammingError):
        closed_store.get_chunks(1)


# Exceptions

def test_add_embeddings_with_unequal_numbers_stores_nothing(
        store: VectorStore) -> None:
    """Reject texts and vectors that differ in number."""
    chunk = make_chunk(1)
    store.add_chunks(1, [chunk])

    with pytest.raises(ValueError, match="one vector for each text"):
        store.add_embeddings(MODEL, [chunk.text], [[1.0], [2.0]])

    assert store.missing_texts(1, MODEL) == [chunk.text]


def test_add_chunks_with_duplicate_position_keeps_old_chunks(
        store: VectorStore) -> None:
    """Keep the stored chunks when the new ones cannot be stored."""
    store.add_chunks(1, [make_chunk(1, "Alt")])

    with pytest.raises(sqlite3.IntegrityError):
        store.add_chunks(1, [make_chunk(1, "Neu A"), make_chunk(1, "Neu B")])

    assert [chunk.text for chunk in store.get_chunks(1)] == ["Alt"]
