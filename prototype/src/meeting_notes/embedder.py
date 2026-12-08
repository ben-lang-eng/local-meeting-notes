"""Turning text into vectors with an embedding model.

Exports:
EmbeddingError -- raised when text cannot be embedded
Embedder -- abstract base class shared by all embedders
OllamaEmbedder -- embedder that calls a local Ollama server
"""

from abc import ABC, abstractmethod
from collections.abc import Sequence

from meeting_notes.ollama_client import OllamaClient, OllamaError


class EmbeddingError(RuntimeError):
    """Raised when the embedding model cannot produce vectors."""


class Embedder(ABC):
    """Common interface of all embedders.

    Documents and questions are embedded by separate methods, because
    some models expect a different instruction in front of each.

    Public methods:
    embed_documents -- return one vector per document text
    embed_question -- return the vector of a question
    """

    @property
    @abstractmethod
    def identity(self) -> str:
        """Return a name for everything that determines the vectors.

        Vectors from embedders with different identities must not be
        compared with each other.
        """

    @abstractmethod
    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        """Return one vector for each document text, in the same order.

        Arguments:
        texts -- the passages to embed

        Raise EmbeddingError if the vectors cannot be produced.
        """

    @abstractmethod
    def embed_question(self, text: str) -> list[float]:
        """Return the vector of a question.

        Arguments:
        text -- the question to embed

        Raise EmbeddingError if the vector cannot be produced.
        """


class OllamaEmbedder(Embedder):
    """Embedder that calls an Ollama server on this machine.

    The server address defaults to the local Ollama service, so no
    text leaves the machine.
    """

    def __init__(
            self,
            model: str,
            base_url: str = "http://127.0.0.1:11434",
            document_prefix: str = "",
            question_prefix: str = "",
            timeout_seconds: float = 120.0) -> None:
        """Set the model and how it is called.

        Arguments:
        model -- name of the embedding model in Ollama
        base_url -- address of the Ollama server (default: local)
        document_prefix -- text put in front of every document
        question_prefix -- text put in front of every question
        timeout_seconds -- longest wait for an answer (default 120)
        """
        self._model = model
        self._client = OllamaClient(base_url, timeout_seconds)
        self._document_prefix = document_prefix
        self._question_prefix = question_prefix

    @property
    def identity(self) -> str:
        """Return the model name, with the prefixes when any are set."""
        if not self._document_prefix and not self._question_prefix:
            return self._model
        return (
            f"{self._model} [document: {self._document_prefix!r},"
            f" question: {self._question_prefix!r}]"
        )

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        """Return one vector for each document text, in the same order.

        Arguments:
        texts -- the passages to embed

        Raise EmbeddingError if Ollama cannot be reached or reports an
        error.
        """
        return self._embed([self._document_prefix + text for text in texts])

    def embed_question(self, text: str) -> list[float]:
        """Return the vector of a question.

        Arguments:
        text -- the question to embed

        Raise EmbeddingError if Ollama cannot be reached or reports an
        error.
        """
        return self._embed([self._question_prefix + text])[0]

    def _embed(self, inputs: list[str]) -> list[list[float]]:
        """Return the vectors Ollama produces for the inputs.

        Arguments:
        inputs -- the texts exactly as they are sent to the model

        Raise EmbeddingError if Ollama cannot be reached, reports an
        error, or answers with something other than one vector per
        input.
        """
        if not inputs:
            return []

        try:
            answer = self._client.post(
                "/api/embed", {"model": self._model, "input": inputs})
        except OllamaError as error:
            raise EmbeddingError(str(error)) from error

        vectors = answer.get("embeddings")
        if not isinstance(vectors, list):
            raise EmbeddingError(
                "Ollama returned an answer that could not be read.")
        if len(vectors) != len(inputs):
            raise EmbeddingError(
                f"Ollama returned {len(vectors)} vectors"
                f" for {len(inputs)} texts.")
        return vectors
