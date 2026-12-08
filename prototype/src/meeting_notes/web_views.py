"""Turning the records of the application into data for the web page.

The functions here decide what the page receives and how it is named.
They contain no logic beyond that, so the records can change without
the page noticing, and the other way round.

Exports:
meeting_view -- return a meeting as data for the page
segment_view -- return a transcript segment as data for the page
answer_view -- return an answer with its sources as data for the page
summary_job_view -- return the state of a summary as data for the page
recording_job_view -- return the state of a transcription as data
"""

from meeting_notes.answer import Answer, Citation
from meeting_notes.background_jobs import Job
from meeting_notes.chunk import Chunk
from meeting_notes.meeting import Meeting
from meeting_notes.meeting_summary import MeetingSummary
from meeting_notes.segment import Segment
from meeting_notes.timecode import format_timecode


def meeting_view(meeting: Meeting) -> dict[str, object]:
    """Return a meeting as data for the page.

    Arguments:
    meeting -- the meeting to show
    """
    return {
        "id": meeting.meeting_id,
        "title": meeting.title,
        "source_file": meeting.source_file,
        "imported_at": meeting.imported_at.isoformat(),
    }


def segment_view(segment: Segment) -> dict[str, object]:
    """Return a transcript segment as data for the page.

    Arguments:
    segment -- the segment to show
    """
    return {
        "cue": segment.cue_index,
        "speaker": segment.speaker,
        "start": format_timecode(segment.start_seconds),
        "text": segment.text,
    }


def _passage_view(chunk: Chunk) -> dict[str, object]:
    """Return a passage of the transcript as data for the page.

    Arguments:
    chunk -- the passage to show
    """
    return {
        "first_cue": chunk.first_cue,
        "last_cue": chunk.last_cue,
        "start": format_timecode(chunk.start_seconds),
        "end": format_timecode(chunk.end_seconds),
        "text": chunk.text,
    }


def _citation_view(citation: Citation) -> dict[str, object]:
    """Return a cited passage with its number as data for the page.

    Arguments:
    citation -- the cited passage
    """
    return {"number": citation.passage_number, **_passage_view(citation.chunk)}


def answer_view(answer: Answer) -> dict[str, object]:
    """Return an answer with its sources as data for the page.

    Arguments:
    answer -- the answer to show
    """
    return {
        "question": answer.question,
        "text": answer.text,
        "found": answer.found,
        "sources_confirmed": answer.sources_confirmed,
        "citations": [_citation_view(c) for c in answer.citations],
        "consulted": [_citation_view(c) for c in answer.consulted],
    }


def _summary_view(summary: MeetingSummary) -> dict[str, object]:
    """Return a summary as data for the page.

    Arguments:
    summary -- the summary to show
    """
    return {
        "text": summary.text,
        "decisions": [
            {
                "text": decision.text,
                "sources": [_passage_view(s) for s in decision.sections],
            }
            for decision in summary.decisions
        ],
        "action_items": [
            {
                "owner": item.task.owner,
                "task": item.task.description,
                "due": item.task.due,
                "sources": [_passage_view(s) for s in item.sections],
            }
            for item in summary.action_items
        ],
        "sections": [
            {**_passage_view(notes.section), "summary": notes.summary}
            for notes in summary.section_notes
        ],
    }


def summary_job_view(job: Job | None) -> dict[str, object]:
    """Return the state of a summary as data for the page.

    Arguments:
    job -- the state of the summary, or None if none was started

    The status is "none", "running", "done" or "failed".
    """
    if job is None:
        return {"status": "none", "summary": None, "error": None}
    return {
        "status": job.status,
        "summary": (
            _summary_view(job.result) if job.result is not None else None),
        "error": job.error,
    }


def recording_job_view(job_id: int, job: Job) -> dict[str, object]:
    """Return the state of a transcription as data for the page.

    Arguments:
    job_id -- number of the transcription
    job -- the state of the transcription

    The status is "running", "done" or "failed". The meeting is given
    once the status is "done".
    """
    return {
        "id": job_id,
        "status": job.status,
        "meeting": (
            meeting_view(job.result) if job.result is not None else None),
        "error": job.error,
    }
