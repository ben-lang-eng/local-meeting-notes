"""Tests for BackgroundJobs."""

import threading

from meeting_notes.meeting_summary import MeetingSummary
from meeting_notes.background_jobs import BackgroundJobs, Job

SUMMARY = MeetingSummary("Überblick.", (), (), ())


def test_job_of_unknown_meeting_is_none() -> None:
    """Return None for a meeting whose summary was never started."""
    jobs = BackgroundJobs()

    assert jobs.get(1) is None


def test_wait_for_unknown_meeting_returns_at_once() -> None:
    """Do not block when no summary was started."""
    jobs = BackgroundJobs()

    jobs.wait(1)

    assert jobs.get(1) is None


def test_finished_job_holds_the_summary() -> None:
    """Record the summary once the work has ended."""
    jobs = BackgroundJobs()

    started = jobs.start(1, lambda: SUMMARY)
    jobs.wait(1)

    assert started is True
    assert jobs.get(1) == Job("done", result=SUMMARY)


def test_failed_job_holds_the_reason() -> None:
    """Record the error message when the work raises an exception."""
    jobs = BackgroundJobs()

    def fail() -> MeetingSummary:
        """Raise the error a failing model would raise."""
        raise RuntimeError("Das Modell antwortet nicht.")

    jobs.start(1, fail)
    jobs.wait(1)

    assert jobs.get(1) == Job(
        "failed", error="Das Modell antwortet nicht.")


def test_job_is_running_until_the_work_ends() -> None:
    """Report "running" while the work has not finished."""
    jobs = BackgroundJobs()
    release = threading.Event()

    def work() -> MeetingSummary:
        """Wait until the test allows the work to end."""
        release.wait(timeout=5.0)
        return SUMMARY

    jobs.start(1, work)
    status_while_working = jobs.get(1).status
    release.set()
    jobs.wait(1)

    assert status_while_working == "running"
    assert jobs.get(1).status == "done"


def test_second_start_while_running_is_refused() -> None:
    """Keep the running summary and start no second one."""
    jobs = BackgroundJobs()
    release = threading.Event()
    calls = []

    def work() -> MeetingSummary:
        """Count the call and wait until the test allows the end."""
        calls.append(1)
        release.wait(timeout=5.0)
        return SUMMARY

    first = jobs.start(1, work)
    second = jobs.start(1, work)
    release.set()
    jobs.wait(1)

    assert (first, second) == (True, False)
    assert len(calls) == 1


def test_finished_job_can_be_started_again() -> None:
    """Replace an earlier result when the summary is started anew."""
    jobs = BackgroundJobs()
    jobs.start(1, lambda: SUMMARY)
    jobs.wait(1)
    newer = MeetingSummary("Neuer Überblick.", (), (), ())

    restarted = jobs.start(1, lambda: newer)
    jobs.wait(1)

    assert restarted is True
    assert jobs.get(1).result == newer


def test_jobs_of_different_meetings_are_kept_apart() -> None:
    """Record each meeting's summary under its own identifier."""
    jobs = BackgroundJobs()
    other = MeetingSummary("Andere Sitzung.", (), (), ())

    jobs.start(1, lambda: SUMMARY)
    jobs.start(2, lambda: other)
    jobs.wait(1)
    jobs.wait(2)

    assert jobs.get(1).result == SUMMARY
    assert jobs.get(2).result == other
