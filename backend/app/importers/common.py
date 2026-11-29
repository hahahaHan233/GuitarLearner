"""Helpers shared by format importers."""

from __future__ import annotations

from ..document import (
    Measure,
    SheetDocument,
    StaffSystem,
    diagrams_for_names,
    document_is_empty,
    sync_header,
)
from ..ascii_export import export_ascii


def pack_systems(measures: list[Measure], default_sig: list[int] | None = None) -> list[StaffSystem]:
    if not measures:
        return []
    default = default_sig or [4, 4]
    systems: list[StaffSystem] = []
    # StaffSystem has a single time signature, so a mid-piece change starts a new system.
    # We don't store per-measure signatures on Measure, so callers should already split
    # or we just pack 4 at a time with the provided default.
    bucket: list[Measure] = []
    for measure in measures:
        bucket.append(measure)
        if len(bucket) == 4:
            systems.append(StaffSystem(time_signature=list(default), measures=bucket))
            bucket = []
    if bucket:
        systems.append(StaffSystem(time_signature=list(default), measures=bucket))
    if systems and systems[-1].measures:
        last = systems[-1].measures[-1]
        if last.end_bar == "single":
            last.end_bar = "final"
    return systems


def pack_systems_with_signatures(groups: list[tuple[list[int], list[Measure]]]) -> list[StaffSystem]:
    """groups is a sequence of (time_signature, measures) already split on time changes."""
    systems: list[StaffSystem] = []
    for signature, measures in groups:
        for i in range(0, len(measures), 4):
            chunk = measures[i : i + 4]
            systems.append(StaffSystem(time_signature=list(signature), measures=chunk))
    if systems and systems[-1].measures:
        last = systems[-1].measures[-1]
        if last.end_bar == "single":
            last.end_bar = "final"
    return systems


def finalize_document(document: SheetDocument, *, attach_diagrams: bool = True) -> SheetDocument:
    if attach_diagrams and not document.diagrams:
        names: list[str] = []
        for system in document.systems:
            for measure in system.measures:
                for anno in measure.chords:
                    names.append(anno.name)
        for section in document.lyric_sections:
            for line in section.lines:
                for segment in line.segments:
                    if segment.chord:
                        names.append(segment.chord)
        document.diagrams = diagrams_for_names(names)
    if document_is_empty(document):
        return document
    return document


def ascii_for(document: SheetDocument) -> str:
    text = export_ascii(document)
    return text if text.strip() else ""


def apply_overrides(
    document: SheetDocument,
    *,
    title: str = "",
    artist: str = "",
    key: str = "",
    play: str = "",
    capo: int | None = None,
    tuning: str = "",
    credit: str = "",
) -> SheetDocument:
    header = document.header
    sync_header(
        document,
        title=title or header.title,
        artist=artist or header.artist,
        key=key or header.key,
        play=play or header.play or key or header.key,
        capo=header.capo if capo is None else capo,
        tuning=tuning or header.tuning or "E A D G B E",
        credit=credit or header.credit,
    )
    return document


def midi_note_name(midi: int) -> str:
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    return names[int(midi) % 12]


def filename_stem(name: str) -> str:
    if not name:
        return ""
    stem = name.rsplit("/", 1)[-1]
    if "." in stem:
        stem = stem.rsplit(".", 1)[0]
    return stem
