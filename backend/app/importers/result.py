"""Shared import result and error types."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..document import SheetDocument


class ImportError(Exception):
    """A user-facing import failure."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass
class ImportResult:
    format: str
    format_label: str
    document: SheetDocument
    content: str
    warnings: list[str] = field(default_factory=list)
    tracks: list[str] = field(default_factory=list)
    track_name: str | None = None
    source_filename: str = ""
    dropped: list[str] = field(default_factory=list)
