"""Fixtures shared by several test modules."""

from collections.abc import Iterator

import pytest

from ollama_stub import OllamaStub


@pytest.fixture
def stub() -> Iterator[OllamaStub]:
    """Provide a running stand-in Ollama server; stop it afterwards."""
    server = OllamaStub()
    yield server
    server.close()
