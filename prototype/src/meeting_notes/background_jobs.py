"""Running long work in the background.

A summary or a transcription takes minutes on a processor, which is
too long for a web request. Such work is therefore started in a
thread, and its state can be asked for at any time.

Exports:
Job -- the state of one piece of background work
BackgroundJobs -- starts background work and keeps its states
"""

import threading
from collections.abc import Callable, Hashable
from dataclasses import dataclass

RUNNING = "running"
DONE = "done"
FAILED = "failed"


@dataclass(frozen=True)
class Job:
    """The state of one piece of background work.

    Attributes:
    status -- "running", "done" or "failed"
    result -- what the work returned, once the status is "done"
    error -- what went wrong, once the status is "failed"
    """

    status: str
    result: object | None = None
    error: str | None = None


class BackgroundJobs:
    """Starts work in the background and keeps the state of each job.

    Each job has a key chosen by the caller, such as the identifier of
    a meeting. The states are kept in memory only. They are lost when
    the program stops, which is acceptable for the prototype.

    Public methods:
    start -- begin a job
    get -- return the state of a job
    wait -- block until a job has ended
    """

    def __init__(self) -> None:
        """Start with no jobs."""
        self._lock = threading.Lock()
        self._jobs: dict[Hashable, Job] = {}
        self._threads: dict[Hashable, threading.Thread] = {}

    def start(self, key: Hashable, work: Callable[[], object]) -> bool:
        """Begin a job in the background.

        Arguments:
        key -- name of the job, such as the identifier of a meeting
        work -- function that does the work and returns its result

        Return False, and start nothing, if a job with this key is
        already running. An earlier finished or failed job with the
        key is replaced.
        """
        with self._lock:
            current = self._jobs.get(key)
            if current is not None and current.status == RUNNING:
                return False
            self._jobs[key] = Job(RUNNING)
            thread = threading.Thread(
                target=self._run, args=(key, work), daemon=True)
            self._threads[key] = thread
        thread.start()
        return True

    def get(self, key: Hashable) -> Job | None:
        """Return the state of a job.

        Arguments:
        key -- name of the job

        Return None if no job with this key was ever started.
        """
        with self._lock:
            return self._jobs.get(key)

    def wait(self, key: Hashable, timeout_seconds: float = 30.0) -> None:
        """Block until a job has ended.

        Arguments:
        key -- name of the job
        timeout_seconds -- longest time to wait (default 30)

        Return at once if no job with this key was started.
        """
        with self._lock:
            thread = self._threads.get(key)
        if thread is not None:
            thread.join(timeout_seconds)

    def _run(self, key: Hashable, work: Callable[[], object]) -> None:
        """Do the work of a job and record how it ended.

        Arguments:
        key -- name of the job
        work -- function that does the work and returns its result
        """
        # Any failure must end up in the job state. An exception that
        # escaped here would leave the job "running" for ever.
        try:
            job = Job(DONE, result=work())
        except Exception as error:
            job = Job(FAILED, error=str(error))
        with self._lock:
            self._jobs[key] = job
