"""Parse ASCII guitar tab text into a structured SheetDocument."""

from __future__ import annotations

import re
from collections.abc import Iterable

from .document import (
    ChordAnno,
    FingerNote,
    Measure,
    SheetDocument,
    SheetHeader,
    StaffSystem,
    TabEvent,
    diagrams_for_names,
    sync_header,
)

_STRING_LABEL = re.compile(r"^\s*([eEBGDA]|[1-6])\s*[|:].*$")
_LABEL_TO_STRING = {
    "e": 1,
    "B": 2,
    "G": 3,
    "D": 4,
    "A": 5,
    "E": 6,
    "1": 1,
    "2": 2,
    "3": 3,
    "4": 4,
    "5": 5,
    "6": 6,
}
_CHORD_TOKEN = re.compile(
    r"[A-G](?:#|b|♯|♭)?(?:maj7|maj|min7|min|m7|m|sus4|sus2|sus|dim7|dim|aug|add9|7|6|9|11|13)?"
    r"(?:/[A-G](?:#|b|♯|♭)?)?"
)


def parse_ascii(
    text: str,
    *,
    title: str = "",
    artist: str = "",
    key: str = "",
    play: str = "",
    capo: int = 0,
    tuning: str = "E A D G B E",
    credit: str = "",
) -> SheetDocument:
    document = SheetDocument()
    sync_header(
        document,
        title=title,
        artist=artist,
        key=key,
        play=play or key,
        capo=capo,
        tuning=tuning,
        credit=credit,
    )
    blocks = _extract_staff_blocks(text.splitlines())
    systems: list[StaffSystem] = []
    chord_names: list[str] = []
    measure_no = 1
    for block in blocks:
        system, measure_no, names = _block_to_system(block, measure_no)
        if system.measures:
            systems.append(system)
            chord_names.extend(names)
    if systems and systems[-1].measures:
        last = systems[-1].measures[-1]
        if last.end_bar == "single":
            last.end_bar = "final"
    document.systems = systems
    document.diagrams = diagrams_for_names(chord_names)
    return document


def _is_staff_line(line: str) -> bool:
    return bool(_STRING_LABEL.match(line))


def _extract_staff_blocks(lines: list[str]) -> list[dict]:
    blocks: list[dict] = []
    i = 0
    while i < len(lines):
        if not _is_staff_line(lines[i]):
            i += 1
            continue
        start = i
        staff: list[str] = []
        while i < len(lines) and _is_staff_line(lines[i]) and len(staff) < 6:
            staff.append(lines[i])
            i += 1
        if len(staff) != 6:
            continue
        chord_line = lines[start - 1] if start > 0 and not _is_staff_line(lines[start - 1]) else ""
        blocks.append({"chord_line": chord_line, "staff": staff})
    return blocks


def _split_label_and_body(line: str) -> tuple[str, str]:
    pipe = line.find("|")
    if pipe < 0:
        colon = line.find(":")
        if colon >= 0:
            return line[:colon].strip(), line[colon + 1 :]
        return "", line
    return line[:pipe].strip(), line[pipe:]


def _string_number(label: str, index_in_block: int, high_first: bool) -> int:
    letter = label.strip()[:1]
    if letter in ("e",) or (letter == "E" and (index_in_block == 0 and high_first or index_in_block == 5 and not high_first)):
        if letter == "e":
            return 1
    key = label.strip()[:1]
    # Prefer block order for E/e ambiguity; use first-line heuristic.
    if key in _LABEL_TO_STRING and key not in {"E", "e"}:
        return _LABEL_TO_STRING[key]
    if high_first:
        return index_in_block + 1
    return 6 - index_in_block


def _bodies_and_map(staff: list[str]) -> tuple[list[str], list[int], int]:
    labels: list[str] = []
    bodies: list[str] = []
    prefix_len = 0
    for line in staff:
        label, body = _split_label_and_body(line)
        labels.append(label)
        bodies.append(body)
        prefix_len = max(prefix_len, len(line) - len(body))
    first = labels[0][:1]
    high_first = first in {"e", "1"} or (first in {"E", "e"} and first == "e")
    if first == "E" and labels[-1][:1] in {"e", "E"}:
        # Low-E-first blocks usually start with E and end with e.
        high_first = labels[-1][:1] == "e" and first == "E"
        if labels[-1][:1] == "e":
            high_first = False
        elif first == "e":
            high_first = True
    if first == "e":
        high_first = True
    string_of_row = [_string_number(labels[i], i, high_first) for i in range(6)]
    # If duplicates, fall back to visual order.
    if len(set(string_of_row)) != 6:
        string_of_row = list(range(1, 7) if high_first else range(6, 0, -1))
    return bodies, string_of_row, prefix_len


def _measure_segments(bodies: list[str]) -> tuple[list[list[str]], list[str]]:
    """Split each string body into bar segments and the bar-ending markers after each."""
    # Keep the leading '|' as a delimiter only. Bodies typically start with '|'.
    split_rows: list[list[str]] = []
    for body in bodies:
        text = body
        if text.startswith("|"):
            text = text[1:]
        # Split on '|' but keep trailing-bar style by recording empty last if it ends with '|'
        parts = text.split("|")
        # A final empty part (from a trailing |) is just the closer, drop it for content,
        # but a row of '||' produces a trailing empty plus an empty mid — handle below.
        if parts and parts[-1] == "":
            parts = parts[:-1]
        split_rows.append(parts)

    count = max((len(row) for row in split_rows), default=0)
    if count == 0:
        return [], []

    measures: list[list[str]] = []
    endings: list[str] = []
    for idx in range(count):
        segs: list[str] = []
        for row in split_rows:
            segs.append(row[idx] if idx < len(row) else "")
        measures.append(segs)
        # Detect a double/final bar if the original body had '||' after this segment.
        endings.append("single")

    # If the raw body ends with '||' or '||\n', mark the last measure.
    if any(body.rstrip().endswith("||") or "||" in body[-3:] for body in bodies):
        if endings:
            endings[-1] = "double"
    return measures, endings


