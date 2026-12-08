"""Running summaries in the background.

A summary takes minutes on a processor, which is too long for a web
request. It is therefore started in a thread, and its state can be
asked for at any time.

Exports:
SummaryJob -- the state of the summary of one meeting
SummaryJobs -- starts summaries and keeps their states
"""

import threading
from collections.abc import Callable
from dataclasses import dataclass

from meeting_notes.meeting_summary import MeetingSummary

RUNNING = "running"
DONE = "done"
FAILED = "failed"


@dataclass(frozen=True)
class SummaryJob:
    """The state of the summary of one meeting.

    Attributes:
    status -- "running", "done" or "failed"
    summary -- the summary, once the status is "done"
    error -- what went wrong, once the status is "failed"
    """

    status: str
    summary: MeetingSummary | None = None
    error: str | None = None


class SummaryJobs:
    """Starts summaries in the background and keeps their states.

    The states are kept in memory only. They are lost when the program
    stops, which is acceptable for the prototype.

    Public methods:
    start -- begin the summary of a meeting
    get -- return the state of the summary of a meeting
    wait -- block until the summary of a meeting has ended
    """

    def __init__(self) -> None:
        """Start with no summaries."""
        self._lock = threading.Lock()
        self._jobs: dict[int, SummaryJob] = {}
        self._threads: dict[int, threading.Thread] = {}

    def start(
            self, meeting_id: int,
            summarise: Callable[[], MeetingSummary]) -> bool:
        """Begin the summary of a meeting in the background.

        Arguments:
        meeting_id -- identifier of the meeting
        summarise -- function that returns the summary when called

        Return False, and start nothing, if a summary of the meeting
        is already running. An earlier finished or failed summary is
        replaced.
        """
        with self._lock:
            current = self._jobs.get(meeting_id)
            if current is not None and current.status == RUNNING:
                return False
            self._jobs[meeting_id] = SummaryJob(RUNNING)
            thread = threading.Thread(
                target=self._run, args=(meeting_id, summarise), daemon=True)
            self._threads[meeting_id] = thread
        thread.start()
        return True

    def get(self, meeting_id: int) -> SummaryJob | None:
        """Return the state of the summary of a meeting.

        Arguments:
        meeting_id -- identifier of the meeting

        Return None if no summary was ever started for the meeting.
        """
        with self._lock:
            return self._jobs.get(meeting_id)

    def wait(self, meeting_id: int, timeout_seconds: float = 30.0) -> None:
        """Block until the summary of a meeting has ended.

        Arguments:
        meeting_id -- identifier of the meeting
        timeout_seconds -- longest time to wait (default 30)

        Return at once if no summary was started for the meeting.
        """
        with self._lock:
            thread = self._threads.get(meeting_id)
        if thread is not None:
            thread.join(timeout_seconds)

    def _run(
            self, meeting_id: int,
            summarise: Callable[[], MeetingSummary]) -> None:
        """Write the summary and record how it ended.

        Arguments:
        meeting_id -- identifier of the meeting
        summarise -- function that returns the summary when called
        """
        # Any failure must end up in the job state. An exception that
        # escaped here would leave the job "running" for ever.
        try:
            job = SummaryJob(DONE, summary=summarise())
        except Exception as error:
            job = SummaryJob(FAILED, error=str(error))
        with self._lock:
            self._jobs[meeting_id] = job
