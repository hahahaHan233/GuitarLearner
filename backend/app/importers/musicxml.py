from __future__ import annotations

import zipfile
from io import BytesIO
from xml.etree import ElementTree as ET

from ..document import (
    ChordAnno,
    FingerNote,
    LyricLine,
    LyricSection,
    LyricSegment,
    Measure,
    SheetDocument,
    SheetHeader,
    TabEvent,
)
from .common import apply_overrides, ascii_for, finalize_document, filename_stem, pack_systems_with_signatures
from .detect import _decode
from .result import ImportError, ImportResult

_DROPPED = [
    "五线谱谱表、力度记号和播放指示未导入。",
    "本应用无法表示的装饰音、连线和演奏技法已省略。",
]


def import_musicxml(data: bytes, filename: str, **overrides) -> ImportResult:
    try:
        xml_bytes, xml_name = _extract_xml(data, filename)
        root = ET.fromstring(xml_bytes)
    except ImportError:
        raise
    except ET.ParseError as exc:
        raise ImportError(f"这个 MusicXML 文件不是格式正确的 XML：{exc}。") from exc
    except Exception as exc:
        raise ImportError(f"无法读取这个 MusicXML 文件：{exc}") from exc

    tag = _local(root.tag)
    if tag == "score-timewise":
        root = _timewise_to_partwise(root)
        tag = "score-partwise"
    if tag != "score-partwise":
        raise ImportError("这个 XML 文件不是 MusicXML 乐谱。")

    title, artist, credit, work_key = _score_identity(root)
    parts = _collect_parts(root)
    chosen, track_names, warnings = _pick_part(parts)
    if chosen is None:
        raise ImportError("这个 MusicXML 文件里没有带品格数据的六线谱分谱。")

    measures, signatures, lyric_sections, first_key, first_capo, tuning = chosen.convert()
    if not measures and not lyric_sections:
        raise ImportError("所选的 MusicXML 分谱里没有六线谱音符或歌词。")

    systems = pack_systems_with_signatures(_group_by_signature(measures, signatures)) if measures else []
    key = work_key or first_key
    document = SheetDocument(
        version=1,
        header=SheetHeader(
            title=title or filename_stem(xml_name or filename),
            artist=artist,
            key=key,
            play=key,
            capo=first_capo,
            tuning=tuning or "E A D G B E",
            credit=credit,
        ),
        diagrams=[],
        systems=systems,
        lyric_sections=lyric_sections,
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
    finalize_document(document)

    if len(track_names) > 1:
        warnings.insert(0, f"已导入六线谱分谱「{chosen.name}」（文件中共有 {len(track_names)} 个分谱）。")

    return ImportResult(
        format="musicxml",
        format_label="MusicXML",
        document=document,
        content=ascii_for(document),
        warnings=warnings,
        tracks=track_names,
        track_name=chosen.name,
        source_filename=filename,
        dropped=list(_DROPPED),
    )


def _extract_xml(data: bytes, filename: str) -> tuple[bytes, str]:
    if data[:2] != b"PK":
        return data, filename
    try:
        with zipfile.ZipFile(BytesIO(data)) as archive:
            names = archive.namelist()
            rootfile = _mxl_rootfile(archive)
            target = rootfile
            if not target:
                for name in names:
                    lower = name.lower()
                    if lower.endswith(".musicxml") or lower.endswith(".xml"):
                        if "container.xml" in lower:
                            continue
                        target = name
                        break
            if not target:
                raise ImportError("这个压缩的 MusicXML（.mxl）文件里没有乐谱文档。")
            return archive.read(target), target
    except zipfile.BadZipFile as exc:
        raise ImportError("无法打开这个压缩的 MusicXML 文件。") from exc


def _mxl_rootfile(archive: zipfile.ZipFile) -> str | None:
    for name in archive.namelist():
        if name.lower().endswith("container.xml"):
            try:
                tree = ET.fromstring(archive.read(name))
            except ET.ParseError:
                return None
            for node in tree.iter():
                if _local(node.tag) == "rootfile":
                    path = node.attrib.get("full-path") or node.attrib.get("full-Path")
                    if path:
                        return path
    return None


def _local(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _find(parent: ET.Element, name: str) -> ET.Element | None:
    for child in parent:
        if _local(child.tag) == name:
            return child
    return None


def _findall(parent: ET.Element, name: str) -> list[ET.Element]:
    return [child for child in parent if _local(child.tag) == name]


def _iter(parent: ET.Element, name: str):
    for node in parent.iter():
        if _local(node.tag) == name:
            yield node


def _text(node: ET.Element | None) -> str:
    if node is None or node.text is None:
        return ""
    return node.text.strip()


def _score_identity(root: ET.Element) -> tuple[str, str, str, str]:
    title = ""
    artist = ""
    credit_bits: list[str] = []
    key = ""
    work = _find(root, "work")
    if work is not None:
        title = _text(_find(work, "work-title"))
    ident = _find(root, "identification")
    if ident is not None:
        for creator in _findall(ident, "creator"):
            typ = (creator.attrib.get("type") or "").lower()
            value = _text(creator)
            if typ in {"composer", "lyricist", "arranger", "artist"} and value:
                if typ in {"composer", "artist"} and not artist:
                    artist = value
                else:
                    credit_bits.append(value)
    movement = _text(_find(root, "movement-title"))
    if movement and not title:
        title = movement
    for credit in _findall(root, "credit"):
        words = [_text(w) for w in _iter(credit, "credit-words") if _text(w)]
        if words and not title:
            title = words[0]
        elif words:
            credit_bits.append(" ".join(words))
    # Key from the first attributes we see, as a fallback later.
    return title, artist, " · ".join(credit_bits[:3]), key


class _Part:
    def __init__(self, part_id: str, name: str, element: ET.Element, staff_strings: int, tab_notes: int):
        self.id = part_id
        self.name = name or part_id
        self.element = element
        self.staff_strings = staff_strings
        self.tab_notes = tab_notes

    def convert(self):
        measures: list[Measure] = []
        signatures: list[list[int]] = []
        lyric_map: dict[str, list[LyricLine]] = {}
        divisions = 1
        current_sig = [4, 4]
        current_key = ""
        capo = 0
        tuning = ""
        measure_number = 0
        for measure_el in _findall(self.element, "measure"):
            measure_number += 1
            displayed = measure_el.attrib.get("number") or str(measure_number)
            try:
                number = int(displayed)
            except ValueError:
                number = measure_number
            attributes = _find(measure_el, "attributes")
            if attributes is not None:
                div = _text(_find(attributes, "divisions"))
                if div:
                    divisions = max(1, int(div))
                ts = _find(attributes, "time")
                if ts is not None:
                    beats = _text(_find(ts, "beats")) or "4"
                    typ = _text(_find(ts, "beat-type")) or "4"
                    current_sig = [int(beats), int(typ)]
                key_el = _find(attributes, "key")
                if key_el is not None and not current_key:
                    fifths = _text(_find(key_el, "fifths"))
                    mode = _text(_find(key_el, "mode")) or "major"
                    current_key = _key_from_fifths(fifths, mode)
                staff = _find(attributes, "staff-details")
                if staff is not None:
                    capo_el = _find(staff, "capo")
                    if capo_el is not None and _text(capo_el):
                        capo = int(_text(capo_el))
                    if not tuning:
                        tuning = _tuning_from_staff(staff)
            events, chords, lyrics = _convert_measure(measure_el, divisions, current_sig)
            barline = _end_bar(_findall(measure_el, "barline"))
            measures.append(Measure(number=number, events=events, chords=chords, end_bar=barline))
            signatures.append(list(current_sig))
            grouped: dict[str, list[LyricSegment]] = {}
            for label, word, chord in lyrics:
                grouped.setdefault(label, []).append(LyricSegment(chord=chord, text=word if word.endswith("-") or word.endswith(" ") else word + " "))
            for label, segments in grouped.items():
                lyric_map.setdefault(label, []).append(LyricLine(segments=segments))
        sections = [
            LyricSection(label=label, lines=lines)
            for label, lines in lyric_map.items()
            if any(seg.text.strip() or seg.chord for line in lines for seg in line.segments)
        ]
        return measures, signatures, sections, current_key, capo, tuning


def _collect_parts(root: ET.Element) -> list[_Part]:
    names: dict[str, str] = {}
    list_el = _find(root, "part-list")
    if list_el is not None:
        for score_part in _iter(list_el, "score-part"):
            pid = score_part.attrib.get("id", "")
            names[pid] = _text(_find(score_part, "part-name")) or pid
    parts: list[_Part] = []
    for part_el in _findall(root, "part"):
        pid = part_el.attrib.get("id", "")
        staff_strings, tab_notes = _part_score(part_el)
        parts.append(_Part(pid, names.get(pid, pid), part_el, staff_strings, tab_notes))
    return parts


def _part_score(part_el: ET.Element) -> tuple[int, int]:
    staff_strings = 0
    tab_notes = 0
    for details in _iter(part_el, "staff-details"):
        typ = (details.attrib.get("type") or "").lower()
        lines = _text(_find(details, "staff-lines"))
        if typ == "alternate" or typ == "ossia":
            continue
        if lines:
            staff_strings = max(staff_strings, int(lines))
        # Some files mark tablature via clef sign TAB rather than staff-details.
    for clef in _iter(part_el, "clef"):
        if _text(_find(clef, "sign")).upper() == "TAB":
            staff_strings = staff_strings or 6
    for node in _iter(part_el, "technical"):
        if _find(node, "string") is not None and _find(node, "fret") is not None:
            tab_notes += 1
    return staff_strings, tab_notes


def _pick_part(parts: list[_Part]) -> tuple[_Part | None, list[str], list[str]]:
    warnings: list[str] = []
    scored: list[tuple[int, _Part]] = []
    for part in parts:
        if part.tab_notes <= 0:
            continue
        score = part.tab_notes + (10000 if part.staff_strings == 6 else 0) + (100 if part.staff_strings >= 4 else 0)
        scored.append((score, part))
    names = [p.name for p in parts]
    if not scored:
        return None, names, warnings
    scored.sort(key=lambda item: item[0], reverse=True)
    return scored[0][1], names, warnings


def _convert_measure(measure_el: ET.Element, divisions: int, signature: list[int]) -> tuple[list[TabEvent], list[ChordAnno], list[tuple[str, str, str]]]:
    # MusicXML quarter = `divisions` duration units. Our beat is a quarter note.
    cursor = 0.0
    last_onset = 0.0
    last_dur = 1.0
    buckets: dict[tuple[float, float], list[FingerNote]] = {}
    chords: list[ChordAnno] = []
    seen_chords: set[tuple[float, str]] = set()
    lyrics: list[tuple[str, str, str]] = []
    last_chord = ""
    for child in measure_el:
        tag = _local(child.tag)
        if tag == "backup":
            duration = _int(_text(_find(child, "duration")), 0)
            cursor = max(0.0, cursor - duration / divisions)
            continue
        if tag == "forward":
            duration = _int(_text(_find(child, "duration")), 0)
            cursor += duration / divisions
            continue
        if tag == "harmony":
            name = _harmony_name(child)
            if name:
                at = round(cursor, 4)
                if (at, name) not in seen_chords:
                    seen_chords.add((at, name))
                    chords.append(ChordAnno(beat=at, name=name))
                last_chord = name
            continue
        if tag != "note":
            continue
        if _find(child, "grace") is not None:
            continue
        duration_units = _int(_text(_find(child, "duration")), divisions)
        dur = max(0.25, duration_units / divisions) if duration_units else 1.0
        chorded = _find(child, "chord") is not None
        is_rest = _find(child, "rest") is not None
        notes = _tab_notes(child)
        lyric_text, lyric_label = _lyric_of(child)
        if lyric_text:
            lyrics.append((lyric_label, lyric_text, last_chord))
        if chorded:
            at = last_onset
            key = (round(at, 4), last_dur)
        else:
            at = round(cursor, 4)
            last_onset = at
            last_dur = round(dur, 4)
            key = (at, last_dur)
        if not is_rest and notes:
            existing = buckets.setdefault(key, [])
            for note in notes:
                if all(existing_note.string != note.string for existing_note in existing):
                    existing.append(note)
        if not chorded:
            cursor += duration_units / divisions

    events = [
        TabEvent(beat=at, duration=dur, notes=notes)
        for (at, dur), notes in sorted(buckets.items(), key=lambda item: item[0][0])
        if notes
    ]
    return events, chords, lyrics


def _tab_notes(note_el: ET.Element) -> list[FingerNote]:
    notations = _find(note_el, "notations")
    if notations is None:
        return []
    technical = _find(notations, "technical")
    if technical is None:
        return []
    string_el = _find(technical, "string")
    fret_el = _find(technical, "fret")
    if string_el is None or fret_el is None:
        return []
    string = _int(_text(string_el), 0)
    if not 1 <= string <= 6:
        return []
    fret_text = _text(fret_el)
    muted = _find(technical, "muted") is not None
    try:
        fret = int(fret_text) if fret_text and fret_text.lower() not in {"x", "X"} else 0
    except ValueError:
        fret = 0
        muted = True
    technique = "x" if muted else None
    return [FingerNote(string=string, fret=fret, technique=technique)]


def _lyric_of(note_el: ET.Element) -> tuple[str, str]:
    lyric = _find(note_el, "lyric")
    if lyric is None:
        return "", ""
    text = _text(_find(lyric, "text"))
    number = lyric.attrib.get("number") or "1"
    label = "Lyrics" if number == "1" else f"Voice {number}"
    syllabic = _text(_find(lyric, "syllabic"))
    if syllabic in {"begin", "middle"} and text and not text.endswith("-"):
        text = text + "-"
    return text, label


def _harmony_name(harmony: ET.Element) -> str:
    root = _find(harmony, "root")
    if root is None:
        return _text(_find(harmony, "function"))
    step = _text(_find(root, "root-step"))
    alter = _text(_find(root, "root-alter"))
    acc = ""
    if alter:
        try:
            value = float(alter)
            acc = "#" if value > 0 else "b" if value < 0 else ""
        except ValueError:
            acc = ""
    kind_el = _find(harmony, "kind")
    kind = (kind_el.attrib.get("text") if kind_el is not None and kind_el.attrib.get("text") else _text(kind_el)).strip()
    kind_token = _kind_token(_text(kind_el) if kind_el is not None else "", kind)
    bass = _find(harmony, "bass")
    slash = ""
    if bass is not None:
        bstep = _text(_find(bass, "bass-step"))
        balter = _text(_find(bass, "bass-alter"))
        bacc = "#" if balter.startswith("1") or balter == "1" else "b" if balter.startswith("-") else ""
        if bstep:
            slash = f"/{bstep}{bacc}"
    return f"{step}{acc}{kind_token}{slash}"


def _kind_token(kind: str, text: str) -> str:
    if text and text not in {"major", "Major"}:
        return text if text[0] in "mM#b0123456789/+-susdimaug" or len(text) <= 5 else _kind_token(kind, "")
    mapping = {
        "major": "",
        "minor": "m",
        "augmented": "aug",
        "diminished": "dim",
        "dominant": "7",
        "major-seventh": "maj7",
        "minor-seventh": "m7",
        "half-diminished": "m7b5",
        "diminished-seventh": "dim7",
        "major-sixth": "6",
        "minor-sixth": "m6",
        "dominant-ninth": "9",
        "major-ninth": "maj9",
        "minor-ninth": "m9",
        "suspended-fourth": "sus4",
        "suspended-second": "sus2",
        "power": "5",
        "major-minor": "m(maj7)",
    }
    return mapping.get(kind, "")


def _end_bar(barlines: list[ET.Element]) -> str:
    style = "single"
    for barline in barlines:
        style_el = _find(barline, "bar-style")
        token = _text(style_el)
        if token == "light-light":
            style = "double"
        if token in {"light-heavy", "heavy-heavy"}:
            style = "final"
        repeat = _find(barline, "repeat")
        if repeat is not None and (repeat.attrib.get("direction") or "").lower() == "backward":
            style = "double"
    return style


def _tuning_from_staff(staff: ET.Element) -> str:
    # staff-tuning line 1 is the bottom / lowest string (low E).
    tunings: list[tuple[int, str]] = []
    for node in _iter(staff, "staff-tuning"):
        line = _int(node.attrib.get("line", "1"), 1)
        step = _text(_find(node, "tuning-step"))
        alter = _text(_find(node, "tuning-alter"))
        acc = "#" if alter in {"1", "+1", "1.0"} else "b" if alter in {"-1", "-1.0"} else ""
        if step:
            tunings.append((line, f"{step}{acc}"))
    if not tunings:
        return ""
    tunings.sort(key=lambda item: item[0])  # line 1 = low E first, which matches our header
    return " ".join(name for _, name in tunings)


def _key_from_fifths(fifths: str, mode: str) -> str:
    try:
        n = int(fifths)
    except ValueError:
        return ""
    majors = ["C", "G", "D", "A", "E", "B", "F#", "C#"]
    majors_flat = ["C", "F", "Bb", "Eb", "Ab", "Db", "Gb", "Cb"]
    if n >= 0:
        tonic = majors[min(n, 7)]
    else:
        tonic = majors_flat[min(-n, 7)]
    is_minor = mode.lower().startswith("min")
    if is_minor:
        # relative minor: down 3 semitones from major tonic
        cycle = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
        flats = {"Bb": "A#", "Eb": "D#", "Ab": "G#", "Db": "C#", "Gb": "F#", "Cb": "B"}
        idx = cycle.index(flats.get(tonic, tonic))
        tonic = cycle[(idx - 3) % 12]
        # Prefer flat names when the major used flats.
        prefer_flats = {2: "Bb", 5: "Eb", 7: "F", 10: "Ab", 3: "Eb"}
        # keep simple: A minor for C, E minor for G, etc.
        return f"{tonic} minor"
    return f"{tonic} major"


def _group_by_signature(measures: list[Measure], signatures: list[list[int]]):
    groups: list[tuple[list[int], list[Measure]]] = []
    current_sig: list[int] | None = None
    bucket: list[Measure] = []
    for measure, sig in zip(measures, signatures, strict=False):
        if current_sig is None:
            current_sig = sig
        if sig != current_sig:
            groups.append((current_sig, bucket))
            bucket = []
            current_sig = sig
        bucket.append(measure)
    if bucket and current_sig is not None:
        groups.append((current_sig, bucket))
    return groups


def _timewise_to_partwise(root: ET.Element) -> ET.Element:
    new_root = ET.Element("score-partwise")
    for child in root:
        if _local(child.tag) != "measure":
            new_root.append(child)
    parts: dict[str, ET.Element] = {}
    for measure in _findall(root, "measure"):
        number = measure.attrib.get("number", "")
        for part in _findall(measure, "part"):
            pid = part.attrib.get("id", "")
            if pid not in parts:
                el = ET.SubElement(new_root, "part")
                el.set("id", pid)
                parts[pid] = el
            clone = ET.Element("measure")
            if number:
                clone.set("number", number)
            for child in list(part):
                clone.append(child)
            parts[pid].append(clone)
    return new_root


def _int(value: str, default: int) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default
