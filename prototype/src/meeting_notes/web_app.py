"""The web application: the interface between the page and the logic.

The routes here receive requests from the page, call the parts of the
application and return their results as data. They contain no logic of
their own beyond checking input and choosing the answer status.

Exports:
Services -- the factories the application gets its parts from
create_app -- return the web application
"""

import itertools
import shutil
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from meeting_notes import pipeline
from meeting_notes.background_jobs import BackgroundJobs
from meeting_notes.embedder import EmbeddingError
from meeting_notes.importer import (
    EmptyTranscriptError,
    import_recording,
    import_transcript,
)
from meeting_notes.indexer import MeetingIndexer
from meeting_notes.language_model import LanguageModelError
from meeting_notes.meeting import Meeting
from meeting_notes.meeting_chat import MeetingChat
from meeting_notes.segment import Segment
from meeting_notes.summariser import MeetingSummariser
from meeting_notes.transcriber import Transcriber
from meeting_notes.transcript_parser import TranscriptFormatError
from meeting_notes.transcript_store import (
    MeetingNotFoundError,
    TranscriptStore,
)
from meeting_notes.vector_store import VectorStore
from meeting_notes.web_views import (
    answer_view,
    meeting_view,
    recording_job_view,
    segment_view,
    summary_job_view,
)

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_AUDIO_BYTES = 500 * 1024 * 1024
AUDIO_FILE_ENDINGS = (
    ".flac", ".m4a", ".mp3", ".mp4", ".ogg", ".opus", ".wav", ".webm")
COPY_CHUNK_BYTES = 1024 * 1024
STATIC_FOLDER = Path(__file__).resolve().parent / "static"


@dataclass(frozen=True)
class Services:
    """The factories the application gets its parts from.

    The defaults build the parts with the configured models. Tests
    pass factories that build parts with stand-in models.

    Attributes:
    create_indexer -- return an indexer for a vector store
    create_chat -- return a chat for a vector store
    create_summariser -- return a summariser
    create_transcriber -- return a transcriber
    """

    create_indexer: Callable[[VectorStore], MeetingIndexer] = (
        pipeline.create_indexer)
    create_chat: Callable[[VectorStore], MeetingChat] = pipeline.create_chat
    create_summariser: Callable[[], MeetingSummariser] = (
        pipeline.create_summariser)
    create_transcriber: Callable[[], Transcriber] = (
        pipeline.create_transcriber)


class QuestionRequest(BaseModel):
    """The content of a request that asks a question.

    Attributes:
    question -- the question about the meeting
    """

    question: str


