"""Storage of chunks and their vectors in a SQLite database.

Exports:
VectorStore -- saves and reads chunks and their embedding vectors
"""

import hashlib
import sqlite3
from array import array
from collections.abc import Sequence
from pathlib import Path
from types import TracebackType
from typing import Self

from meeting_notes.chunk import Chunk


class VectorStore:
    """Saves the chunks of meetings and the vectors of their texts.

    A vector belongs to a chunk text and an embedder identity, not to
    a chunk. A text that stays the same therefore keeps its vector when
    a meeting is chunked again, and vectors of different embedders are
    kept apart. The store can be used in a with statement.

    The meeting identifier refers to a meeting in the transcript store.
    That link is not enforced here, because the two stores hold
    separate database connections.

    Public methods:
    add_chunks -- store the chunks of a meeting, replacing old ones
    get_chunks -- return the chunks of a meeting
    missing_texts -- return chunk texts that have no vector yet
    add_embeddings -- store vectors for chunk texts
    get_chunk_vectors -- return chunks together with their vectors
    close -- close the database
    """

    _SCHEMA = """
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY,
            meeting_id INTEGER NOT NULL,
            position INTEGER NOT NULL,
            first_cue INTEGER NOT NULL,
            last_cue INTEGER NOT NULL,
            start_seconds REAL NOT NULL,
            end_seconds REAL NOT NULL,
            text TEXT NOT NULL,
            text_hash TEXT NOT NULL,
            UNIQUE (meeting_id, position)
        );
        CREATE TABLE IF NOT EXISTS embeddings (
            text_hash TEXT NOT NULL,
            identity TEXT NOT NULL,
            vector BLOB NOT NULL,
            PRIMARY KEY (text_hash, identity)
        );
    """

    def __init__(self, database_path: str | Path = ":memory:") -> None:
        """Open the database and create its tables if needed.

        Arguments:
        database_path -- file of the database; the default keeps the
            data in memory only, which is used in tests
        """
        self._connection = sqlite3.connect(str(database_path))
        self._connection.executescript(self._SCHEMA)

    def __enter__(self) -> Self:
        """Return the store for use in a with statement."""
        return self

    def __exit__(
            self,
            exception_type: type[BaseException] | None,
            exception: BaseException | None,
            traceback: TracebackType | None) -> None:
        """Close the database at the end of a with statement.

        Arguments:
        exception_type -- class of the exception raised in the block
        exception -- the exception raised in the block, if any
        traceback -- traceback of that exception, if any

        Exceptions from the block are not suppressed.
        """
        self.close()

    def add_chunks(self, meeting_id: int, chunks: Sequence[Chunk]) -> None:
        """Store the chunks of a meeting, replacing any stored before.

        Arguments:
        meeting_id -- identifier of the meeting the chunks belong to
        chunks -- the chunks of the whole meeting

        Vectors already stored for unchanged texts stay usable.
        """
        # One transaction, so that the old chunks are only removed
        # when the new ones are stored.
        with self._connection:
            self._connection.execute(
                "DELETE FROM chunks WHERE meeting_id = ?", (meeting_id,))
            self._connection.executemany(
                "INSERT INTO chunks (meeting_id, position, first_cue,"
                " last_cue, start_seconds, end_seconds, text, text_hash)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        meeting_id,
                        chunk.position,
                        chunk.first_cue,
                        chunk.last_cue,
                        chunk.start_seconds,
                        chunk.end_seconds,
                        chunk.text,
                        self._hash_text(chunk.text),
                    )
                    for chunk in chunks
                ],
            )

    def get_chunks(self, meeting_id: int) -> list[Chunk]:
        """Return the chunks of a meeting, ordered by position.

        Arguments:
        meeting_id -- identifier of the meeting

        The list is empty when no chunks are stored for the meeting.
        """
        rows = self._connection.execute(
            "SELECT position, first_cue, last_cue, start_seconds,"
            " end_seconds, text FROM chunks"
            " WHERE meeting_id = ? ORDER BY position",
            (meeting_id,),
        ).fetchall()
        return [Chunk(*row) for row in rows]

    def missing_texts(self, meeting_id: int, identity: str) -> list[str]:
        """Return the chunk texts of a meeting that have no vector yet.

        Arguments:
        meeting_id -- identifier of the meeting
        identity -- identity of the embedder the vectors must be from

        Each text is listed once, in the order of the chunks.
        """
        rows = self._connection.execute(
            "SELECT text FROM chunks"
            " WHERE meeting_id = ? AND text_hash NOT IN"
            " (SELECT text_hash FROM embeddings WHERE identity = ?)"
            " GROUP BY text_hash ORDER BY MIN(position)",
            (meeting_id, identity),
        ).fetchall()
        return [text for (text,) in rows]

    def add_embeddings(
            self,
            identity: str,
            texts: Sequence[str],
            vectors: Sequence[Sequence[float]]) -> None:
        """Store the vectors of chunk texts for one embedder.

        Arguments:
        identity -- identity of the embedder that made the vectors
        texts -- the chunk texts that were embedded
        vectors -- one vector for each text, in the same order

        A vector stored earlier for the same text and identity is
        replaced. Vectors are kept with single precision.

        Raise ValueError if texts and vectors differ in number.
        """
        if len(texts) != len(vectors):
            raise ValueError(
                "There must be exactly one vector for each text.")

        with self._connection:
            self._connection.executemany(
                "INSERT OR REPLACE INTO embeddings"
                " (text_hash, identity, vector) VALUES (?, ?, ?)",
                [
                    (
                        self._hash_text(text),
                        identity,
                        array("f", vector).tobytes(),
                    )
                    for text, vector in zip(texts, vectors)
                ],
            )

    def get_chunk_vectors(
            self, meeting_id: int,
            identity: str) -> list[tuple[Chunk, list[float]]]:
        """Return the chunks of a meeting together with their vectors.

        Arguments:
        meeting_id -- identifier of the meeting
        identity -- identity of the embedder the vectors must be from

        Chunks without a vector from that embedder are left out. The
        pairs are ordered by chunk position.
        """
        rows = self._connection.execute(
            "SELECT c.position, c.first_cue, c.last_cue, c.start_seconds,"
            " c.end_seconds, c.text, e.vector"
            " FROM chunks AS c JOIN embeddings AS e"
            " ON e.text_hash = c.text_hash"
            " WHERE c.meeting_id = ? AND e.identity = ?"
            " ORDER BY c.position",
            (meeting_id, identity),
        ).fetchall()

        pairs = []
        for *chunk_fields, blob in rows:
            vector = array("f")
            vector.frombytes(blob)
            pairs.append((Chunk(*chunk_fields), vector.tolist()))
        return pairs

    def close(self) -> None:
        """Close the database. The store cannot be used afterwards."""
        self._connection.close()

    def _hash_text(self, text: str) -> str:
        """Return a fingerprint that identifies a chunk text.

        Arguments:
        text -- the chunk text
        """
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
