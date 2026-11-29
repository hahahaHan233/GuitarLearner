from __future__ import annotations

from io import BytesIO

from ..document import (
    ChordAnno,
    ChordDiagram,
    FingerNote,
    Measure,
    SheetDocument,
    SheetHeader,
    TabEvent,
)
from .common import apply_overrides, ascii_for, finalize_document, filename_stem, midi_note_name, pack_systems_with_signatures
from .result import ImportError, ImportResult

_DROPPED = [
    "力度、推弦、滑音、泛音、装饰音等演奏技法未导入。",
    "五线谱谱表以及播放信息（速度变化、混音）未导入。",
    "复杂跳拍记号（coda、segno、反复跳拍）未作为导航导入。",
]


def import_guitarpro(data: bytes, filename: str, **overrides) -> ImportResult:
    try:
        import guitarpro as gp
    except ModuleNotFoundError as exc:  # pragma: no cover - dependency is declared
        raise ImportError("导入 Guitar Pro 需要安装 pyguitarpro 库。") from exc

    try:
        song = gp.parse(BytesIO(data))
    except Exception as exc:
        raise ImportError(f"无法读取这个 Guitar Pro 文件：{exc}") from exc

    tracks = list(getattr(song, "tracks", []) or [])
    chosen, warnings = _pick_track(tracks)
    if chosen is None:
        raise ImportError("这个 Guitar Pro 文件里没有带品格数据的吉他六线谱音轨。")

    measures, signatures = _convert_track(chosen)
    if not measures:
        raise ImportError("所选的 Guitar Pro 音轨里没有六线谱音符。")

    systems = pack_systems_with_signatures(_group_by_signature(measures, signatures))
    diagrams = _collect_diagrams(chosen)
    key = _key_label(getattr(song, "key", None))
    tuning = _tuning_of(chosen)
    title = (song.title or "").strip() or filename_stem(filename)
    artist = (song.artist or "").strip()
    document = SheetDocument(
        version=1,
        header=SheetHeader(
            title=title,
            artist=artist,
            key=key,
            play=key,
            capo=0,
            tuning=tuning,
            credit=(song.tab or song.music or "").strip(),
        ),
        diagrams=diagrams,
        systems=systems,
        lyric_sections=[],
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

    track_names = [t.name for t in tracks if (t.name or "").strip()]
    if len(tracks) > 1:
        warnings.insert(0, f"已导入吉他音轨「{chosen.name}」（文件中共有 {len(tracks)} 条音轨）。")

    label = _format_label(song, filename)
    return ImportResult(
        format="guitar-pro",
        format_label=label,
        document=document,
        content=ascii_for(document),
        warnings=warnings,
        tracks=track_names,
        track_name=chosen.name,
        source_filename=filename,
        dropped=list(_DROPPED),
    )


def _format_label(song, filename: str) -> str:
    version = getattr(song, "versionTuple", None)
    if version and len(version) >= 1:
        return f"Guitar Pro {version[0]}"
    ext = (filename or "").rsplit(".", 1)[-1].upper()
    return f"Guitar Pro ({ext})" if ext else "Guitar Pro"


def _pick_track(tracks):
    warnings: list[str] = []
    scored = []
    for track in tracks:
        if getattr(track, "isPercussionTrack", False):
            continue
        note_count = 0
        for measure in track.measures:
            for voice in measure.voices:
                for beat in voice.beats:
                    note_count += len([n for n in beat.notes if _is_fret_note(n)])
        string_count = len(getattr(track, "strings", []) or [])
        if note_count == 0:
            continue
        # Prefer a six-string guitar with tab data.
        score = note_count + (10000 if string_count == 6 else 0) + (100 if string_count >= 4 else 0)
        scored.append((score, track))
    if not scored:
        return None, warnings
    scored.sort(key=lambda item: item[0], reverse=True)
    return scored[0][1], warnings


def _is_fret_note(note) -> bool:
    typ = getattr(note, "type", None)
    name = typ.name if typ is not None and hasattr(typ, "name") else str(typ)
    if name in {"rest", "tie"}:
        return False
    return 1 <= int(getattr(note, "string", 0) or 0) <= 6


def _duration_beats(duration) -> float:
    value = int(getattr(duration, "value", 4) or 4)
    beats = 4.0 / value if value else 1.0
    if getattr(duration, "isDotted", False):
        beats *= 1.5
    tuplet = getattr(duration, "tuplet", None)
    if tuplet is not None:
        enters = getattr(tuplet, "enters", 1) or 1
        times = getattr(tuplet, "times", 1) or 1
        if enters and times and enters != times:
            beats *= times / enters
    return beats


def _convert_track(track) -> tuple[list[Measure], list[list[int]]]:
    import guitarpro as gp

    quarter = gp.Duration.quarterTime
    out: list[Measure] = []
    signatures: list[list[int]] = []
    for index, gp_measure in enumerate(track.measures, start=1):
        ts = gp_measure.timeSignature
        numerator = int(getattr(ts, "numerator", 4) or 4)
        denom_dur = getattr(ts, "denominator", None)
        denominator = int(getattr(denom_dur, "value", 4) or 4)
        beats_in_bar = numerator
        measure_start = int(getattr(gp_measure, "start", quarter) or quarter)

        # Merge voices by (beat position, duration).
        buckets: dict[tuple[float, float], list] = {}
        chords: list[ChordAnno] = []
        seen_chords: set[tuple[float, str]] = set()
        for voice in gp_measure.voices:
            for beat in voice.beats:
                start = beat.start if beat.start is not None else measure_start
                at = max(0.0, (int(start) - measure_start) / quarter)
                at = round(at, 4)
                dur = round(_duration_beats(beat.duration), 4)
                chord = getattr(beat.effect, "chord", None) if beat.effect else None
                if chord is not None and (chord.name or "").strip():
                    key = (at, chord.name.strip())
                    if key not in seen_chords:
                        seen_chords.add(key)
                        chords.append(ChordAnno(beat=at, name=chord.name.strip()))
                notes = [n for n in beat.notes if _is_fret_note(n)]
                if not notes:
                    continue
                buckets.setdefault((at, dur), []).extend(notes)

        events: list[TabEvent] = []
        for (at, dur), notes in sorted(buckets.items(), key=lambda item: item[0][0]):
            finger = []
            seen_strings = set()
            for note in notes:
                string = int(note.string)
                if string in seen_strings:
                    continue
                seen_strings.add(string)
                typ = getattr(note.type, "name", "") if note.type is not None else ""
                technique = "x" if typ == "dead" else None
                finger.append(FingerNote(string=string, fret=int(note.value), technique=technique))
            if finger:
                events.append(TabEvent(beat=at, duration=min(dur, float(beats_in_bar)), notes=finger))

        end = "single"
        if getattr(gp_measure, "hasDoubleBar", False):
            end = "double"
        out.append(Measure(number=index, events=events, chords=chords, end_bar=end))
        signatures.append([numerator, denominator])
    return out, signatures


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


def _collect_diagrams(track) -> list[ChordDiagram]:
    seen: dict[str, ChordDiagram] = {}
    for measure in track.measures:
        for voice in measure.voices:
            for beat in voice.beats:
                chord = getattr(beat.effect, "chord", None) if beat.effect else None
                if chord is None or not (chord.name or "").strip():
                    continue
                name = chord.name.strip()
                if name in seen:
                    continue
                frets_raw = list(getattr(chord, "strings", []) or [])
                # GP stores one slot per string; some files use a leading unused slot.
                if len(frets_raw) >= 7:
                    slots = frets_raw[1:7]
                elif len(frets_raw) >= 6:
                    slots = frets_raw[:6]
                else:
                    continue
                mapped: list[int | str] = []
                for value in slots:
                    if value is None or int(value) < 0:
                        mapped.append("x")
                    else:
                        mapped.append(int(value))
                if len(mapped) != 6:
                    continue
                base = int(getattr(chord, "firstFret", None) or 1)
                seen[name] = ChordDiagram(name=name, base_fret=max(1, base), frets=mapped)
    return list(seen.values())


def _key_label(key) -> str:
    if key is None:
        return ""
    name = getattr(key, "name", "") or str(key)
    replacements = [
        ("MajorSharp", "# major"),
        ("MinorSharp", "# minor"),
        ("MajorFlat", "b major"),
        ("MinorFlat", "b minor"),
        ("Major", " major"),
        ("Minor", " minor"),
    ]
    label = name
    for suffix, word in replacements:
        if label.endswith(suffix):
            tone = label[: -len(suffix)]
            return f"{tone}{word}".replace("F# #", "F#").strip()
    return name


def _tuning_of(track) -> str:
    strings = list(getattr(track, "strings", []) or [])
    if not strings:
        return "E A D G B E"
    # Our header lists low to high (string 6 → 1).
    ordered = sorted(strings, key=lambda item: int(item.number), reverse=True)
    names = [midi_note_name(int(item.value)) for item in ordered]
    return " ".join(names)
