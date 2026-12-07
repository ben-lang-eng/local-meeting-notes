"""Storage of meetings and their segments in a SQLite database.

Exports:
MeetingNotFoundError -- raised when a meeting does not exist
TranscriptStore -- saves and reads meetings and segments
"""

import sqlite3
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from types import TracebackType
from typing import Self

from meeting_notes.meeting import Meeting
from meeting_notes.segment import Segment


class MeetingNotFoundError(LookupError):
    """Raised when a meeting identifier is not in the store."""


class TranscriptStore:
    """Saves meetings with their segments and reads them back.

    The store owns the database connection and the table layout. Other
    components work with Meeting and Segment records and never see SQL.
    It can be used in a with statement, which closes it at the end.

    Public methods:
    add_meeting -- store a meeting with its segments
    list_meetings -- return all stored meetings
    get_segments -- return the segments of one meeting
    close -- close the database
    """

    _SCHEMA = """
        CREATE TABLE IF NOT EXISTS meetings (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            source_file TEXT NOT NULL,
            imported_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS segments (
            id INTEGER PRIMARY KEY,
            meeting_id INTEGER NOT NULL
                REFERENCES meetings (id) ON DELETE CASCADE,
            cue_index INTEGER NOT NULL,
            speaker TEXT,
            start_seconds REAL NOT NULL,
            end_seconds REAL NOT NULL,
            text TEXT NOT NULL,
            UNIQUE (meeting_id, cue_index)
        );
    """

    def __init__(self, database_path: str | Path = ":memory:") -> None:
        """Open the database and create its tables if needed.

        Arguments:
        database_path -- file of the database; the default keeps the
            data in memory only, which is used in tests
        """
        self._connection = sqlite3.connect(str(database_path))
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.executescript(self._SCHEMA)

    def __enter__(self) -> Self:
        """Return the store for use in a with statement."""
        return self

    def __exit__(
            self,
            exception_type: type[BaseException] | None,
            exception: BaseException | None,
            traceback: TracebackType | None) -> None:
        """Close the database at the end of a with statement.

        Arguments:
        exception_type -- class of the exception raised in the block
        exception -- the exception raised in the block, if any
        traceback -- traceback of that exception, if any

        Exceptions from the block are not suppressed.
        """
        self.close()

    def add_meeting(
            self,
            title: str,
            source_file: str,
            segments: Sequence[Segment],
            imported_at: datetime) -> int:
        """Store a meeting with its segments and return its identifier.

        Arguments:
        title -- name shown to the user
        source_file -- name of the file the transcript came from
        segments -- the segments of the transcript
        imported_at -- when the transcript was imported

        The meeting and all its segments are stored together or not at
        all.

        Raise ValueError if two segments have the same cue index.
        """
        cue_indexes = [segment.cue_index for segment in segments]
        if len(set(cue_indexes)) != len(cue_indexes):
            raise ValueError("Two segments have the same cue index.")

        # One transaction, so that a failure leaves no partial meeting.
        with self._connection:
            cursor = self._connection.execute(
                "INSERT INTO meetings (title, source_file, imported_at)"
                " VALUES (?, ?, ?)",
                (title, source_file, imported_at.isoformat()),
            )
            meeting_id = cursor.lastrowid
            self._connection.executemany(
                "INSERT INTO segments (meeting_id, cue_index, speaker,"
                " start_seconds, end_seconds, text)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                [
                    (
                        meeting_id,
                        segment.cue_index,
                        segment.speaker,
                        segment.start_seconds,
                        segment.end_seconds,
                        segment.text,
                    )
                    for segment in segments
                ],
            )
        return meeting_id

    def list_meetings(self) -> list[Meeting]:
        """Return all stored meetings, oldest import first."""
        rows = self._connection.execute(
            "SELECT id, title, source_file, imported_at"
            " FROM meetings ORDER BY id"
        ).fetchall()
        return [
            Meeting(
                meeting_id=meeting_id,
                title=title,
                source_file=source_file,
                imported_at=datetime.fromisoformat(imported_at),
            )
            for meeting_id, title, source_file, imported_at in rows
        ]

    def get_segments(self, meeting_id: int) -> list[Segment]:
        """Return the segments of a meeting, ordered by cue index.

        Arguments:
        meeting_id -- identifier returned by add_meeting

        Raise MeetingNotFoundError if there is no such meeting.
        """
        found = self._connection.execute(
            "SELECT 1 FROM meetings WHERE id = ?", (meeting_id,)
        ).fetchone()
        if found is None:
            raise MeetingNotFoundError(
                f"There is no meeting with identifier {meeting_id}.")

        rows = self._connection.execute(
            "SELECT cue_index, speaker, start_seconds, end_seconds, text"
            " FROM segments WHERE meeting_id = ? ORDER BY cue_index",
            (meeting_id,),
        ).fetchall()
        return [
            Segment(
                cue_index=cue_index,
                speaker=speaker,
                start_seconds=start_seconds,
                end_seconds=end_seconds,
                text=text,
            )
            for cue_index, speaker, start_seconds, end_seconds, text in rows
        ]

    def close(self) -> None:
        """Close the database. The store cannot be used afterwards."""
        self._connection.close()
