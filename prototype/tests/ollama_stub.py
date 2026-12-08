"""A stand-in for the Ollama server, for tests that need no model.

The stand-in answers on a local port, so tests exercise the real
request and response handling without Ollama.

Exports:
OllamaStub -- local server that records requests and gives a set answer
unused_local_address -- an address on which nothing is listening
"""

import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class OllamaStub:
    """A local server that records requests and gives a set answer.

    Attributes:
    requests -- the JSON content of every request received
    paths -- the path of every request received
    status -- HTTP status of the answer (default 200)
    body -- content of the answer, as bytes

    Public methods:
    close -- stop the server
    """

    def __init__(self) -> None:
        """Start the server on a free local port."""
        self.requests: list[dict[str, object]] = []
        self.paths: list[str] = []
        self.status = 200
        self.body = b'{"embeddings": []}'
        stub = self

        class Handler(BaseHTTPRequestHandler):
            """Answers every POST request with the stub's set answer."""

            def do_POST(self) -> None:
                """Record the request and send the set answer."""
                length = int(self.headers["Content-Length"])
                stub.requests.append(json.loads(self.rfile.read(length)))
                stub.paths.append(self.path)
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


def unused_local_address() -> str:
    """Return a local address on which no server is listening."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    return f"http://127.0.0.1:{port}"
