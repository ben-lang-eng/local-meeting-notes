"""Tests for OllamaLanguageModel against a stand-in server."""

import pytest

from meeting_notes.language_model import (
    LanguageModel,
    LanguageModelError,
    OllamaLanguageModel,
)
from ollama_stub import OllamaStub, unused_local_address

REPLY = b'{"message": {"role": "assistant", "content": "Am 9. Februar."}}'
SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string"}},
    "required": ["answer"],
}


# Zero

def test_generate_returns_an_empty_reply_unchanged(stub: OllamaStub) -> None:
    """Return an empty text when the model writes nothing."""
    stub.body = b'{"message": {"role": "assistant", "content": ""}}'
    model = OllamaLanguageModel("test-model", stub.base_url)

    reply = model.generate("Regeln", "Frage")

    assert reply == ""


def test_generate_without_instructions_sends_only_the_prompt(
        stub: OllamaStub) -> None:
    """Leave out the system message when there are no instructions."""
    stub.body = REPLY
    model = OllamaLanguageModel("test-model", stub.base_url)

    model.generate("", "Wann ist der Go-live?")

    assert stub.requests[0]["messages"] == [
        {"role": "user", "content": "Wann ist der Go-live?"}
    ]


# One

def test_generate_returns_the_text_of_the_reply(stub: OllamaStub) -> None:
    """Return what the model wrote."""
    stub.body = REPLY
    model = OllamaLanguageModel("test-model", stub.base_url)

    reply = model.generate("Antworte kurz.", "Wann ist der Go-live?")

    assert reply == "Am 9. Februar."


def test_generate_sends_the_fixed_settings(stub: OllamaStub) -> None:
    """Send model, messages and the settings chosen at creation."""
    stub.body = REPLY
    model = OllamaLanguageModel(
        "test-model", stub.base_url, temperature=0.1, context_tokens=2048,
        max_reply_tokens=300)

    model.generate("Antworte kurz.", "Wann ist der Go-live?")

    assert stub.paths == ["/api/chat"]
    assert stub.requests == [
        {
            "model": "test-model",
            "messages": [
                {"role": "system", "content": "Antworte kurz."},
                {"role": "user", "content": "Wann ist der Go-live?"},
            ],
            "stream": False,
            "think": False,
            "options": {
                "temperature": 0.1, "num_ctx": 2048, "num_predict": 300},
        }
    ]


# Boundaries

def test_generate_uses_documented_defaults(stub: OllamaStub) -> None:
    """Use a low temperature, fixed context and reply limit."""
    stub.body = REPLY
    model = OllamaLanguageModel("test-model", stub.base_url)

    model.generate("", "Frage")

    assert stub.requests[0]["options"] == {
        "temperature": 0.2, "num_ctx": 8192, "num_predict": 1024}


def test_generate_accepts_temperature_zero(stub: OllamaStub) -> None:
    """Allow the most predictable setting."""
    stub.body = REPLY
    model = OllamaLanguageModel("test-model", stub.base_url, temperature=0.0)

    model.generate("", "Frage")

    assert stub.requests[0]["options"]["temperature"] == 0.0


# Interfaces

def test_generate_with_schema_asks_for_that_format(stub: OllamaStub) -> None:
    """Pass the reply schema on to Ollama."""
    stub.body = REPLY
    model = OllamaLanguageModel("test-model", stub.base_url)

    model.generate("", "Frage", reply_schema=SCHEMA)

    assert stub.requests[0]["format"] == SCHEMA


def test_generate_without_schema_asks_for_no_format(stub: OllamaStub) -> None:
    """Leave the reply format open when no schema is given."""
    stub.body = REPLY
    model = OllamaLanguageModel("test-model", stub.base_url)

    model.generate("", "Frage")

    assert "format" not in stub.requests[0]


# Exceptions

@pytest.mark.parametrize("prompt", ["", "   ", "\n\t"])
def test_generate_rejects_blank_prompt(stub: OllamaStub, prompt: str) -> None:
    """Refuse a prompt without text and call no model."""
    model = OllamaLanguageModel("test-model", stub.base_url)

    with pytest.raises(ValueError, match="blank"):
        model.generate("Regeln", prompt)

    assert stub.requests == []


def test_generate_reports_error_from_server(stub: OllamaStub) -> None:
    """Pass on the error message when the server refuses the request."""
    stub.status = 404
    stub.body = b'{"error": "model not found"}'
    model = OllamaLanguageModel("test-model", stub.base_url)

    with pytest.raises(LanguageModelError, match="404.*not found"):
        model.generate("", "Frage")


def test_generate_reports_unreachable_server() -> None:
    """Report clearly when no server answers at the address."""
    model = OllamaLanguageModel(
        "test-model", unused_local_address(), timeout_seconds=5.0)

    with pytest.raises(LanguageModelError, match="not reachable"):
        model.generate("", "Frage")


@pytest.mark.parametrize(
    "body",
    [
        b"{}",
        b'{"message": "text"}',
        b'{"message": {"role": "assistant"}}',
        b'{"message": {"content": 5}}',
    ],
)
def test_generate_reports_answer_without_reply(
        stub: OllamaStub, body: bytes) -> None:
    """Reject an answer that does not contain the model's text."""
    stub.body = body
    model = OllamaLanguageModel("test-model", stub.base_url)

    with pytest.raises(LanguageModelError, match="could not be read"):
        model.generate("", "Frage")


@pytest.mark.parametrize(
    ("temperature", "context_tokens", "max_reply_tokens", "message"),
    [
        (-0.1, 8192, 1024, "temperature"),
        (0.2, 0, 1024, "context_tokens"),
        (0.2, 8192, 0, "max_reply_tokens"),
    ],
)
def test_model_rejects_invalid_settings(
        temperature: float, context_tokens: int, max_reply_tokens: int,
        message: str) -> None:
    """Refuse a negative temperature or a size without tokens."""
    with pytest.raises(ValueError, match=message):
        OllamaLanguageModel(
            "test-model", temperature=temperature,
            context_tokens=context_tokens,
            max_reply_tokens=max_reply_tokens)


def test_language_model_cannot_be_used_directly() -> None:
    """Refuse to create the abstract base class."""
    with pytest.raises(TypeError):
        LanguageModel()