def _parse_events_in_bar(segments: list[str], string_of_row: list[int], beats_per_bar: int) -> list[TabEvent]:
    width = max((len(seg) for seg in segments), default=0)
    if width == 0:
        return []
    padded = [seg.ljust(width, "-") for seg in segments]

    used = [False] * width
    columns: list[int] = []
    notes_at: dict[int, list[FingerNote]] = {}
    for col in range(width):
        if used[col]:
            continue
        found: list[FingerNote] = []
        for row, string_no in enumerate(string_of_row):
            ch = padded[row][col]
            if ch.isdigit():
                fret_str = ch
                if col + 1 < width and padded[row][col + 1].isdigit():
                    fret_str += padded[row][col + 1]
                    used[col + 1] = True
                technique = None
                trail = col + len(fret_str)
                if trail < width and padded[row][trail] in {"h", "p", "s", "b", "/", "\\", "r"}:
                    technique = padded[row][trail]
                found.append(FingerNote(string=string_no, fret=int(fret_str), technique=technique))
        if found:
            used[col] = True
            columns.append(col)
            notes_at[col] = found

    if not columns:
        return []

    # Use the span from 0 to width as the bar. Snap to a 16th grid (beats/4).
    unit = beats_per_bar / max(width, 1)

    def snap(beat: float) -> float:
        grid = beats_per_bar * 4  # 16ths in 4/4
        step = beats_per_bar / grid
        return round(beat / step) * step

    events: list[TabEvent] = []
    for i, col in enumerate(columns):
        start = snap(col * unit)
        if i + 1 < len(columns):
            end = snap(columns[i + 1] * unit)
        else:
            end = float(beats_per_bar)
        duration = max(0.25, end - start)
        # Clamp so the event stays inside the bar.
        if start >= beats_per_bar:
            start = max(0.0, beats_per_bar - duration)
        if start + duration > beats_per_bar + 1e-6:
            duration = max(0.25, beats_per_bar - start)
        events.append(TabEvent(beat=round(start, 4), duration=round(duration, 4), notes=notes_at[col]))
    return events


def _chords_for_measure(
    chord_line: str,
    prefix_len: int,
    measure_index: int,
    measure_start_col: int,
    measure_width: int,
    beats_per_bar: int,
) -> list[ChordAnno]:
    if not chord_line.strip():
        return []
    # Map character positions in the chord line onto the staff body.
    # Staff body starts at prefix_len in the original staff line; the chord line is
    # typically aligned with the full staff line (including the 'e |' prefix).
    start = prefix_len + measure_start_col
    end = start + measure_width
    window = chord_line[start:end] if start < len(chord_line) else ""
    # Also try a looser alignment: if the chord line has no leading label, it may
    # already sit over the bodies. Fall back to splitting tokens evenly.
    chords: list[ChordAnno] = []
    for match in _CHORD_TOKEN.finditer(window):
        beat = (match.start() / max(measure_width, 1)) * beats_per_bar
        step = 0.5
        beat = round(beat / step) * step
        chords.append(ChordAnno(beat=round(beat, 4), name=match.group(0)))
    if chords:
        return chords

    # Fallback: take the nth chord token(s) from the whole line when each
    # measure corresponds to one token written above a bar.
    tokens = _CHORD_TOKEN.findall(chord_line)
    if tokens and measure_index < len(tokens):
        return [ChordAnno(beat=0, name=tokens[measure_index])]
    return []


def _all_names(annos: Iterable[list[ChordAnno]]) -> list[str]:
    names: list[str] = []
    for group in annos:
        for item in group:
            names.append(item.name)
    return names


def _block_to_system(block: dict, start_number: int) -> tuple[StaffSystem, int, list[str]]:
    bodies, string_of_row, prefix_len = _bodies_and_map(block["staff"])
    segments, endings = _measure_segments(bodies)
    beats = 4
    measures: list[Measure] = []
    names_by_measure: list[list[ChordAnno]] = []
    col_cursor = 0
    number = start_number
    for idx, segs in enumerate(segments):
        width = max((len(seg) for seg in segs), default=0)
        events = _parse_events_in_bar(segs, string_of_row, beats)
        # Skip completely empty trailing segments (from a leftover '|').
        if not events and width == 0:
            continue
        chords = _chords_for_measure(block["chord_line"], prefix_len, idx, col_cursor, width, beats)
        end_bar = endings[idx] if idx < len(endings) else "single"
        measures.append(
            Measure(number=number, events=events, chords=chords, end_bar=end_bar)
        )
        names_by_measure.append(chords)
        number += 1
        col_cursor += width + 1  # +1 for the barline itself
    system = StaffSystem(time_signature=[4, 4], measures=measures)
    return system, number, _all_names(names_by_measure)
