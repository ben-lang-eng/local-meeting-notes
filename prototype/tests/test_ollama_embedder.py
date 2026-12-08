"""Tests for OllamaEmbedder against a stand-in server on this machine.

The stand-in answers on a local port, so the tests exercise the real
request and response handling without needing Ollama or a model.
"""

import json
import socket
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from meeting_notes.embedder import Embedder, EmbeddingError, OllamaEmbedder


class OllamaStub:
    """A local server that records requests and gives a set answer.

    Attributes:
    requests -- the JSON content of every request received
    status -- HTTP status of the answer (default 200)
    body -- content of the answer, as bytes

    Public methods:
    close -- stop the server
    """

    def __init__(self) -> None:
        """Start the server on a free local port."""
        self.requests: list[dict[str, object]] = []
        self.status = 200
        self.body = b'{"embeddings": []}'
        stub = self

        class Handler(BaseHTTPRequestHandler):
            """Answers every POST request with the stub's set answer."""

            def do_POST(self) -> None:
                """Record the request and send the set answer."""
                length = int(self.headers["Content-Length"])
                stub.requests.append(json.loads(self.rfile.read(length)))
                self.send_response(stub.status)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(stub.body)

            def log_message(self, format: str, *args: object) -> None:
                """Keep the test output free of request logs.

                Arguments:
                format -- log format string, unused
                args -- log arguments, unused
                """

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        # A short poll interval lets the server stop quickly.
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            kwargs={"poll_interval": 0.01},
            daemon=True,
        )
        self._thread.start()

    @property
    def base_url(self) -> str:
        """Return the address of the server."""
        return f"http://127.0.0.1:{self._server.server_address[1]}"

    def close(self) -> None:
        """Stop the server and wait for its thread to end."""
        self._server.shutdown()
        self._server.server_close()
        self._thread.join()


@pytest.fixture
def stub() -> Iterator[OllamaStub]:
    """Provide a running stand-in server and stop it afterwards."""
    server = OllamaStub()
    yield server
    server.close()


def unused_local_address() -> str:
    """Return a local address on which no server is listening."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    return f"http://127.0.0.1:{port}"


# Zero

def test_embed_no_documents_returns_no_vectors(stub: OllamaStub) -> None:
    """Return an empty list without calling the server."""
    embedder = OllamaEmbedder("test-model", stub.base_url)

    vectors = embedder.embed_documents([])

    assert vectors == []
    assert stub.requests == []


# One

def test_embed_question_returns_its_vector(stub: OllamaStub) -> None:
    """Send the question to the model and return the single vector."""
    stub.body = b'{"embeddings": [[0.25, -0.5, 1.0]]}'
    embedder = OllamaEmbedder("test-model", stub.base_url)

    vector = embedder.embed_question("Wann ist der Go-live?")

    assert vector == [0.25, -0.5, 1.0]
    assert stub.requests == [
        {"model": "test-model", "input": ["Wann ist der Go-live?"]}
    ]


# Many

def test_embed_documents_returns_vectors_in_order(stub: OllamaStub) -> None:
    """Send all documents in one request and keep their order."""
    stub.body = b'{"embeddings": [[1.0, 0.0], [0.0, 1.0]]}'
    embedder = OllamaEmbedder("test-model", stub.base_url)

    vectors = embedder.embed_documents(["Säntis", "Zürich"])

    assert vectors == [[1.0, 0.0], [0.0, 1.0]]
    assert stub.requests[0]["input"] == ["Säntis", "Zürich"]


# Interfaces

def test_embed_puts_prefixes_in_front_of_texts(stub: OllamaStub) -> None:
    """Use the document prefix and the question prefix separately."""
    stub.body = b'{"embeddings": [[1.0]]}'
    embedder = OllamaEmbedder(
        "test-model", stub.base_url,
        document_prefix="text: ", question_prefix="query: ")

    embedder.embed_documents(["Budget"])
    embedder.embed_question("Budget?")

    assert stub.requests[0]["input"] == ["text: Budget"]
    assert stub.requests[1]["input"] == ["query: Budget?"]


def test_identity_without_prefixes_is_the_model_name() -> None:
    """Identify a plain embedder by its model name."""
    embedder = OllamaEmbedder("test-model")

    assert embedder.identity == "test-model"


def test_identity_differs_when_prefixes_differ() -> None:
    """Give embedders with different prefixes different identities."""
    plain = OllamaEmbedder("test-model")
    prefixed = OllamaEmbedder("test-model", question_prefix="query: ")
    other = OllamaEmbedder("test-model", question_prefix="frage: ")

    identities = {plain.identity, prefixed.identity, other.identity}

    assert len(identities) == 3


def test_base_url_with_trailing_slash_is_accepted(stub: OllamaStub) -> None:
    """Reach the server when the address ends with a slash."""
    stub.body = b'{"embeddings": [[1.0]]}'
    embedder = OllamaEmbedder("test-model", stub.base_url + "/")

    vector = embedder.embed_question("Test")

    assert vector == [1.0]


# Exceptions

def test_embed_reports_error_from_server(stub: OllamaStub) -> None:
    """Pass on the error message when the server refuses the request."""
    stub.status = 404
    stub.body = b'{"error": "model \\"test-model\\" not found"}'
    embedder = OllamaEmbedder("test-model", stub.base_url)

    with pytest.raises(EmbeddingError, match="404.*not found"):
        embedder.embed_question("Test")


def test_embed_reports_unreachable_server() -> None:
    """Report clearly when no server answers at the address."""
    embedder = OllamaEmbedder(
        "test-model", unused_local_address(), timeout_seconds=5.0)

    with pytest.raises(EmbeddingError, match="not reachable"):
        embedder.embed_question("Test")


@pytest.mark.parametrize(
    "body",
    [
        b"not json",
        b'{"vectors": [[1.0]]}',
        b"[1.0, 2.0]",
    ],
)
def test_embed_reports_unreadable_answer(
        stub: OllamaStub, body: bytes) -> None:
    """Reject an answer that does not contain embeddings."""
    stub.body = body
    embedder = OllamaEmbedder("test-model", stub.base_url)

    with pytest.raises(EmbeddingError, match="could not be read"):
        embedder.embed_question("Test")


def test_embed_reports_wrong_number_of_vectors(stub: OllamaStub) -> None:
    """Reject an answer with fewer vectors than texts."""
    stub.body = b'{"embeddings": [[1.0]]}'
    embedder = OllamaEmbedder("test-model", stub.base_url)

    with pytest.raises(EmbeddingError, match="1 vectors for 2 texts"):
        embedder.embed_documents(["Eins", "Zwei"])


def test_embedder_cannot_be_used_directly() -> None:
    """Refuse to create the abstract base class."""
    with pytest.raises(TypeError):
        Embedder()
