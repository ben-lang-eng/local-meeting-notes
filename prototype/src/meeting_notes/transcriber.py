"""Turning recorded speech into transcript segments.

Exports:
TranscriptionError -- raised when audio cannot be transcribed
Transcriber -- abstract base class shared by all transcribers
WhisperTranscriber -- transcriber that runs a Whisper model locally
"""

from abc import ABC, abstractmethod
from pathlib import Path

from meeting_notes.segment import Segment


class TranscriptionError(RuntimeError):
    """Raised when an audio file cannot be transcribed."""


class Transcriber(ABC):
    """Common interface of all transcribers.

    Public methods:
    transcribe -- return the segments spoken in an audio file
    """

    @abstractmethod
    def transcribe(self, audio_path: Path) -> list[Segment]:
        """Return the segments spoken in an audio file.

        Arguments:
        audio_path -- the recording to transcribe

        The segments are numbered from 1 in spoken order.

        Raise FileNotFoundError if the file does not exist.
        Raise TranscriptionError if the audio cannot be transcribed.
        """


class WhisperTranscriber(Transcriber):
    """Transcriber that runs a Whisper model on this machine.

    The model runs on the processor with 8-bit weights. It does not
    tell speakers apart, so every segment has no speaker.

    By default nothing is fetched from the internet: the model must
    already be on this machine. Downloading it is a separate, explicit
    step, so that transcribing a meeting never opens a connection.

    Public methods:
    load -- load the model ahead of the first transcription
    transcribe -- return the segments spoken in an audio file
    """

    def __init__(
            self,
            model_size: str = "turbo",
            language: str = "de",
            allow_download: bool = False,
            model: object | None = None) -> None:
        """Set the model and how it is used.

        Arguments:
        model_size -- name of the Whisper model, such as "small" or
            "turbo", or the folder of a model (default "turbo")
        language -- language of the recordings, as a two-letter code
            (default "de")
        allow_download -- fetch the model from the internet if it is
            not on this machine yet (default False)
        model -- a loaded model to use instead of loading one; meant
            for tests
        """
        self._model_size = model_size
        self._language = language
        self._allow_download = allow_download
        self._model = model

    def transcribe(self, audio_path: Path) -> list[Segment]:
        """Return the segments spoken in an audio file.

        Arguments:
        audio_path -- the recording to transcribe

        Stretches without speech are skipped. Segments without text
        are left out, and the others are numbered from 1.

        Raise FileNotFoundError if the file does not exist.
        Raise TranscriptionError if the model is not available or the
        file cannot be read as audio.
        """
        if not audio_path.is_file():
            raise FileNotFoundError(f"There is no file {audio_path}.")

        model = self._load_model()
        try:
            pieces, _ = model.transcribe(
                str(audio_path), language=self._language, vad_filter=True)
            # The model works while the pieces are read, so errors in
            # the audio also show up here.
            spoken = [
                (piece.start, piece.end, piece.text.strip())
                for piece in pieces
            ]
        except Exception as error:
            raise TranscriptionError(
                f"The file {audio_path.name} could not be transcribed:"
                f" {error}") from error

        with_text = [piece for piece in spoken if piece[2]]
        return [
            Segment(
                cue_index=number,
                speaker=None,
                start_seconds=float(start),
                end_seconds=float(end),
                text=text,
            )
            for number, (start, end, text) in enumerate(with_text, start=1)
        ]

    def load(self) -> None:
        """Load the model now, and not at the first transcription.

        Loading takes seconds, and downloading a model much longer.
        Calling this first keeps that time out of a measurement.

        Raise TranscriptionError if the model is not on this machine
        and downloading is not allowed, or if it cannot be loaded.
        """
        self._load_model()

    def _load_model(self) -> object:
        """Return the Whisper model, loading it on first use.

        Raise TranscriptionError if the model is not on this machine
        and downloading is not allowed, or if it cannot be loaded.
        """
        if self._model is not None:
            return self._model

        # Imported here because loading the library takes seconds and
        # most uses of the application never transcribe.
        from faster_whisper import WhisperModel

        try:
            self._model = WhisperModel(
                self._model_size,
                device="cpu",
                compute_type="int8",
                local_files_only=not self._allow_download,
            )
        except Exception as error:
            hint = (
                "" if self._allow_download
                else " It may not have been downloaded yet.")
            raise TranscriptionError(
                f"The transcription model '{self._model_size}' could"
                f" not be loaded.{hint} Reason: {error}") from error
        return self._model
