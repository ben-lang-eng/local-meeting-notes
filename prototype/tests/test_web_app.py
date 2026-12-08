"""Tests for the web application, with stand-in models."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from fake_embedder import FakeEmbedder
from fake_language_model import FakeLanguageModel
from meeting_notes.chunker import Chunker
from meeting_notes.indexer import MeetingIndexer
from meeting_notes.meeting_chat import MeetingChat
from meeting_notes.retriever import Retriever
from meeting_notes.summariser import MeetingSummariser
from meeting_notes.vector_store import VectorStore
from meeting_notes.web_app import MAX_UPLOAD_BYTES, Services, create_app

SAMPLE_MEETING = (
    Path(__file__).resolve().parents[2]
    / "data" / "samples" / "kundenportal-meeting.vtt"
)
SMALL_TRANSCRIPT = (
    "WEBVTT\n"
    "\n"
    "00:00:01.000 --> 00:00:04.000\n"
    "<v Petra Hofstetter>Go-live ist neu am 9. Februar.</v>\n"
    "\n"
    "00:00:05.000 --> 00:00:07.000\n"
    "<v Sandra Keller>Ist notiert.</v>\n"
)
ANSWER_REPLY = json.dumps(
    {"found": True, "answer": "Am 9. Februar.", "sources": [1]})
NOTES_REPLY = json.dumps({
    "decisions": ["Go-live am 9. Februar."],
    "action_items": [
        {"owner": "Sandra Keller", "task": "Protokoll führen", "due": ""}],
    "summary": "Der Go-live-Termin wurde festgelegt.",
})


def make_client(
        tmp_path: Path,
        chat_model: FakeLanguageModel | None = None,
        summary_model: FakeLanguageModel | None = None,
        embedder: FakeEmbedder | None = None) -> TestClient:
    """Return a client for an application that uses stand-in models.

    Arguments:
    tmp_path -- folder for the database file
    chat_model -- language model of the chat (default: one that
        answers every question with ANSWER_REPLY once)
    summary_model -- language model of the summariser (default: one
        that returns NOTES_REPLY once)
    embedder -- embedder for indexing and questions (default: one
        that gives every text the same vector)
    """
    chat_model = chat_model or FakeLanguageModel(ANSWER_REPLY)
    summary_model = summary_model or FakeLanguageModel(NOTES_REPLY)
    embedder = embedder or FakeEmbedder()

    def create_indexer(vector_store: VectorStore) -> MeetingIndexer:
        """Return an indexer that uses the stand-in embedder.

        Arguments:
        vector_store -- where chunks and vectors are saved
        """
        return MeetingIndexer(Chunker(), embedder, vector_store)

    def create_chat(vector_store: VectorStore) -> MeetingChat:
        """Return a chat that uses the stand-in models.

        Arguments:
        vector_store -- holds the chunks and vectors
        """
        return MeetingChat(Retriever(embedder, vector_store), chat_model)

    def create_summariser() -> MeetingSummariser:
        """Return a summariser that uses the stand-in model."""
        chunker = Chunker(max_words=1000, overlap_cues=0)
        return MeetingSummariser(summary_model, chunker)

    services = Services(create_indexer, create_chat, create_summariser)
    return TestClient(create_app(tmp_path / "meetings.sqlite", services))


def upload(
        client: TestClient, content: str | bytes = SMALL_TRANSCRIPT,
        file_name: str = "Wochensitzung.vtt") -> int:
    """Upload a transcript and return the identifier of the meeting.

    Arguments:
    client -- the client to upload with
    content -- content of the file (default: a two-cue transcript)
    file_name -- name of the file (default "Wochensitzung.vtt")
    """
    response = client.post(
        "/api/meetings", files={"file": (file_name, content)})
    return response.json()["id"]


# Page

def test_page_is_served_in_german(tmp_path: Path) -> None:
    """Return the page, marked as German for screen readers."""
    client = make_client(tmp_path)

    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert '<html lang="de">' in response.text
    assert "Lokale Sitzungsnotizen" in response.text


def test_page_allows_content_from_this_application_only(
        tmp_path: Path) -> None:
    """Forbid the page to load anything from another server."""
    client = make_client(tmp_path)

    page = client.get("/").text

    assert "Content-Security-Policy" in page
    assert "default-src 'self'" in page
    assert "http://" not in page
    assert "https://" not in page


@pytest.mark.parametrize(
    ("path", "content_type"),
    [
        ("/static/app.css", "text/css"),
        ("/static/app.js", "text/javascript"),
    ],
)
def test_styles_and_script_are_served(
        tmp_path: Path, path: str, content_type: str) -> None:
    """Return the files the page needs."""
    client = make_client(tmp_path)

    response = client.get(path)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith(content_type)


# Meetings

def test_new_application_lists_no_meetings(tmp_path: Path) -> None:
    """Return an empty list before anything was uploaded."""
    client = make_client(tmp_path)

    response = client.get("/api/meetings")

    assert response.status_code == 200
    assert response.json() == []


def test_upload_imports_the_transcript(tmp_path: Path) -> None:
    """Store an uploaded transcript and describe the new meeting."""
    client = make_client(tmp_path)

    response = client.post(
        "/api/meetings",
        files={"file": ("Wochensitzung.vtt", SMALL_TRANSCRIPT)})

    meeting = response.json()
    assert response.status_code == 201
    assert meeting["title"] == "Wochensitzung"
    assert meeting["source_file"] == "Wochensitzung.vtt"
    assert meeting["segment_count"] == 2
    assert client.get("/api/meetings").json()[0]["id"] == meeting["id"]


def test_upload_sample_meeting_stores_all_segments(tmp_path: Path) -> None:
    """Import the whole sample meeting."""
    client = make_client(tmp_path)

    response = client.post(
        "/api/meetings",
        files={"file": ("kundenportal.vtt", SAMPLE_MEETING.read_bytes())})

    assert response.json()["segment_count"] == 122


def test_upload_ignores_folders_in_the_file_name(tmp_path: Path) -> None:
    """Use only the last part of a file name that contains a path."""
    client = make_client(tmp_path)

    response = client.post(
        "/api/meetings",
        files={"file": ("../../etc/Sitzung.vtt", SMALL_TRANSCRIPT)})

    assert response.status_code == 201
    assert response.json()["source_file"] == "Sitzung.vtt"


@pytest.mark.parametrize(
    ("file_name", "content", "expected_detail"),
    [
        ("notizen.docx", SMALL_TRANSCRIPT, "not supported"),
        ("leer.vtt", "", "empty"),
        ("still.vtt", "WEBVTT\n", "no speech"),
        ("kaputt.vtt", "WEBVTT\n\n00:00:01.000 --> x\nText.\n", "Cue 1"),
    ],
)
def test_upload_of_unusable_file_is_refused_with_reason(
        tmp_path: Path, file_name: str, content: str,
        expected_detail: str) -> None:
    """Answer with status 400 and say what is wrong with the file."""
    client = make_client(tmp_path)

    response = client.post(
        "/api/meetings", files={"file": (file_name, content)})

    assert response.status_code == 400
    assert expected_detail in response.json()["detail"]
    assert client.get("/api/meetings").json() == []


def test_upload_of_too_large_file_is_refused(tmp_path: Path) -> None:
    """Answer with status 413 for a file above the size limit."""
    client = make_client(tmp_path)
    content = b"x" * (MAX_UPLOAD_BYTES + 1)

    response = client.post(
        "/api/meetings", files={"file": ("gross.vtt", content)})

    assert response.status_code == 413
    assert client.get("/api/meetings").json() == []


def test_upload_reports_unavailable_embedding_model(tmp_path: Path) -> None:
    """Answer with status 503, but keep the imported meeting."""
    client = make_client(tmp_path, embedder=FakeEmbedder(failing=True))

    response = client.post(
        "/api/meetings",
        files={"file": ("Wochensitzung.vtt", SMALL_TRANSCRIPT)})

    assert response.status_code == 503
    assert len(client.get("/api/meetings").json()) == 1


# Transcript

def test_segments_of_a_meeting_are_returned_in_order(tmp_path: Path) -> None:
    """Return the transcript with speaker, time and text."""
    client = make_client(tmp_path)
    meeting_id = upload(client)

    response = client.get(f"/api/meetings/{meeting_id}/segments")

    assert response.json() == [
        {"cue": 1, "speaker": "Petra Hofstetter", "start": "00:00:01",
         "text": "Go-live ist neu am 9. Februar."},
        {"cue": 2, "speaker": "Sandra Keller", "start": "00:00:05",
         "text": "Ist notiert."},
    ]


# Questions

def test_question_is_answered_with_its_source(tmp_path: Path) -> None:
    """Return the answer with the cited and the consulted passages."""
    client = make_client(tmp_path)
    meeting_id = upload(client)

    response = client.post(
        f"/api/meetings/{meeting_id}/questions",
        json={"question": "Wann ist der Go-live?"})

    answer = response.json()
    assert response.status_code == 200
    assert answer["text"] == "Am 9. Februar."
    assert answer["found"] is True
    assert answer["sources_confirmed"] is True
    assert answer["citations"] == [
        {
            "number": 1,
            "first_cue": 1,
            "last_cue": 2,
            "start": "00:00:01",
            "end": "00:00:07",
            "text": (
                "Petra Hofstetter: Go-live ist neu am 9. Februar.\n"
                "Sandra Keller: Ist notiert."),
        }
    ]
    assert answer["consulted"] == answer["citations"]


def test_question_after_failed_indexing_is_still_answered(
        tmp_path: Path) -> None:
    """Prepare the meeting when asked, if the upload could not."""
    database = tmp_path / "meetings.sqlite"
    failing = make_client(tmp_path, embedder=FakeEmbedder(failing=True))
    failing.post(
        "/api/meetings",
        files={"file": ("Wochensitzung.vtt", SMALL_TRANSCRIPT)})
    working = make_client(tmp_path)
    meeting_id = working.get("/api/meetings").json()[0]["id"]

    response = working.post(
        f"/api/meetings/{meeting_id}/questions",
        json={"question": "Wann ist der Go-live?"})

    assert database.exists()
    assert response.json()["found"] is True


@pytest.mark.parametrize("question", ["", "   ", "\n"])
def test_blank_question_is_refused(tmp_path: Path, question: str) -> None:
    """Answer with status 400 for a question without text."""
    client = make_client(tmp_path)
    meeting_id = upload(client)

    response = client.post(
        f"/api/meetings/{meeting_id}/questions", json={"question": question})

    assert response.status_code == 400
    assert "blank" in response.json()["detail"]


def test_question_reports_unavailable_language_model(tmp_path: Path) -> None:
    """Answer with status 503 when the model cannot answer."""
    client = make_client(
        tmp_path, chat_model=FakeLanguageModel(failing=True))
    meeting_id = upload(client)

    response = client.post(
        f"/api/meetings/{meeting_id}/questions",
        json={"question": "Wann ist der Go-live?"})

    assert response.status_code == 503


# Summary

def test_summary_state_is_none_before_it_was_started(tmp_path: Path) -> None:
    """Report that no summary exists for a new meeting."""
    client = make_client(tmp_path)
    meeting_id = upload(client)

    response = client.get(f"/api/meetings/{meeting_id}/summary")

    assert response.json() == {
        "status": "none", "summary": None, "error": None}


def test_summary_is_written_in_the_background(tmp_path: Path) -> None:
    """Accept the request at once and deliver the summary later."""
    client = make_client(tmp_path)
    meeting_id = upload(client)

    started = client.post(f"/api/meetings/{meeting_id}/summary")
    client.app.state.summary_jobs.wait(meeting_id)
    finished = client.get(f"/api/meetings/{meeting_id}/summary").json()

    source = {
        "first_cue": 1, "last_cue": 2, "start": "00:00:01",
        "end": "00:00:07",
        "text": (
            "Petra Hofstetter: Go-live ist neu am 9. Februar.\n"
            "Sandra Keller: Ist notiert."),
    }
    assert started.status_code == 202
    assert finished["status"] == "done"
    assert finished["error"] is None
    assert finished["summary"] == {
        "text": "Der Go-live-Termin wurde festgelegt.",
        "decisions": [
            {"text": "Go-live am 9. Februar.", "sources": [source]}],
        "action_items": [
            {"owner": "Sandra Keller", "task": "Protokoll führen",
             "due": None, "sources": [source]}],
        "sections": [
            {**source, "summary": "Der Go-live-Termin wurde festgelegt."}],
    }


def test_failed_summary_reports_the_reason(tmp_path: Path) -> None:
    """Record the failure when the model cannot summarise."""
    client = make_client(
        tmp_path, summary_model=FakeLanguageModel(failing=True))
    meeting_id = upload(client)

    client.post(f"/api/meetings/{meeting_id}/summary")
    client.app.state.summary_jobs.wait(meeting_id)
    state = client.get(f"/api/meetings/{meeting_id}/summary").json()

    assert state["status"] == "failed"
    assert state["summary"] is None
    assert "no reply" in state["error"]


# Unknown meeting

@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/meetings/99/segments"),
        ("POST", "/api/meetings/99/questions"),
        ("POST", "/api/meetings/99/summary"),
        ("GET", "/api/meetings/99/summary"),
    ],
)
def test_unknown_meeting_is_reported_as_not_found(
        tmp_path: Path, method: str, path: str) -> None:
    """Answer with status 404 for a meeting that does not exist."""
    client = make_client(tmp_path)

    response = client.request(method, path, json={"question": "Frage?"})

    assert response.status_code == 404
    assert "99" in response.json()["detail"]
