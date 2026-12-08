"""Sending requests to the local Ollama server.

Exports:
OllamaError -- raised when Ollama cannot be reached or reports an error
OllamaClient -- sends JSON requests to Ollama and returns the answers
"""

import json
import urllib.error
import urllib.request


class OllamaError(RuntimeError):
    """Raised when Ollama cannot be reached or reports an error."""


class OllamaClient:
    """Sends JSON requests to an Ollama server and returns the answers.

    This is the only place that talks to Ollama over the network. The
    address defaults to the Ollama service on this machine, so no
    meeting content leaves it.

    Public methods:
    post -- send a request and return the answer
    """

    def __init__(
            self,
            base_url: str = "http://127.0.0.1:11434",
            timeout_seconds: float = 120.0) -> None:
        """Set the server address and how long to wait for it.

        Arguments:
        base_url -- address of the Ollama server (default: local)
        timeout_seconds -- longest wait for an answer (default 120)
        """
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds

    def post(self, path: str, payload: dict[str, object]) -> dict[str, object]:
        """Send a request to Ollama and return its answer.

        Arguments:
        path -- path of the operation, such as "/api/embed"
        payload -- the request content, sent as JSON

        Raise OllamaError if the server cannot be reached, answers
        with an error status, or answers with something other than a
        JSON object.
        """
        url = self._base_url + "/" + path.lstrip("/")
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )

        try:
            with urllib.request.urlopen(
                    request, timeout=self._timeout_seconds) as response:
                body = response.read()
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise OllamaError(
                f"Ollama reported an error ({error.code}): {detail}"
            ) from error
        except (urllib.error.URLError, TimeoutError) as error:
            raise OllamaError(
                f"Ollama is not reachable at {url}.") from error

        try:
            answer = json.loads(body)
        except ValueError as error:
            raise OllamaError(
                "Ollama returned an answer that could not be read."
            ) from error
        if not isinstance(answer, dict):
            raise OllamaError(
                "Ollama returned an answer that could not be read.")
        return answer