def create_app(
        database_path: Path, services: Services | None = None) -> FastAPI:
    """Return the web application.

    Arguments:
    database_path -- file in which meetings and vectors are stored
    services -- factories for the parts of the application (default:
        parts that use the configured models)

    Every request opens the database for itself and closes it again,
    because requests run in different threads and a database
    connection must stay in the thread that opened it.
    """
    services = services or Services()
    app = FastAPI(
        title="Local Meeting Notes",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    summary_jobs = BackgroundJobs()
    recording_jobs = BackgroundJobs()
    recording_numbers = itertools.count(1)
    app.state.summary_jobs = summary_jobs
    app.state.recording_jobs = recording_jobs
    app.mount("/static", StaticFiles(directory=STATIC_FOLDER), name="static")

    @app.get("/", include_in_schema=False)
    def show_page() -> FileResponse:
        """Return the page of the application."""
        return FileResponse(STATIC_FOLDER / "index.html")

    def load_segments(meeting_id: int) -> list[Segment]:
        """Return the segments of a meeting, or answer "not found".

        Arguments:
        meeting_id -- identifier of the meeting

        Raise HTTPException with status 404 if there is no such
        meeting.
        """
        with TranscriptStore(database_path) as store:
            try:
                return store.get_segments(meeting_id)
            except MeetingNotFoundError as error:
                raise HTTPException(404, str(error)) from error

    @app.get("/api/meetings")
    def list_meetings() -> list[dict[str, object]]:
        """Return all imported meetings, oldest first."""
        with TranscriptStore(database_path) as store:
            return [meeting_view(m) for m in store.list_meetings()]

    @app.post("/api/meetings", status_code=201)
    def upload_meeting(file: UploadFile) -> dict[str, object]:
        """Import an uploaded transcript and prepare it for questions.

        Arguments:
        file -- the uploaded transcript file

        Answer with status 400 if the file cannot be imported, 413 if
        it is too large, and 503 if the embedding model is not
        available. In the last case the meeting is imported and is
        prepared when the first question is asked.
        """
        file_name = Path(file.filename or "").name
        if not file_name:
            raise HTTPException(400, "The upload has no file name.")
        content = file.file.read(MAX_UPLOAD_BYTES + 1)
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                413, "The file is larger than 5 MB.")

        # The importer reads from a file, and takes the title from its
        # name, so the upload is saved under its own name first.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / file_name
            path.write_bytes(content)
            with TranscriptStore(database_path) as store:
                try:
                    meeting_id = import_transcript(path, store)
                except (TranscriptFormatError,
                        EmptyTranscriptError) as error:
                    raise HTTPException(400, str(error)) from error
                segments = store.get_segments(meeting_id)
                meeting = store.list_meetings()[-1]

        with VectorStore(database_path) as vector_store:
            try:
                services.create_indexer(vector_store).index(
                    meeting_id, segments)
            except EmbeddingError as error:
                raise HTTPException(503, str(error)) from error
        return {**meeting_view(meeting), "segment_count": len(segments)}

    def transcribe_and_store(audio_path: Path) -> Meeting:
        """Make a meeting from an uploaded recording, then delete it.

        Arguments:
        audio_path -- the uploaded recording, in a folder of its own

        This runs in the background. The recording is deleted when the
        work ends, whether it succeeded or not, so that no audio stays
        on disk. If the embedding model is not available, the meeting
        is stored anyway and prepared when the first question is asked.

        Raise the errors of transcription and of an empty recording.
        """
        try:
            with TranscriptStore(database_path) as store:
                meeting_id = import_recording(
                    audio_path, services.create_transcriber(), store)
                segments = store.get_segments(meeting_id)
                meeting = store.list_meetings()[-1]
            with VectorStore(database_path) as vector_store:
                try:
                    services.create_indexer(vector_store).index(
                        meeting_id, segments)
                except EmbeddingError:
                    pass
            return meeting
        finally:
            shutil.rmtree(audio_path.parent, ignore_errors=True)

    @app.post("/api/recordings", status_code=202)
    def upload_recording(file: UploadFile) -> dict[str, object]:
        """Accept a recording and transcribe it in the background.

        Arguments:
        file -- the uploaded audio file

        Answer with the number and state of the transcription. Answer
        with status 400 if the file type is not supported, and 413 if
        the file is too large.
        """
        file_name = Path(file.filename or "").name
        if Path(file_name).suffix.lower() not in AUDIO_FILE_ENDINGS:
            raise HTTPException(
                400, f"Audio files of type '{Path(file_name).suffix}'"
                " are not supported.")

        # The recording is copied in pieces, so that a long one does
        # not have to fit into memory.
        folder = Path(tempfile.mkdtemp(prefix="meeting-notes-"))
        audio_path = folder / file_name
        copied = 0
        with audio_path.open("wb") as target:
            while chunk := file.file.read(COPY_CHUNK_BYTES):
                copied += len(chunk)
                if copied > MAX_AUDIO_BYTES:
                    break
                target.write(chunk)
        if copied > MAX_AUDIO_BYTES:
            shutil.rmtree(folder, ignore_errors=True)
            raise HTTPException(
                413, "The recording is larger than 500 MB.")

        job_id = next(recording_numbers)
        recording_jobs.start(job_id, lambda: transcribe_and_store(audio_path))
        return recording_job_view(job_id, recording_jobs.get(job_id))

    @app.get("/api/recordings/{job_id}")
    def get_recording(job_id: int) -> dict[str, object]:
        """Return the state of a transcription.

        Arguments:
        job_id -- number given when the recording was uploaded

        Answer with status 404 if there is no such transcription.
        """
        job = recording_jobs.get(job_id)
        if job is None:
            raise HTTPException(
                404, f"There is no transcription with number {job_id}.")
        return recording_job_view(job_id, job)

    @app.get("/api/meetings/{meeting_id}/segments")
    def list_segments(meeting_id: int) -> list[dict[str, object]]:
        """Return the transcript of a meeting.

        Arguments:
        meeting_id -- identifier of the meeting

        Answer with status 404 if there is no such meeting.
        """
        return [segment_view(s) for s in load_segments(meeting_id)]

    @app.post("/api/meetings/{meeting_id}/questions")
    def ask_question(
            meeting_id: int, request: QuestionRequest) -> dict[str, object]:
        """Answer a question about a meeting.

        Arguments:
        meeting_id -- identifier of the meeting
        request -- the question

        Answer with status 400 if the question is blank, 404 if there
        is no such meeting, and 503 if a model is not available.
        """
        segments = load_segments(meeting_id)
        if not request.question.strip():
            raise HTTPException(400, "The question must not be blank.")

        with VectorStore(database_path) as vector_store:
            try:
                # Indexing again is cheap when the vectors exist, and
                # repairs a meeting whose first indexing failed.
                services.create_indexer(vector_store).index(
                    meeting_id, segments)
                answer = services.create_chat(vector_store).ask(
                    meeting_id, request.question)
            except (EmbeddingError, LanguageModelError) as error:
                raise HTTPException(503, str(error)) from error
        return answer_view(answer)

    @app.post("/api/meetings/{meeting_id}/summary", status_code=202)
    def start_summary(meeting_id: int) -> dict[str, object]:
        """Start writing the summary of a meeting in the background.

        Arguments:
        meeting_id -- identifier of the meeting

        Answer with the state of the summary, which is "running". If a
        summary is running already, that one continues. Answer with
        status 404 if there is no such meeting.
        """
        segments = load_segments(meeting_id)
        summariser = services.create_summariser()
        summary_jobs.start(
            meeting_id, lambda: summariser.summarise(segments))
        return summary_job_view(summary_jobs.get(meeting_id))

    @app.get("/api/meetings/{meeting_id}/summary")
    def get_summary(meeting_id: int) -> dict[str, object]:
        """Return the state of the summary of a meeting.

        Arguments:
        meeting_id -- identifier of the meeting

        Answer with status 404 if there is no such meeting.
        """
        load_segments(meeting_id)
        return summary_job_view(summary_jobs.get(meeting_id))

    return app
