"""Measure speed and accuracy of transcription on a set of test clips.

A test set is a folder with recordings and a file manifest.json that
gives the reference text of each one, as written by
scripts/fetch_test_audio.py. Every clip is transcribed with each of the
given Whisper models. One line is printed per model: the time taken,
how that compares with the length of the recordings, and the word
error rate over all clips together.

With --report, the reference and the transcription of every clip are
written to a file, so that the errors can be read.

The models have to be downloaded once. Without --download the script
never opens a connection.

Usage, from the prototype folder:

    PYTHONPATH=src python scripts/evaluate_transcription.py \\
        ../data/audio/tuda-de --models small turbo
"""

import argparse
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import av

from meeting_notes.settings import TRANSCRIPTION_LANGUAGE
from meeting_notes.transcriber import TranscriptionError, WhisperTranscriber
from meeting_notes.word_error_rate import count_word_errors, normalise_words


@dataclass(frozen=True)
class ClipResult:
    """The transcription of one clip beside its reference.

    Attributes:
    file_name -- name of the recording
    reference -- the correct text
    hypothesis -- what the model transcribed
    errors -- number of word errors
    reference_words -- number of words in the reference
    """

    file_name: str
    reference: str
    hypothesis: str
    errors: int
    reference_words: int


def parse_arguments() -> argparse.Namespace:
    """Return the options given on the command line."""
    parser = argparse.ArgumentParser(
        description="Measure transcription speed and word error rate.")
    parser.add_argument(
        "folder", type=Path,
        help="folder with recordings and manifest.json")
    parser.add_argument(
        "--models", nargs="+", default=["small", "turbo"],
        help="Whisper models to compare (default: small turbo)")
    parser.add_argument(
        "--language", default=TRANSCRIPTION_LANGUAGE,
        help=f"language of the recordings (default: {TRANSCRIPTION_LANGUAGE})")
    parser.add_argument(
        "--download", action="store_true",
        help="fetch missing models from the internet")
    parser.add_argument(
        "--report", type=Path,
        help="file to write every reference and transcription to")
    return parser.parse_args()


def audio_seconds(path: Path) -> float:
    """Return the length of a recording in seconds.

    Arguments:
    path -- the recording
    """
    with av.open(str(path)) as container:
        return container.duration / av.time_base


def transcribe_clips(
        transcriber: WhisperTranscriber, folder: Path,
        clips: list[dict[str, str]]) -> list[ClipResult]:
    """Return the result of transcribing every clip of a test set.

    Arguments:
    transcriber -- the transcriber to measure
    folder -- folder that holds the recordings
    clips -- file name and reference text of each clip

    Raise TranscriptionError if the model or a clip cannot be used.
    """
    results = []
    for clip in clips:
        segments = transcriber.transcribe(folder / clip["file"])
        hypothesis = " ".join(segment.text for segment in segments)
        results.append(ClipResult(
            file_name=clip["file"],
            reference=clip["text"],
            hypothesis=hypothesis,
            errors=count_word_errors(clip["text"], hypothesis),
            reference_words=len(normalise_words(clip["text"])),
        ))
    return results


def format_report(model: str, results: list[ClipResult]) -> list[str]:
    """Return the report lines for one model.

    Arguments:
    model -- name of the Whisper model
    results -- the result of every clip
    """
    lines = [f"## Model {model}", ""]
    for result in results:
        lines += [
            f"**{result.file_name}**: {result.errors} errors in"
            f" {result.reference_words} words",
            "",
            f"- Reference: {result.reference}",
            f"- Transcribed: {result.hypothesis}",
            "",
        ]
    return lines


def main() -> int:
    """Evaluate every model given on the command line.

    Return 0 on success and 1 when the test set cannot be used.
    """
    arguments = parse_arguments()
    manifest_path = arguments.folder / "manifest.json"
    if not manifest_path.is_file():
        print(f"Error: there is no file {manifest_path}.", file=sys.stderr)
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    clips = manifest["clips"]
    seconds_of_audio = sum(
        audio_seconds(arguments.folder / clip["file"]) for clip in clips)

    print(f"{len(clips)} clips, {seconds_of_audio:.0f} s of recordings,"
          f" from {manifest['dataset']}\n")
    print("| Model | Time | Speed against real time | Word errors"
          " | Word error rate |")
    print("|---|---|---|---|---|")

    report = [f"# Transcription of {manifest['dataset']}", ""]
    for model in arguments.models:
        transcriber = WhisperTranscriber(
            model, arguments.language, arguments.download)
        try:
            # Loaded first, so that the time measured is transcription
            # only and not loading or downloading the model.
            transcriber.load()
            started = time.monotonic()
            results = transcribe_clips(transcriber, arguments.folder, clips)
        except TranscriptionError as error:
            print(f"| {model} | skipped: {error} |", flush=True)
            continue
        seconds = time.monotonic() - started

        errors = sum(result.errors for result in results)
        words = sum(result.reference_words for result in results)
        print(
            f"| {model} | {seconds:.0f} s"
            f" | {seconds_of_audio / seconds:.1f}x"
            f" | {errors} of {words} | {errors / words:.1%} |", flush=True)
        report += format_report(model, results)

    if arguments.report is not None:
        arguments.report.write_text("\n".join(report), encoding="utf-8")
        print(f"\nReport written to {arguments.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
