"""Tests for Retriever, ordered by the ZOMBIES checklist."""

from collections.abc import Iterator

import pytest

from fake_embedder import FakeEmbedder
from meeting_notes.chunk import Chunk
from meeting_notes.embedder import EmbeddingError
from meeting_notes.retriever import Retriever, SearchResult
from meeting_notes.vector_store import VectorStore

QUESTION = "Wann ist der Go-live?"


def make_chunk(position: int) -> Chunk:
    """Return a chunk at the given position with a text of its own.

    Arguments:
    position -- position of the chunk; also its cue index
    """
    return Chunk(
        position=position,
        first_cue=position,
        last_cue=position,
        start_seconds=float(position),
        end_seconds=float(position) + 0.5,
        text=f"Abschnitt {position}",
    )


def add_chunks_with_vectors(
        store: VectorStore, meeting_id: int, vectors: list[list[float]],
        identity: str = "fake-model") -> list[Chunk]:
    """Store one chunk per vector in a meeting and return the chunks.

    Arguments:
    store -- the store to fill
    meeting_id -- identifier of the meeting
    vectors -- the vector of each chunk, in meeting order
    identity -- embedder identity of the vectors
    """
    chunks = [make_chunk(position) for position in range(1, len(vectors) + 1)]
    store.add_chunks(meeting_id, chunks)
    store.add_embeddings(identity, [chunk.text for chunk in chunks], vectors)
    return chunks


@pytest.fixture
def store() -> Iterator[VectorStore]:
    """Provide an empty in-memory store and close it afterwards."""
    with VectorStore() as vector_store:
        yield vector_store


# Zero

def test_search_meeting_without_chunks_returns_nothing(
        store: VectorStore) -> None:
    """Return no results, and embed nothing, for an empty meeting."""
    embedder = FakeEmbedder()
    retriever = Retriever(embedder, store)

    results = retriever.search(1, QUESTION)

    assert results == []
    assert embedder.question_calls == []


# One

def test_search_one_chunk_returns_it_with_rank_and_score(
        store: VectorStore) -> None:
    """Return the only chunk as the best match with its similarity."""
    chunks = add_chunks_with_vectors(store, 1, [[3.0, 4.0]])
    retriever = Retriever(FakeEmbedder({QUESTION: [1.0, 0.0]}), store)

    results = retriever.search(1, QUESTION)

    assert results == [
        SearchResult(rank=1, score=pytest.approx(0.6), chunk=chunks[0])
    ]


# Many

def test_search_orders_chunks_by_similarity(store: VectorStore) -> None:
    """Put the chunk closest to the question first."""
    add_chunks_with_vectors(
        store, 1, [[0.0, 1.0], [1.0, 0.0], [1.0, 1.0]])
    retriever = Retriever(FakeEmbedder({QUESTION: [1.0, 0.0]}), store)

    results = retriever.search(1, QUESTION)

    assert [result.chunk.position for result in results] == [2, 3, 1]
    assert [result.rank for result in results] == [1, 2, 3]
    assert [result.score for result in results] == pytest.approx(
        [1.0, 0.7071, 0.0], abs=1e-4)


def test_search_looks_only_at_the_given_meeting(store: VectorStore) -> None:
    """Leave out chunks that belong to another meeting."""
    add_chunks_with_vectors(store, 1, [[0.0, 1.0]])
    other = [Chunk(1, 1, 1, 0.0, 1.0, "Andere Sitzung")]
    store.add_chunks(2, other)
    store.add_embeddings("fake-model", ["Andere Sitzung"], [[1.0, 0.0]])
    retriever = Retriever(FakeEmbedder({QUESTION: [1.0, 0.0]}), store)

    results = retriever.search(1, QUESTION)

    assert [result.chunk.text for result in results] == ["Abschnitt 1"]


# Boundaries

