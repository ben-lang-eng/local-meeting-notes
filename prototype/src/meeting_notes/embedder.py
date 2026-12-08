"""Turning text into vectors with an embedding model.

Exports:
EmbeddingError -- raised when text cannot be embedded
Embedder -- abstract base class shared by all embedders
OllamaEmbedder -- embedder that calls a local Ollama server
"""

import json
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from collections.abc import Sequence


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
        self._url = base_url.rstrip("/") + "/api/embed"
        self._document_prefix = document_prefix
        self._question_prefix = question_prefix
        self._timeout_seconds = timeout_seconds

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

        body = self._send({"model": self._model, "input": inputs})

        try:
            vectors = json.loads(body)["embeddings"]
        except (ValueError, KeyError, TypeError) as error:
            raise EmbeddingError(
                "Ollama returned an answer that could not be read."
            ) from error
        if len(vectors) != len(inputs):
            raise EmbeddingError(
                f"Ollama returned {len(vectors)} vectors"
                f" for {len(inputs)} texts.")
        return vectors

    def _send(self, payload: dict[str, object]) -> bytes:
        """Return the body of Ollama's answer to an embedding request.

        Arguments:
        payload -- the request content, sent as JSON

        Raise EmbeddingError if Ollama cannot be reached or answers
        with an error status.
        """
        request = urllib.request.Request(
            self._url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(
                    request, timeout=self._timeout_seconds) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise EmbeddingError(
                f"Ollama reported an error ({error.code}): {detail}"
            ) from error
        except (urllib.error.URLError, TimeoutError) as error:
            raise EmbeddingError(
                f"Ollama is not reachable at {self._url}.") from error
