"""The Meeting record for one imported transcript.

Exports:
Meeting -- immutable record describing a stored meeting
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Meeting:
    """One meeting whose transcript has been stored.

    Attributes:
    meeting_id -- identifier given by the store
    title -- name shown to the user
    source_file -- name of the file the transcript came from
    imported_at -- when the transcript was stored
    """

    meeting_id: int
    title: str
    source_file: str
    imported_at: datetime
