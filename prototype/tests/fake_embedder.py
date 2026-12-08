"""A stand-in embedder for tests that need no model.

Exports:
FakeEmbedder -- returns vectors that the test chose beforehand
"""

from collections.abc import Sequence

from meeting_notes.embedder import Embedder, EmbeddingError


class FakeEmbedder(Embedder):
    """Returns vectors that the test chose beforehand.

    Attributes:
    document_calls -- the texts of every embed_documents call
    question_calls -- the text of every embed_question call

    Public methods:
    embed_documents -- return the chosen vectors of document texts
    embed_question -- return the chosen vector of a question
    """

    def __init__(
            self,
            vectors: dict[str, list[float]] | None = None,
            default: list[float] | None = None,
            identity: str = "fake-model",
            failing: bool = False) -> None:
        """Choose the vectors the embedder returns.

        Arguments:
        vectors -- vector for each known text (default: none)
        default -- vector for any other text (default: [1.0, 0.0])
        identity -- identity the embedder reports
        failing -- raise EmbeddingError on every call when True
        """
        self._vectors = vectors or {}
        self._default = default if default is not None else [1.0, 0.0]
        self._identity = identity
        self._failing = failing
        self.document_calls: list[list[str]] = []
        self.question_calls: list[str] = []

    @property
    def identity(self) -> str:
        """Return the identity given when the embedder was created."""
        return self._identity

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        """Return the chosen vector of each text and record the call.

        Arguments:
        texts -- the document texts

        Raise EmbeddingError if the embedder was created as failing.
        """
        self.document_calls.append(list(texts))
        return [self._lookup(text) for text in texts]

    def embed_question(self, text: str) -> list[float]:
        """Return the chosen vector of the question and record the call.

        Arguments:
        text -- the question

        Raise EmbeddingError if the embedder was created as failing.
        """
        self.question_calls.append(text)
        return self._lookup(text)

    def _lookup(self, text: str) -> list[float]:
        """Return the vector chosen for a text.

        Arguments:
        text -- a document text or a question

        Raise EmbeddingError if the embedder was created as failing.
        """
        if self._failing:
            raise EmbeddingError("The fake embedder was set to fail.")
        return self._vectors.get(text, self._default)
