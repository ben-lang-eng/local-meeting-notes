"""Tests for MeetingIndexer, ordered by the ZOMBIES checklist."""

from collections.abc import Iterator

import pytest

from fake_embedder import FakeEmbedder
from meeting_notes.chunker import Chunker
from meeting_notes.embedder import EmbeddingError
from meeting_notes.indexer import MeetingIndexer
from meeting_notes.segment import Segment
from meeting_notes.vector_store import VectorStore


def make_segments(count: int) -> list[Segment]:
    """Return segments of three words each, numbered from 1.

    Arguments:
    count -- number of segments to make
    """
    return [
        Segment(
            cue_index=index,
            speaker="Anna",
            start_seconds=float(index),
            end_seconds=float(index) + 0.5,
            text=f"Punkt Nummer {index}",
        )
        for index in range(1, count + 1)
    ]


@pytest.fixture
def store() -> Iterator[VectorStore]:
    """Provide an empty in-memory store and close it afterwards."""
    with VectorStore() as vector_store:
        yield vector_store


# Zero

def test_index_no_segments_embeds_nothing(store: VectorStore) -> None:
    """Store no chunks and call no model for an empty meeting."""
    embedder = FakeEmbedder()
    indexer = MeetingIndexer(Chunker(), embedder, store)

    embedded = indexer.index(1, [])

    assert embedded == 0
    assert store.get_chunks(1) == []
    assert embedder.document_calls == []


# One

def test_index_one_segment_stores_chunk_and_vector(
        store: VectorStore) -> None:
    """Store the chunk of a single segment with its vector."""
    embedder = FakeEmbedder(default=[0.5, 0.5])
    indexer = MeetingIndexer(Chunker(), embedder, store)

    embedded = indexer.index(1, make_segments(1))

    pairs = store.get_chunk_vectors(1, embedder.identity)
    assert embedded == 1
    assert [chunk.text for chunk, _ in pairs] == ["Anna: Punkt Nummer 1"]
    assert [vector for _, vector in pairs] == [[0.5, 0.5]]


# Many

def test_index_embeds_every_chunk_in_one_call(store: VectorStore) -> None:
    """Send all chunk texts to the model together."""
    embedder = FakeEmbedder()
    indexer = MeetingIndexer(
        Chunker(max_words=6, overlap_cues=0), embedder, store)

    embedded = indexer.index(1, make_segments(6))

    assert embedded == 3
    assert len(embedder.document_calls) == 1
    assert store.missing_texts(1, embedder.identity) == []


def test_index_again_embeds_nothing_new(store: VectorStore) -> None:
    """Skip the model when every chunk already has a vector."""
    embedder = FakeEmbedder()
    indexer = MeetingIndexer(Chunker(max_words=6), embedder, store)
    segments = make_segments(6)
    indexer.index(1, segments)

    embedded = indexer.index(1, segments)

    assert embedded == 0
    assert len(embedder.document_calls) == 1


def test_index_with_new_chunk_size_embeds_only_new_texts(
        store: VectorStore) -> None:
    """Embed only the texts that changed when chunks are rebuilt."""
    embedder = FakeEmbedder()
    segments = make_segments(3)
    MeetingIndexer(
        Chunker(max_words=3, overlap_cues=0), embedder, store
    ).index(1, segments)

    embedded = MeetingIndexer(
        Chunker(max_words=6, overlap_cues=0), embedder, store
    ).index(1, segments)

    assert embedded == 1
    assert embedder.document_calls[1] == [
        "Anna: Punkt Nummer 1\nAnna: Punkt Nummer 2"]
    assert [chunk.last_cue for chunk in store.get_chunks(1)] == [2, 3]


# Interfaces

def test_index_with_other_embedder_embeds_again(store: VectorStore) -> None:
    """Embed the chunks again for an embedder with another identity."""
    segments = make_segments(2)
    MeetingIndexer(
        Chunker(), FakeEmbedder(identity="model-a"), store
    ).index(1, segments)
    second_embedder = FakeEmbedder(identity="model-b")

    embedded = MeetingIndexer(
        Chunker(), second_embedder, store).index(1, segments)

    assert embedded == 1
    assert len(store.get_chunk_vectors(1, "model-a")) == 1
    assert len(store.get_chunk_vectors(1, "model-b")) == 1


# Exceptions

def test_index_failure_keeps_chunks_for_a_later_run(
        store: VectorStore) -> None:
    """Keep the chunks when the model fails, so a retry can finish."""
    segments = make_segments(2)
    failing = MeetingIndexer(Chunker(), FakeEmbedder(failing=True), store)

    with pytest.raises(EmbeddingError):
        failing.index(1, segments)

    working = FakeEmbedder()
    embedded = MeetingIndexer(Chunker(), working, store).index(1, segments)
    assert len(store.get_chunks(1)) == 1
    assert embedded == 1
