"""Ask a question about a transcript file from the terminal.

The transcript is imported, split into passages and embedded, and the
question is then answered from the best matching passages. Everything
is kept in memory, so each run starts from the file again.

The script needs a running Ollama server with the models named in
meeting_notes/settings.py.

Usage, from the prototype folder:

    PYTHONPATH=src python scripts/ask.py TRANSCRIPT "QUESTION"

Example:

    PYTHONPATH=src python scripts/ask.py \\
        ../data/samples/kundenportal-meeting.vtt "Wann ist der Go-live?"
"""

import argparse
import sys
from pathlib import Path

from meeting_notes.answer import Answer, Citation
from meeting_notes.embedder import EmbeddingError
from meeting_notes.importer import EmptyTranscriptError, import_transcript
from meeting_notes.language_model import LanguageModelError
from meeting_notes.pipeline import create_chat, create_indexer
from meeting_notes.timecode import format_timecode
from meeting_notes.transcript_parser import TranscriptFormatError
from meeting_notes.transcript_store import TranscriptStore
from meeting_notes.vector_store import VectorStore


def parse_arguments() -> argparse.Namespace:
    """Return transcript path and question from the command line."""
    parser = argparse.ArgumentParser(
        description="Ask a question about a meeting transcript.")
    parser.add_argument("transcript", type=Path, help="path of a .vtt file")
    parser.add_argument("question", help="the question to ask")
    return parser.parse_args()


def answer_question(transcript: Path, question: str) -> Answer:
    """Return the answer to a question about a transcript file.

    Arguments:
    transcript -- path of the transcript file
    question -- the question to ask

    Raise the errors of import, embedding and the language model.
    """
    with TranscriptStore() as transcript_store, VectorStore() as vector_store:
        meeting_id = import_transcript(transcript, transcript_store)
        segments = transcript_store.get_segments(meeting_id)
        create_indexer(vector_store).index(meeting_id, segments)
        return create_chat(vector_store).ask(meeting_id, question)


def format_passage(citation: Citation) -> str:
    """Return a passage with its number and times, ready to print.

    Arguments:
    citation -- the passage to show
    """
    chunk = citation.chunk
    start = format_timecode(chunk.start_seconds)
    end = format_timecode(chunk.end_seconds)
    indented = chunk.text.replace("\n", "\n    ")
    return f"[{citation.passage_number}] {start} - {end}\n    {indented}"


def print_answer(answer: Answer) -> None:
    """Print an answer with the passages behind it.

    Arguments:
    answer -- the answer to show
    """
    print(f"Question: {answer.question}\n")
    print(f"Answer:   {answer.text}\n")

    if answer.sources_confirmed:
        print("Sources:")
        passages = answer.citations
    elif answer.found:
        print("Sources not confirmed. Passages that were consulted:")
        passages = answer.consulted
    else:
        print("No answer found. Passages that were consulted:")
        passages = answer.consulted
    for passage in passages:
        print(format_passage(passage))


def main() -> int:
    """Answer the question given on the command line.

    Return 0 on success and 1 when an error was reported.
    """
    arguments = parse_arguments()
    try:
        answer = answer_question(arguments.transcript, arguments.question)
    except (FileNotFoundError, TranscriptFormatError, EmptyTranscriptError,
            EmbeddingError, LanguageModelError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print_answer(answer)
    return 0


if __name__ == "__main__":
    sys.exit(main())
