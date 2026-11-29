"""Render a structured document back into readable ASCII tab."""

from __future__ import annotations

from .document import SheetDocument

STRING_LABELS = {1: "e", 2: "B", 3: "G", 4: "D", 5: "A", 6: "E"}


def export_ascii(document: SheetDocument) -> str:
    if not document.systems:
        return ""
    blocks: list[str] = []
    for system in document.systems:
        beats = system.time_signature[0] if system.time_signature else 4
        blocks.append(_export_system(system.measures, beats))
    return "\n\n".join(block for block in blocks if block).rstrip() + "\n"


def _export_system(measures, beats: int) -> str:
    if not measures:
        return ""
    # 4 characters per beat keeps 16ths readable (one char per 16th).
    cols_per_beat = 4
    width = beats * cols_per_beat
    rows = {n: [] for n in range(1, 7)}
    chord_parts: list[str] = []
    for measure in measures:
        grid = {n: ["-"] * width for n in range(1, 7)}
        for event in measure.events:
            col = min(width - 1, max(0, int(round(event.beat * cols_per_beat))))
            for note in event.notes:
                text = str(note.fret)
                if col + len(text) > width:
                    col = max(0, width - len(text))
                for i, ch in enumerate(text):
                    grid[note.string][col + i] = ch
                if note.technique and col + len(text) < width:
                    grid[note.string][col + len(text)] = note.technique[0]
        for n in range(1, 7):
            rows[n].append("".join(grid[n]))
        chord_slots = [" "] * width
        for anno in measure.chords:
            col = min(width - 1, max(0, int(round(anno.beat * cols_per_beat))))
            name = anno.name
            for i, ch in enumerate(name):
                if col + i < width:
                    chord_slots[col + i] = ch
            if len(name) > width - col:
                # overflow is fine; we still show the start of the name
                pass
        chord_parts.append("".join(chord_slots))

    last_end = measures[-1].end_bar
    closer = "||" if last_end in {"double", "final"} else "|"
    inners = "|"
    chord_line = "    " + inners.join(chord_parts)
    lines = [chord_line.rstrip()]
    for n in range(1, 7):
        body = inners.join(rows[n])
        lines.append(f"{STRING_LABELS[n]} |{body}{closer}")
    return "\n".join(lines)
