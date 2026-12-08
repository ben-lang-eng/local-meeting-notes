"""Transcribe an audio file into a WebVTT transcript.

The transcript can then be imported on the web page or given to the
other scripts. The speech model runs on this machine.

The model has to be downloaded once, which is the only time this
script uses the internet. Without --download it never opens a
connection.

Usage, from the prototype folder:

    PYTHONPATH=src python scripts/transcribe.py AUDIO OUTPUT.vtt

First use of a model:

    PYTHONPATH=src python scripts/transcribe.py \\
        AUDIO OUTPUT.vtt --download
"""

import argparse
import sys
import time
from pathlib import Path

from meeting_notes.settings import (
    TRANSCRIPTION_LANGUAGE,
    TRANSCRIPTION_MODEL,
)
from meeting_notes.transcriber import TranscriptionError, WhisperTranscriber
from meeting_notes.vtt_writer import format_vtt


def parse_arguments() -> argparse.Namespace:
    """Return the options given on the command line."""
    parser = argparse.ArgumentParser(
        description="Transcribe an audio file into a WebVTT transcript.")
    parser.add_argument("audio", type=Path, help="the recording")
    parser.add_argument("output", type=Path, help="the .vtt file to write")
    parser.add_argument(
        "--model", default=TRANSCRIPTION_MODEL,
        help=f"Whisper model (default: {TRANSCRIPTION_MODEL})")
    parser.add_argument(
        "--language", default=TRANSCRIPTION_LANGUAGE,
        help=f"language of the recording (default: {TRANSCRIPTION_LANGUAGE})")
    parser.add_argument(
        "--download", action="store_true",
        help="fetch the model from the internet if it is missing")
    return parser.parse_args()


def main() -> int:
    """Transcribe the file given on the command line.

    Return 0 on success and 1 when an error was reported.
    """
    arguments = parse_arguments()
    transcriber = WhisperTranscriber(
        arguments.model, arguments.language, arguments.download)

    try:
        # Loaded first, so that the time shown is transcription only.
        transcriber.load()
        started = time.monotonic()
        segments = transcriber.transcribe(arguments.audio)
    except (FileNotFoundError, TranscriptionError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    seconds = time.monotonic() - started

    arguments.output.write_text(format_vtt(segments), encoding="utf-8")
    length = segments[-1].end_seconds if segments else 0.0
    print(
        f"{len(segments)} segments written to {arguments.output}.\n"
        f"Speech up to {length:.0f} s was transcribed in {seconds:.0f} s"
        f" with the model '{arguments.model}'.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
