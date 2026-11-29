from __future__ import annotations

import re

from ..document import (
    ChordDiagram,
    LyricLine,
    LyricSection,
    LyricSegment,
    SheetDocument,
    SheetHeader,
)
from .common import apply_overrides, ascii_for, finalize_document, filename_stem
from .detect import _decode
from .result import ImportError, ImportResult

_DIRECTIVE = re.compile(r"^\s*\{([^}]*)\}\s*$")
_CHORD_TOKEN = re.compile(r"\[([^\]]+)\]")
_DEFINE = re.compile(
    r"define\s+([^\s]+)\s+(?:base-fret\s+(\d+)\s+)?frets\s+(.+?)(?:\s+fingers\s+(.+))?$",
    re.IGNORECASE,
)


def import_chordpro(data: bytes, filename: str, **overrides) -> ImportResult:
    text = _decode(data)
    if not text.strip():
        raise ImportError("ChordPro 文件是空的。")

    title = ""
    artist = ""
    key = ""
    capo = 0
    tuning = "E A D G B E"
    credit = ""
    diagrams: list[ChordDiagram] = []
    sections: list[LyricSection] = []
    current_label = "Verse"
    current_lines: list[LyricLine] = []
    pending_chords: list[str] = []

    def flush_section(next_label: str | None = None) -> None:
        nonlocal current_lines, current_label
        if current_lines:
            sections.append(LyricSection(label=current_label, lines=current_lines))
            current_lines = []
        if next_label:
            current_label = next_label

    for raw in text.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped:
            if current_lines and current_lines[-1].segments:
                current_lines.append(LyricLine(segments=[LyricSegment(chord="", text="")]))
            pending_chords = []
            continue
        if stripped.startswith("#"):
            continue
        directive = _DIRECTIVE.match(stripped)
        if directive:
            name, value = _split_directive(directive.group(1))
            lower = name.lower()
            if lower in {"title", "t"}:
                title = value
            elif lower in {"subtitle", "st", "artist", "composer"}:
                if lower == "artist" or not artist:
                    artist = value or artist
                elif value:
                    credit = value if not credit else f"{credit} · {value}"
            elif lower in {"key", "k"}:
                key = value
            elif lower == "capo":
                digits = re.search(r"\d+", value)
                capo = int(digits.group()) if digits else 0
            elif lower in {"tuning"}:
                tuning = value.replace(",", " ").strip() or tuning
            elif lower in {"comment", "c", "comment_box", "cb"}:
                if value and not credit:
                    credit = value
            elif lower == "define":
                diagram = _parse_define(value)
                if diagram:
                    diagrams.append(diagram)
            elif lower in {"start_of_verse", "sov"}:
                flush_section(value or "Verse")
            elif lower in {"start_of_chorus", "soc"}:
                flush_section(value or "Chorus")
            elif lower in {"start_of_bridge", "sob"}:
                flush_section(value or "Bridge")
            elif lower in {"start_of_tab", "sot"}:
                flush_section(value or "Tab")
            elif lower.startswith("start_of_"):
                flush_section(value or name.split("_", 2)[-1].replace("_", " ").title())
            elif lower in {"end_of_verse", "eov", "end_of_chorus", "eoc", "end_of_bridge", "eob", "end_of_tab", "eot"} or lower.startswith("end_of_"):
                flush_section()
            elif lower in {"new_song"}:
                flush_section()
            continue

        # A "chords over lyrics" pair: if this line is only chord names, stash them.
        if _is_chord_only_line(stripped) and "[" not in stripped:
            pending_chords = stripped.split()
            continue

        if pending_chords and "[" not in stripped:
            current_lines.append(_merge_over_lyrics(pending_chords, stripped))
            pending_chords = []
            continue

        if pending_chords:
            # stray chord line with no lyrics under it
            current_lines.append(
                LyricLine(segments=[LyricSegment(chord=c, text="") for c in pending_chords])
            )
            pending_chords = []

        current_lines.append(_line_from_chordpro(line))

    if pending_chords:
        current_lines.append(LyricLine(segments=[LyricSegment(chord=c, text="") for c in pending_chords]))
    flush_section()

    # Drop trailing empty spacer lines.
    for section in sections:
        while section.lines and all(not seg.text.strip() and not seg.chord for line in section.lines[-1:] for seg in line.segments):
            section.lines.pop()

    sections = [s for s in sections if s.lines]
    if not title and not sections and not diagrams:
        raise ImportError("这个文件看起来不是 ChordPro（或和弦歌词）谱。")

    document = SheetDocument(
        version=1,
        header=SheetHeader(
            title=title or filename_stem(filename) or "Untitled chart",
            artist=artist,
            key=key,
            play=key,
            capo=capo,
            tuning=tuning,
            credit=credit,
        ),
        diagrams=diagrams,
        systems=[],
        lyric_sections=sections,
    )
    apply_overrides(
        document,
        title=overrides.get("title") or "",
        artist=overrides.get("artist") or "",
        key=overrides.get("key") or "",
        play=overrides.get("play") or "",
        capo=overrides.get("capo"),
        tuning=overrides.get("tuning") or "",
        credit=overrides.get("credit") or "",
    )
    finalize_document(document, attach_diagrams=not diagrams)
    warnings: list[str] = []
    if not document.systems:
        warnings.append("ChordPro 会导入歌词与和弦；除非文件里还带有 ASCII 六线谱，否则没有谱表。")
    return ImportResult(
        format="chordpro",
        format_label="ChordPro",
        document=document,
        content=text if text.endswith("\n") else text + "\n",
        warnings=warnings,
        source_filename=filename,
    )


