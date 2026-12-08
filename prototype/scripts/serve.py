"""Start the web application on this machine.

The server listens on the local address only, so the page cannot be
reached from other machines. Meetings and vectors are kept in one
database file.

The page needs a running Ollama server with the models named in
meeting_notes/settings.py.

Usage, from the prototype folder:

    PYTHONPATH=src python scripts/serve.py

Then open http://127.0.0.1:8000 in a browser.
"""

import argparse
from pathlib import Path

import uvicorn

from meeting_notes.web_app import create_app

LOCAL_ADDRESS = "127.0.0.1"
DEFAULT_DATABASE = (
    Path(__file__).resolve().parents[2] / "data" / "meeting-notes.sqlite"
)


def main() -> None:
    """Start the server with the options from the command line."""
    parser = argparse.ArgumentParser(
        description="Start the meeting notes web application.")
    parser.add_argument(
        "--port", type=int, default=8000, help="port to listen on")
    parser.add_argument(
        "--database", type=Path, default=DEFAULT_DATABASE,
        help="database file (default: data/meeting-notes.sqlite)")
    arguments = parser.parse_args()

    arguments.database.parent.mkdir(parents=True, exist_ok=True)
    print(f"Open http://{LOCAL_ADDRESS}:{arguments.port} in a browser.")
    uvicorn.run(
        create_app(arguments.database),
        host=LOCAL_ADDRESS, port=arguments.port)


if __name__ == "__main__":
    main()
