"""Tests for OllamaClient against a stand-in server on this machine."""

import pytest

from meeting_notes.ollama_client import OllamaClient, OllamaError
from ollama_stub import OllamaStub, unused_local_address


# Zero

def test_post_empty_payload_returns_the_answer(stub: OllamaStub) -> None:
    """Send a request without content and return the server's answer."""
    stub.body = b"{}"
    client = OllamaClient(stub.base_url)

    answer = client.post("/api/version", {})

    assert answer == {}
    assert stub.requests == [{}]


# One

def test_post_sends_payload_and_returns_answer(stub: OllamaStub) -> None:
    """Send the payload to the given path and return the answer."""
    stub.body = b'{"done": true, "count": 3}'
    client = OllamaClient(stub.base_url)

    answer = client.post("/api/embed", {"model": "test-model"})

    assert answer == {"done": True, "count": 3}
    assert stub.requests == [{"model": "test-model"}]
    assert stub.paths == ["/api/embed"]


# Boundaries

def test_post_keeps_non_ascii_text_unchanged(stub: OllamaStub) -> None:
    """Send and receive umlauts and other non-ASCII characters."""
    stub.body = '{"reply": "Grüezi – ça va?"}'.encode("utf-8")
    client = OllamaClient(stub.base_url)

    answer = client.post("/api/chat", {"prompt": "Säntis für 3'200 CHF"})

    assert answer == {"reply": "Grüezi – ça va?"}
    assert stub.requests == [{"prompt": "Säntis für 3'200 CHF"}]


# Interfaces

@pytest.mark.parametrize(
    ("url_suffix", "path"),
    [
        ("", "/api/chat"),
        ("/", "/api/chat"),
        ("", "api/chat"),
        ("/", "api/chat"),
    ],
)
def test_post_joins_address_and_path_with_one_slash(
        stub: OllamaStub, url_suffix: str, path: str) -> None:
    """Reach the same path however address and path are written."""
    stub.body = b"{}"
    client = OllamaClient(stub.base_url + url_suffix)

    client.post(path, {})

    assert stub.paths == ["/api/chat"]


# Exceptions

def test_post_reports_error_status_with_detail(stub: OllamaStub) -> None:
    """Include status and message when the server refuses a request."""
    stub.status = 500
    stub.body = b'{"error": "out of memory"}'
    client = OllamaClient(stub.base_url)

    with pytest.raises(OllamaError, match="500.*out of memory"):
        client.post("/api/chat", {})


def test_post_reports_unreachable_server() -> None:
    """Report clearly when no server answers at the address."""
    client = OllamaClient(unused_local_address(), timeout_seconds=5.0)

    with pytest.raises(OllamaError, match="not reachable"):
        client.post("/api/chat", {})


@pytest.mark.parametrize("body", [b"not json", b"", b"[1, 2]", b'"text"'])
def test_post_reports_unreadable_answer(
        stub: OllamaStub, body: bytes) -> None:
    """Reject an answer that is not a JSON object."""
    stub.body = body
    client = OllamaClient(stub.base_url)

    with pytest.raises(OllamaError, match="could not be read"):
        client.post("/api/chat", {})