def _split_directive(body: str) -> tuple[str, str]:
    body = body.strip()
    if ":" in body:
        name, value = body.split(":", 1)
        return name.strip(), value.strip()
    parts = body.split(None, 1)
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], parts[1]


def _parse_define(value: str) -> ChordDiagram | None:
    # "{define: Am base-fret 1 frets 0 0 2 2 1 0 fingers x 0 2 3 1 0}"
    # or "Am base-fret 1 frets x 0 2 2 1 0"
    text = value.strip()
    match = _DEFINE.search("define " + text if not text.lower().startswith("define") else text)
    if not match:
        return None
    name, base, frets_text, fingers_text = match.groups()
    tokens = [t for t in frets_text.replace(",", " ").split() if t.lower() != "fingers"]
    # If "fingers" leaked into frets because the regex was short, cut at 'fingers'
    if "fingers" in frets_text.lower():
        tokens = frets_text.lower().split("fingers")[0].split()
    mapped: list[int | str] = []
    for token in tokens[:6]:
        if token.lower() in {"x", "n", "-1"}:
            mapped.append("x")
        else:
            try:
                mapped.append(int(token))
            except ValueError:
                mapped.append("x")
    if len(mapped) != 6:
        return None
    # ChordPro frets are low E first (string 6 → 1). Our diagrams are high e first.
    mapped = list(reversed(mapped))
    fingers: list[int | None] = []
    if fingers_text:
        for token in fingers_text.split()[:6]:
            if token.lower() in {"x", "n", "-", "0"}:
                fingers.append(None if token.lower() in {"x", "n", "-"} else 0)
            else:
                try:
                    fingers.append(int(token))
                except ValueError:
                    fingers.append(None)
        if len(fingers) == 6:
            fingers = list(reversed(fingers))
        else:
            fingers = []
    return ChordDiagram(name=name, base_fret=int(base or 1), frets=mapped, fingers=fingers)


def _is_chord_only_line(line: str) -> bool:
    tokens = line.split()
    if not tokens:
        return False
    chord = re.compile(r"^[A-G][#b]?(?:m|maj|min|sus|dim|aug|add|M|°)?[0-9]{0,2}(?:/[A-G][#b]?)?$")
    return all(chord.match(token) or token in {"N.C.", "NC", "/"} for token in tokens)


def _line_from_chordpro(line: str) -> LyricLine:
    segments: list[LyricSegment] = []
    pos = 0
    for match in _CHORD_TOKEN.finditer(line):
        leading = line[pos:match.start()]
        if leading:
            if segments and not segments[-1].text:
                segments[-1].text = leading
            else:
                segments.append(LyricSegment(chord="", text=leading))
        segments.append(LyricSegment(chord=match.group(1).strip(), text=""))
        pos = match.end()
    trailing = line[pos:]
    if trailing:
        if segments and not segments[-1].text:
            segments[-1].text = trailing
        else:
            segments.append(LyricSegment(chord="", text=trailing))
    if not segments:
        segments.append(LyricSegment(chord="", text=line))
    return LyricLine(segments=segments)


def _merge_over_lyrics(chords: list[str], lyric: str) -> LyricLine:
    """Approximate the common 'chords on the line above' layout by spacing."""
    # If we only have chord names and a lyric line, attach the first chord to the
    # start and keep later chords as empty-text segments so they still appear.
    if not chords:
        return LyricLine(segments=[LyricSegment(chord="", text=lyric)])
    if len(chords) == 1:
        return LyricLine(segments=[LyricSegment(chord=chords[0], text=lyric)])
    # Split the lyric roughly evenly if we cannot recover original columns.
    words = lyric.split()
    if len(words) >= len(chords):
        width = max(1, len(words) // len(chords))
        segments: list[LyricSegment] = []
        index = 0
        for i, chord in enumerate(chords):
            if i == len(chords) - 1:
                chunk = " ".join(words[index:])
            else:
                chunk = " ".join(words[index : index + width])
                index += width
            segments.append(LyricSegment(chord=chord, text=chunk + (" " if chunk else "")))
        return LyricLine(segments=segments)
    segments = [LyricSegment(chord=chords[0], text=lyric)]
    for chord in chords[1:]:
        segments.append(LyricSegment(chord=chord, text=""))
    return LyricLine(segments=segments)
