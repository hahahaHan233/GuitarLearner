"""Structured guitar-sheet document: header, diagrams, measures, lyrics."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

# Frets run from string 1 (high e) to string 6 (low E).
# A fret value is a non-negative int, or "x" for a muted string.


class FingerNote(BaseModel):
    string: int = Field(..., ge=1, le=6)
    fret: int = Field(..., ge=0, le=24)
    technique: str | None = Field(default=None, max_length=8)


class TabEvent(BaseModel):
    beat: float = Field(..., ge=0)
    duration: float = Field(..., gt=0, le=16)
    notes: list[FingerNote] = Field(default_factory=list)


class ChordAnno(BaseModel):
    beat: float = Field(default=0, ge=0)
    name: str = Field(..., min_length=1, max_length=24)


class Measure(BaseModel):
    number: int = Field(..., ge=1)
    events: list[TabEvent] = Field(default_factory=list)
    chords: list[ChordAnno] = Field(default_factory=list)
    end_bar: Literal["single", "double", "final"] = "single"


class StaffSystem(BaseModel):
    time_signature: list[int] = Field(default_factory=lambda: [4, 4])
    measures: list[Measure] = Field(default_factory=list)

    @field_validator("time_signature")
    @classmethod
    def _check_time_sig(cls, value: list[int]) -> list[int]:
        if len(value) != 2 or value[0] < 1 or value[1] not in {1, 2, 4, 8, 16}:
            raise ValueError("time_signature must be [beats, unit] such as [4, 4]")
        return value


class ChordDiagram(BaseModel):
    name: str = Field(..., min_length=1, max_length=24)
    base_fret: int = Field(default=1, ge=1, le=20)
    frets: list[int | str]
    fingers: list[int | None] | None = None

    @field_validator("frets")
    @classmethod
    def _check_frets(cls, value: list[int | str]) -> list[int | str]:
        if len(value) != 6:
            raise ValueError("frets must have 6 entries, string 1 (high e) to string 6 (low E)")
        cleaned: list[int | str] = []
        for item in value:
            if item in ("x", "X", -1, "-1"):
                cleaned.append("x")
            elif item is None:
                cleaned.append("x")
            else:
                cleaned.append(int(item))
        return cleaned

    @field_validator("fingers")
    @classmethod
    def _check_fingers(cls, value: list[int | None] | None) -> list[int | None] | None:
        if value is None:
            return None
        if len(value) != 6:
            raise ValueError("fingers must have 6 entries or be omitted")
        return value


class LyricSegment(BaseModel):
    chord: str = ""
    text: str = ""


class LyricLine(BaseModel):
    segments: list[LyricSegment] = Field(default_factory=list)
    repeat: int | None = Field(default=None, ge=2, le=16)
    mark: str | None = Field(default=None, max_length=8)


class LyricSection(BaseModel):
    label: str = Field(..., min_length=1, max_length=80)
    mark: str | None = Field(default=None, max_length=8)
    lines: list[LyricLine] = Field(default_factory=list)


class SheetHeader(BaseModel):
    title: str = ""
    artist: str = ""
    key: str = ""
    play: str = ""
    capo: int = Field(default=0, ge=0, le=12)
    tuning: str = "E A D G B E"
    credit: str = ""


class SheetDocument(BaseModel):
    version: int = 1
    header: SheetHeader = Field(default_factory=SheetHeader)
    diagrams: list[ChordDiagram] = Field(default_factory=list)
    systems: list[StaffSystem] = Field(default_factory=list)
    lyric_sections: list[LyricSection] = Field(default_factory=list)

    @model_validator(mode="after")
    def _version(self) -> SheetDocument:
        if self.version < 1:
            self.version = 1
        return self


def document_from_unknown(value: Any) -> SheetDocument:
    if value is None or value == "" or value == {}:
        return SheetDocument()
    if isinstance(value, SheetDocument):
        return value
    if isinstance(value, str):
        import json

        raw = value.strip()
        if not raw or raw == "{}":
            return SheetDocument()
        return SheetDocument.model_validate(json.loads(raw))
    return SheetDocument.model_validate(value)


def document_to_json(document: SheetDocument) -> str:
    import json

    return json.dumps(document.model_dump(mode="json"), ensure_ascii=False)


def document_is_empty(document: SheetDocument | None) -> bool:
    if document is None:
        return True
    return not document.systems and not document.diagrams and not document.lyric_sections


def sync_header(
    document: SheetDocument,
    *,
    title: str,
    artist: str,
    key: str,
    play: str,
    capo: int,
    tuning: str,
    credit: str | None = None,
) -> SheetDocument:
    document.header.title = title
    document.header.artist = artist
    document.header.key = key
    document.header.play = play or key
    document.header.capo = capo
    document.header.tuning = tuning
    if credit is not None:
        document.header.credit = credit
    return document


# Open-position shapes used to attach diagrams when ASCII chord names are known.
# Frets: string 1 (high e) → string 6 (low E).
DIAGRAM_LIBRARY: dict[str, dict] = {
    "Am": {"base_fret": 1, "frets": [0, 1, 2, 2, 0, "x"], "fingers": [0, 1, 3, 2, 0, None]},
    "Am/G#": {"base_fret": 5, "frets": [5, 5, 5, 6, "x", "x"], "fingers": [1, 1, 1, 2, None, None]},
    "Am/G": {"base_fret": 1, "frets": [0, 1, 2, 2, 0, 3], "fingers": [0, 1, 3, 2, 0, 4]},
    "Am/F#": {"base_fret": 1, "frets": [0, 1, 2, 2, 0, 2], "fingers": [0, 1, 3, 2, 0, 2]},
    "Am/Gb": {"base_fret": 1, "frets": [0, 1, 2, 2, 0, 2], "fingers": [0, 1, 3, 2, 0, 2]},
    "Am/F": {"base_fret": 1, "frets": [0, 1, 2, 2, 0, 1], "fingers": [0, 1, 3, 2, 0, 1]},
    "A": {"base_fret": 1, "frets": [0, 2, 2, 2, 0, "x"], "fingers": [0, 3, 2, 1, 0, None]},
    "A7": {"base_fret": 1, "frets": [0, 2, 0, 2, 0, "x"], "fingers": [0, 2, 0, 1, 0, None]},
    "C": {"base_fret": 1, "frets": [0, 1, 0, 2, 3, "x"], "fingers": [0, 1, 0, 2, 3, None]},
    "Cmaj7": {"base_fret": 1, "frets": [0, 0, 0, 2, 3, "x"], "fingers": [0, 0, 0, 2, 3, None]},
    "D": {"base_fret": 1, "frets": [2, 3, 2, 0, "x", "x"], "fingers": [2, 3, 1, 0, None, None]},
    "D7": {"base_fret": 1, "frets": [2, 1, 2, 0, "x", "x"], "fingers": [3, 1, 2, 0, None, None]},
    "E": {"base_fret": 1, "frets": [0, 0, 1, 2, 2, 0], "fingers": [0, 0, 1, 3, 2, 0]},
    "E/B": {"base_fret": 1, "frets": [0, 0, 1, 2, 2, "x"], "fingers": [0, 0, 1, 3, 2, None]},
    "E7": {"base_fret": 1, "frets": [0, 0, 1, 0, 2, 0], "fingers": [0, 0, 1, 0, 2, 0]},
    "Em": {"base_fret": 1, "frets": [0, 0, 0, 2, 2, 0], "fingers": [0, 0, 0, 3, 2, 0]},
    "F": {"base_fret": 1, "frets": [1, 1, 2, 3, 3, 1], "fingers": [1, 1, 2, 4, 3, 1]},
    "Fmaj7": {"base_fret": 1, "frets": [0, 1, 2, 3, "x", "x"], "fingers": [0, 1, 2, 3, None, None]},
    "G": {"base_fret": 1, "frets": [3, 0, 0, 0, 2, 3], "fingers": [4, 0, 0, 0, 2, 3]},
    "G6": {"base_fret": 1, "frets": [0, 0, 0, 0, 2, 3], "fingers": [0, 0, 0, 0, 2, 3]},
    "G7": {"base_fret": 1, "frets": [1, 0, 0, 0, 2, 3], "fingers": [1, 0, 0, 0, 2, 3]},
    "G/B": {"base_fret": 1, "frets": [3, 0, 0, 0, 2, "x"], "fingers": [4, 0, 0, 0, 2, None]},
}


def diagrams_for_names(names: list[str]) -> list[ChordDiagram]:
    seen: set[str] = set()
    diagrams: list[ChordDiagram] = []
    for raw in names:
        name = raw.strip()
        if not name or name in seen:
            continue
        seen.add(name)
        spec = DIAGRAM_LIBRARY.get(name) or DIAGRAM_LIBRARY.get(name.replace("♯", "#"))
        if not spec:
            continue
        diagrams.append(ChordDiagram(name=name, **spec))
    return diagrams
