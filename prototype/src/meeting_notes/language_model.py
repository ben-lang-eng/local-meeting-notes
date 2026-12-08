"""Generating text with a language model.

Exports:
LanguageModelError -- raised when the model cannot produce a reply
LanguageModel -- abstract base class shared by all language models
OllamaLanguageModel -- language model that calls a local Ollama server
"""

from abc import ABC, abstractmethod

from meeting_notes.ollama_client import OllamaClient, OllamaError


class LanguageModelError(RuntimeError):
    """Raised when the language model cannot produce a reply."""


class LanguageModel(ABC):
    """Common interface of all language models.

    Public methods:
    generate -- return the model's reply to a prompt
    """

    @abstractmethod
    def generate(
            self,
            instructions: str,
            prompt: str,
            reply_schema: dict[str, object] | None = None) -> str:
        """Return the model's reply to a prompt.

        Arguments:
        instructions -- fixed rules the model must follow; may be empty
        prompt -- the task for this call
        reply_schema -- JSON schema the reply must match (default:
            none, which allows free text)

        Raise ValueError if the prompt is blank.
        Raise LanguageModelError if no reply can be produced.
        """


class OllamaLanguageModel(LanguageModel):
    """Language model that calls an Ollama server on this machine.

    The settings that shape the reply are fixed when the object is
    created, and not left to Ollama's defaults. Thinking mode is always
    off, because it adds a long wait on a processor without improving
    the tasks of this application.
    """

    def __init__(
            self,
            model: str,
            base_url: str = "http://127.0.0.1:11434",
            temperature: float = 0.2,
            context_tokens: int = 8192,
            max_reply_tokens: int = 1024,
            timeout_seconds: float = 300.0) -> None:
        """Set the model and how it is called.

        Arguments:
        model -- name of the language model in Ollama
        base_url -- address of the Ollama server (default: local)
        temperature -- randomness of the reply, from 0 for the most
            predictable (default 0.2)
        context_tokens -- size of the context reserved for prompt and
            reply (default 8192)
        max_reply_tokens -- length at which a reply is cut off, so
            that a reply that does not end cannot run for minutes
            (default 1024)
        timeout_seconds -- longest wait for a reply (default 300)

        Raise ValueError if temperature is negative, or context_tokens
        or max_reply_tokens is below 1.
        """
        if temperature < 0:
            raise ValueError("temperature must not be negative.")
        if context_tokens < 1:
            raise ValueError("context_tokens must be at least 1.")
        if max_reply_tokens < 1:
            raise ValueError("max_reply_tokens must be at least 1.")
        self._model = model
        self._client = OllamaClient(base_url, timeout_seconds)
        self._temperature = temperature
        self._context_tokens = context_tokens
        self._max_reply_tokens = max_reply_tokens

    def generate(
            self,
            instructions: str,
            prompt: str,
            reply_schema: dict[str, object] | None = None) -> str:
        """Return the model's reply to a prompt.

        Arguments:
        instructions -- fixed rules the model must follow; may be empty
        prompt -- the task for this call
        reply_schema -- JSON schema the reply must match (default:
            none, which allows free text)

        Raise ValueError if the prompt is blank.
        Raise LanguageModelError if Ollama cannot be reached, reports
        an error, or answers without a reply.
        """
        if not prompt.strip():
            raise ValueError("The prompt must not be blank.")

        payload = self._build_payload(instructions, prompt, reply_schema)
        try:
            answer = self._client.post("/api/chat", payload)
        except OllamaError as error:
            raise LanguageModelError(str(error)) from error

        message = answer.get("message")
        reply = message.get("content") if isinstance(message, dict) else None
        if not isinstance(reply, str):
            raise LanguageModelError(
                "Ollama returned an answer that could not be read.")
        return reply

    def _build_payload(
            self,
            instructions: str,
            prompt: str,
            reply_schema: dict[str, object] | None) -> dict[str, object]:
        """Return the content of the request sent to Ollama.

        Arguments:
        instructions -- fixed rules the model must follow; may be empty
        prompt -- the task for this call
        reply_schema -- JSON schema the reply must match, or None
        """
        # The instructions go first, so that Ollama can reuse them
        # from its cache when only the prompt changes.
        messages = []
        if instructions.strip():
            messages.append({"role": "system", "content": instructions})
        messages.append({"role": "user", "content": prompt})

        payload: dict[str, object] = {
            "model": self._model,
            "messages": messages,
            "stream": False,
            "think": False,
            "options": {
                "temperature": self._temperature,
                "num_ctx": self._context_tokens,
                "num_predict": self._max_reply_tokens,
            },
        }
        if reply_schema is not None:
            payload["format"] = reply_schema
        return payload
