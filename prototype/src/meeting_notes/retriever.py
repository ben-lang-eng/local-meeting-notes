"""Finding the passages of a meeting that best match a question.

Exports:
SearchResult -- one passage found for a question, with its score
Retriever -- searches the chunks of a meeting by meaning
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

from meeting_notes.chunk import Chunk
from meeting_notes.embedder import Embedder
from meeting_notes.vector_store import VectorStore


@dataclass(frozen=True)
class SearchResult:
    """One passage found for a question.

    Attributes:
    rank -- place in the result list, starting at 1 for the best match
    score -- cosine similarity of question and passage, from -1 to 1
    chunk -- the passage that was found
    """

    rank: int
    score: float
    chunk: Chunk


class Retriever:
    """Searches the chunks of a meeting by meaning.

    The question is turned into a vector and compared with the vector
    of every chunk of the meeting. A meeting has few enough chunks that
    comparing with all of them is fast, so no search index is needed.

    Public methods:
    search -- return the chunks that best match a question
    """

    def __init__(self, embedder: Embedder, vector_store: VectorStore) -> None:
        """Set where vectors come from and where chunks are stored.

        Arguments:
        embedder -- turns the question into a vector; must be the one
            the chunks were embedded with
        vector_store -- holds the chunks and their vectors
        """
        self._embedder = embedder
        self._vector_store = vector_store

    def search(
            self, meeting_id: int, question: str,
            limit: int = 5) -> list[SearchResult]:
        """Return the chunks of a meeting that best match a question.

        Arguments:
        meeting_id -- identifier of the meeting to search
        question -- the question, in any language the model supports
        limit -- most results to return (default 5)

        Return the results best first. Chunks with equal scores keep
        their order in the meeting. The list is empty when the meeting
        has no embedded chunks.

        Raise ValueError if the question is blank, limit is below 1,
        or the stored vectors do not match the embedder.
        Raise EmbeddingError if the question cannot be embedded.
        """
        if not question.strip():
            raise ValueError("The question must not be blank.")
        if limit < 1:
            raise ValueError("limit must be at least 1.")

        pairs = self._vector_store.get_chunk_vectors(
            meeting_id, self._embedder.identity)
        if not pairs:
            return []

        question_vector = self._embedder.embed_question(question)
        scored = [
            (self._cosine_similarity(question_vector, vector), chunk)
            for chunk, vector in pairs
        ]

        # Best score first; the sort is stable, so chunks with equal
        # scores stay in meeting order.
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [
            SearchResult(rank=rank, score=score, chunk=chunk)
            for rank, (score, chunk) in enumerate(scored[:limit], start=1)
        ]

    def _cosine_similarity(
            self, first: Sequence[float], second: Sequence[float]) -> float:
        """Return the cosine similarity of two vectors.

        Arguments:
        first -- one vector
        second -- the other vector, of the same length

        The result is 1 for vectors pointing the same way, 0 for
        unrelated ones and -1 for opposite ones. It is 0 when either
        vector has no length.

        Raise ValueError if the vectors differ in length.
        """
        if len(first) != len(second):
            raise ValueError(
                "The stored vectors do not match the embedder:"
                f" lengths {len(second)} and {len(first)}.")

        dot_product = sum(a * b for a, b in zip(first, second))
        first_length = math.sqrt(sum(a * a for a in first))
        second_length = math.sqrt(sum(b * b for b in second))
        if first_length == 0.0 or second_length == 0.0:
            return 0.0
        return dot_product / (first_length * second_length)