@pytest.mark.parametrize(
    ("chunk_vector", "expected_score"),
    [
        ([2.0, 0.0], 1.0),
        ([0.0, 5.0], 0.0),
        ([-3.0, 0.0], -1.0),
        ([0.0, 0.0], 0.0),
    ],
)
def test_search_score_ranges_from_minus_one_to_one(
        store: VectorStore, chunk_vector: list[float],
        expected_score: float) -> None:
    """Score same, unrelated, opposite and zero-length vectors."""
    add_chunks_with_vectors(store, 1, [chunk_vector])
    retriever = Retriever(FakeEmbedder({QUESTION: [1.0, 0.0]}), store)

    results = retriever.search(1, QUESTION)

    assert results[0].score == pytest.approx(expected_score)


@pytest.mark.parametrize(
    ("limit", "expected_positions"),
    [
        (1, [2]),
        (2, [2, 3]),
        (3, [2, 3, 1]),
        (10, [2, 3, 1]),
    ],
)
def test_search_returns_at_most_limit_results(
        store: VectorStore, limit: int,
        expected_positions: list[int]) -> None:
    """Cut the results at the limit and never invent more."""
    add_chunks_with_vectors(
        store, 1, [[0.0, 1.0], [1.0, 0.0], [1.0, 1.0]])
    retriever = Retriever(FakeEmbedder({QUESTION: [1.0, 0.0]}), store)

    results = retriever.search(1, QUESTION, limit=limit)

    assert [result.chunk.position for result in results] == expected_positions


def test_search_keeps_meeting_order_for_equal_scores(
        store: VectorStore) -> None:
    """Order chunks with the same score by their meeting position."""
    add_chunks_with_vectors(
        store, 1, [[1.0, 0.0], [0.0, 1.0], [2.0, 0.0], [3.0, 0.0]])
    retriever = Retriever(FakeEmbedder({QUESTION: [1.0, 0.0]}), store)

    results = retriever.search(1, QUESTION)

    assert [result.chunk.position for result in results] == [1, 3, 4, 2]


# Interfaces

def test_search_returns_five_results_by_default(store: VectorStore) -> None:
    """Return five results when no limit is given."""
    add_chunks_with_vectors(store, 1, [[1.0, 0.0]] * 8)
    retriever = Retriever(FakeEmbedder(), store)

    results = retriever.search(1, QUESTION)

    assert len(results) == 5


def test_search_uses_vectors_of_its_own_embedder_only(
        store: VectorStore) -> None:
    """Ignore vectors that were made by another embedder."""
    add_chunks_with_vectors(store, 1, [[1.0, 0.0]], identity="other-model")
    retriever = Retriever(FakeEmbedder(identity="fake-model"), store)

    results = retriever.search(1, QUESTION)

    assert results == []


# Exceptions

@pytest.mark.parametrize("question", ["", "   ", "\n\t"])
def test_search_rejects_blank_question(
        store: VectorStore, question: str) -> None:
    """Refuse a question without any text."""
    retriever = Retriever(FakeEmbedder(), store)

    with pytest.raises(ValueError, match="blank"):
        retriever.search(1, question)


@pytest.mark.parametrize("limit", [0, -1])
def test_search_rejects_limit_below_one(
        store: VectorStore, limit: int) -> None:
    """Refuse a limit that allows no results."""
    retriever = Retriever(FakeEmbedder(), store)

    with pytest.raises(ValueError, match="limit"):
        retriever.search(1, QUESTION, limit=limit)


def test_search_rejects_vectors_of_other_length(store: VectorStore) -> None:
    """Report stored vectors that cannot be from this embedder."""
    add_chunks_with_vectors(store, 1, [[1.0, 0.0, 0.0]])
    retriever = Retriever(FakeEmbedder({QUESTION: [1.0, 0.0]}), store)

    with pytest.raises(ValueError, match="do not match the embedder"):
        retriever.search(1, QUESTION)


def test_search_passes_on_embedding_failure(store: VectorStore) -> None:
    """Let the caller see that the question could not be embedded."""
    add_chunks_with_vectors(store, 1, [[1.0, 0.0]])
    retriever = Retriever(FakeEmbedder(failing=True), store)

    with pytest.raises(EmbeddingError):
        retriever.search(1, QUESTION)
