"""Preparing a meeting for search.

Exports:
MeetingIndexer -- chunks a meeting and embeds what is not yet embedded
"""

from collections.abc import Sequence

from meeting_notes.chunker import Chunker
from meeting_notes.embedder import Embedder
from meeting_notes.segment import Segment
from meeting_notes.vector_store import VectorStore


class MeetingIndexer:
    """Chunks a meeting and embeds what is not yet embedded.

    This is the work done once per meeting, before any question is
    asked. Running it again is cheap: texts that already have a vector
    from the same embedder are not embedded a second time.

    Public methods:
    index -- chunk and embed the segments of one meeting
    """

    def __init__(
            self, chunker: Chunker, embedder: Embedder,
            vector_store: VectorStore) -> None:
        """Set the parts the indexer works with.

        Arguments:
        chunker -- groups the segments into chunks
        embedder -- turns chunk texts into vectors
        vector_store -- where chunks and vectors are saved
        """
        self._chunker = chunker
        self._embedder = embedder
        self._vector_store = vector_store

    def index(self, meeting_id: int, segments: Sequence[Segment]) -> int:
        """Chunk and embed a meeting; return the number of new vectors.

        Arguments:
        meeting_id -- identifier of the meeting
        segments -- the segments of the meeting, in spoken order

        Chunks stored earlier for the meeting are replaced.

        Raise EmbeddingError if the texts cannot be embedded. The new
        chunks are stored by then, so a later run embeds the rest.
        """
        chunks = self._chunker.chunk(segments)
        self._vector_store.add_chunks(meeting_id, chunks)

        identity = self._embedder.identity
        missing = self._vector_store.missing_texts(meeting_id, identity)
        if missing:
            vectors = self._embedder.embed_documents(missing)
            self._vector_store.add_embeddings(identity, missing, vectors)
        return len(missing)
