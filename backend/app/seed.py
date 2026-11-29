"""Original practice sheets, seeded or upgraded when the database is empty or stale."""

from __future__ import annotations

import json

from sqlalchemy.orm import Session

from .ascii_export import export_ascii
from .document import (
    ChordAnno,
    ChordDiagram,
    DIAGRAM_LIBRARY,
    FingerNote,
    LyricLine,
    LyricSection,
    LyricSegment,
    Measure,
    SheetDocument,
    SheetHeader,
    StaffSystem,
    TabEvent,
    document_from_unknown,
    document_is_empty,
    document_to_json,
)
from .models import Note, Tab, utcnow

ARTIST = "Practice Folio Exercises"
CREDIT = "Original practice study · Guitar Leaner"

OLD_AM_NOTES = {
    "Keep the 5th-fret hold still; only the 4th-string finger moves.",
    "If the high E chokes, lift the barre slightly and park three fingertips instead.",
}


def _shape(name: str) -> ChordDiagram:
    return ChordDiagram(name=name, **DIAGRAM_LIBRARY[name])


def _note(string: int, fret: int, technique: str | None = None) -> FingerNote:
    return FingerNote(string=string, fret=fret, technique=technique)


def _ev(beat: float, duration: float, *pairs: tuple[int, int]) -> TabEvent:
    return TabEvent(
        beat=beat,
        duration=duration,
        notes=[_note(string, fret) for string, fret in pairs],
    )


def _measure(number: int, chord: str, events: list[TabEvent], end: str = "single") -> Measure:
    return Measure(
        number=number,
        chords=[ChordAnno(beat=0, name=chord)] if chord else [],
        events=events,
        end_bar=end,  # type: ignore[arg-type]
    )


def _header(
    title: str,
    key: str,
    play: str | None = None,
    *,
    artist: str | None = None,
    credit: str | None = None,
) -> SheetHeader:
    return SheetHeader(
        title=title,
        artist=artist or ARTIST,
        key=key,
        play=play or key,
        capo=0,
        tuning="E A D G B E",
        credit=credit or CREDIT,
    )


def _arpeggio_am(bass: tuple[int, int]) -> list[TabEvent]:
    """Open Am shape rolled in eighths: bass, then D G B e B G D."""
    b_string, b_fret = bass
    return [
        _ev(0.0, 0.5, (b_string, b_fret)),
        _ev(0.5, 0.5, (4, 2)),
        _ev(1.0, 0.5, (3, 2)),
        _ev(1.5, 0.5, (2, 1)),
        _ev(2.0, 0.5, (1, 0)),
        _ev(2.5, 0.5, (2, 1)),
        _ev(3.0, 0.5, (3, 2)),
        _ev(3.5, 0.5, (4, 2)),
    ]


def am_walkdown_document() -> SheetDocument:
    measures_down = [
        _measure(1, "Am", _arpeggio_am((5, 0))),
        _measure(2, "Am/G", _arpeggio_am((6, 3))),
        _measure(3, "Am/F#", _arpeggio_am((6, 2))),
        _measure(4, "Am/F", _arpeggio_am((6, 1)), end="double"),
    ]
    measures_up = [
        _measure(5, "Am/F", _arpeggio_am((6, 1))),
        _measure(6, "Am/F#", _arpeggio_am((6, 2))),
        _measure(7, "Am/G", _arpeggio_am((6, 3))),
        _measure(8, "Am", _arpeggio_am((5, 0)), end="final"),
    ]
    return SheetDocument(
        version=1,
        header=_header("Open-Position Am Arpeggio Walk-Down", "A minor"),
        diagrams=[_shape(n) for n in ("Am", "Am/G", "Am/F#", "Am/F")],
        systems=[
            StaffSystem(time_signature=[4, 4], measures=measures_down),
            StaffSystem(time_signature=[4, 4], measures=measures_up),
        ],
        lyric_sections=[
            LyricSection(
                label="Walk-down",
                lines=[
                    LyricLine(
                        segments=[
                            LyricSegment(chord="Am", text="hold the shape"),
                            LyricSegment(chord="Am/G", text="walk the bass"),
                            LyricSegment(chord="Am/F#", text="keep it even"),
                            LyricSegment(chord="Am/F", text="then rest"),
                        ],
                        repeat=2,
                    )
                ],
            ),
            LyricSection(
                label="Reverse",
                mark="*",
                lines=[
                    LyricLine(
                        segments=[
                            LyricSegment(chord="Am/F", text="climb back"),
                            LyricSegment(chord="Am/F#", text="one fret"),
                            LyricSegment(chord="Am/G", text="at a time"),
                            LyricSegment(chord="Am", text="to open A"),
                        ],
                        mark="*",
                    )
                ],
            ),
        ],
    )


def _blues_hits(quality: str) -> list[TabEvent]:
    """Two shuffle hits: dotted quarter + eighth, twice. Stacked chord tones."""
    voicings = {
        "A7": [(1, 0), (2, 2), (3, 0), (4, 2), (5, 0)],
        "D7": [(1, 2), (2, 1), (3, 2), (4, 0)],
        "E7": [(1, 0), (2, 0), (3, 1), (4, 0), (5, 2), (6, 0)],
    }
    notes = voicings[quality]
    pairs = tuple(notes)
    return [
        _ev(0.0, 1.5, *pairs),
        _ev(1.5, 0.5, *pairs),
        _ev(2.0, 1.5, *pairs),
        _ev(3.5, 0.5, *pairs),
    ]


def _turnaround() -> list[TabEvent]:
    """Bar 12: a short original E7 walk on the low E, then the chord."""
    return [
        _ev(0.0, 1.0, (6, 0), (5, 2), (3, 1)),
        _ev(1.0, 1.0, (6, 3)),
        _ev(2.0, 1.0, (6, 2)),
        _ev(3.0, 1.0, (6, 0), (5, 2), (3, 1), (1, 0)),
    ]


def blues_document() -> SheetDocument:
    form = [
        ("A7", 1),
        ("A7", 2),
        ("A7", 3),
        ("A7", 4),
        ("D7", 5),
        ("D7", 6),
        ("A7", 7),
        ("A7", 8),
        ("E7", 9),
        ("D7", 10),
        ("A7", 11),
        ("E7", 12),
    ]
    measures: list[Measure] = []
    for chord, number in form:
        events = _turnaround() if number == 12 else _blues_hits(chord)
        end = "final" if number == 12 else "double" if number in {4, 8} else "single"
        measures.append(_measure(number, chord, events, end=end))
    systems = [
        StaffSystem(time_signature=[4, 4], measures=measures[0:4]),
        StaffSystem(time_signature=[4, 4], measures=measures[4:8]),
        StaffSystem(time_signature=[4, 4], measures=measures[8:12]),
    ]
    return SheetDocument(
        version=1,
        header=_header("Twelve-Bar Blues in A", "A"),
        diagrams=[_shape(n) for n in ("A7", "D7", "E7")],
        systems=systems,
        lyric_sections=[
            LyricSection(
                label="Form",
                lines=[
                    LyricLine(
                        segments=[
                            LyricSegment(chord="A7", text="four bars to settle"),
                            LyricSegment(chord="D7", text="two bars up"),
                            LyricSegment(chord="A7", text="two bars home"),
                        ]
                    ),
                    LyricLine(
                        segments=[
                            LyricSegment(chord="E7", text="one bar lift"),
                            LyricSegment(chord="D7", text="one bar fall"),
                            LyricSegment(chord="A7", text="then the turn"),
                            LyricSegment(chord="E7", text="walk it back"),
                        ],
                        mark="*",
                    ),
                ],
            ),
            LyricSection(
                label="Feel",
                lines=[
                    LyricLine(
                        segments=[
                            LyricSegment(chord="", text="Count a mid-tempo shuffle: long, short, long, short."),
                        ]
                    )
                ],
            ),
        ],
    )


def _strum_pattern(quality: str) -> list[TabEvent]:
    """Down, down-up, up-down-up as eighths (rests fall on the skipped beats)."""
    voicings = {
        "C": [(1, 0), (2, 1), (3, 0), (4, 2), (5, 3)],
        "G": [(1, 3), (2, 0), (3, 0), (4, 0), (5, 2), (6, 3)],
        "Am": [(1, 0), (2, 1), (3, 2), (4, 2), (5, 0)],
        "F": [(1, 1), (2, 1), (3, 2), (4, 3), (5, 3), (6, 1)],
        "Em": [(1, 0), (2, 0), (3, 0), (4, 2), (5, 2), (6, 0)],
        "D": [(1, 2), (2, 3), (3, 2), (4, 0)],
    }
    pairs = tuple(voicings[quality])
    # D (quarter), D-U (eighths), rest, U, D-U — a down, down-up, up-down-up pattern.
    return [
        _ev(0.0, 1.0, *pairs),
        _ev(1.0, 0.5, *pairs),
        _ev(1.5, 0.5, *pairs),
        _ev(2.5, 0.5, *pairs),
        _ev(3.0, 0.5, *pairs),
        _ev(3.5, 0.5, *pairs),
    ]


def _c_arpeggio(quality: str) -> list[TabEvent]:
    rolls = {
        "C": [(5, 3), (4, 2), (3, 0), (2, 1), (1, 0)],
        "G": [(6, 3), (5, 2), (4, 0), (3, 0), (2, 0), (1, 3)],
        "Am": [(5, 0), (4, 2), (3, 2), (2, 1), (1, 0)],
        "Fmaj7": [(4, 3), (3, 2), (2, 1), (1, 0)],
    }
    notes = rolls[quality]
    events: list[TabEvent] = []
    # Even eighths, last note holds to the bar line.
    step = 0.5
    for i, pair in enumerate(notes):
        beat = i * step
        duration = 0.5 if i < len(notes) - 1 else max(0.5, 4.0 - beat)
        events.append(_ev(beat, duration, pair))
    return events


def c_workshop_document() -> SheetDocument:
    strum = [
        _measure(1, "C", _strum_pattern("C")),
        _measure(2, "G", _strum_pattern("G")),
        _measure(3, "Am", _strum_pattern("Am")),
        _measure(4, "F", _strum_pattern("F"), end="double"),
    ]
    arps = [
        _measure(5, "C", _c_arpeggio("C")),
        _measure(6, "G", _c_arpeggio("G")),
        _measure(7, "Am", _c_arpeggio("Am")),
        _measure(8, "Fmaj7", _c_arpeggio("Fmaj7"), end="final"),
    ]
    return SheetDocument(
        version=1,
        header=_header("Open C Workshop — Strum and Arpeggio", "C major"),
        diagrams=[_shape(n) for n in ("C", "G", "Am", "F", "Fmaj7")],
        systems=[
            StaffSystem(time_signature=[4, 4], measures=strum),
            StaffSystem(time_signature=[4, 4], measures=arps),
        ],
        lyric_sections=[
            LyricSection(
                label="Strum cycle",
                lines=[
                    LyricLine(
                        segments=[
                            LyricSegment(chord="C", text="down  down-up"),
                            LyricSegment(chord="G", text="up-down-up"),
                            LyricSegment(chord="Am", text="keep the wrist"),
                            LyricSegment(chord="F", text="loose and small"),
                        ],
                        repeat=2,
                    )
                ],
            ),
            LyricSection(
                label="Arpeggio cycle",
                mark="*",
                lines=[
                    LyricLine(
                        segments=[
                            LyricSegment(chord="C", text="roll from the bass"),
                            LyricSegment(chord="G", text="let the top string"),
                            LyricSegment(chord="Am", text="speak, then try"),
                            LyricSegment(chord="Fmaj7", text="an easier F"),
                        ],
                        mark="*",
                    )
                ],
            ),
        ],
    )



def _d_arpeggio() -> list[TabEvent]:
    notes = [(4, 0), (3, 2), (2, 3), (1, 2)]
    events: list[TabEvent] = []
    for i, pair in enumerate(notes):
        beat = i * 0.5
        duration = 0.5 if i < len(notes) - 1 else max(0.5, 4.0 - beat)
        events.append(_ev(beat, duration, pair))
    return events


def _em_arpeggio() -> list[TabEvent]:
    notes = [(6, 0), (5, 2), (4, 2), (3, 0), (2, 0), (1, 0)]
    events: list[TabEvent] = []
    for i, pair in enumerate(notes):
        beat = i * 0.5
        duration = 0.5 if i < len(notes) - 1 else max(0.5, 4.0 - beat)
        events.append(_ev(beat, duration, pair))
    return events


def em_workshop_document() -> SheetDocument:
    """Original open-position Em study: Chinese title, sections, and practice cues."""
    arps = [
        _measure(1, "Em", _em_arpeggio()),
        _measure(2, "C", _c_arpeggio("C")),
        _measure(3, "G", _c_arpeggio("G")),
        _measure(4, "D", _d_arpeggio(), end="double"),
    ]
    strums = [
        _measure(5, "Em", _strum_pattern("Em")),
        _measure(6, "C", _strum_pattern("C")),
        _measure(7, "G", _strum_pattern("G")),
        _measure(8, "D", _strum_pattern("D"), end="final"),
    ]
    return SheetDocument(
        version=1,
        header=_header(
            "开放把位 Em 分解练习",
            "E小调",
            "Em",
            artist="练习谱工作坊",
            credit="练习谱 · Guitar Leaner",
        ),
        diagrams=[_shape(n) for n in ("Em", "C", "G", "D")],
        systems=[
            StaffSystem(time_signature=[4, 4], measures=arps),
            StaffSystem(time_signature=[4, 4], measures=strums),
        ],
        lyric_sections=[
            LyricSection(
                label="分解",
                lines=[
                    LyricLine(
                        segments=[
                            LyricSegment(chord="Em", text="低音先出"),
                            LyricSegment(chord="C", text="颗粒均匀"),
                            LyricSegment(chord="G", text="高音轻轻点到"),
                            LyricSegment(chord="D", text="再回到主和弦"),
                        ],
                        repeat=2,
                    )
                ],
            ),
            LyricSection(
                label="扫弦",
                mark="*",
                lines=[
                    LyricLine(
                        segments=[
                            LyricSegment(chord="Em", text="手腕放松"),
                            LyricSegment(chord="C", text="下拨沉一点"),
                            LyricSegment(chord="G", text="上拨留空隙"),
                            LyricSegment(chord="D", text="换把不要停"),
                        ],
                        mark="*",
                    )
                ],
            ),
        ],
    )


def _four_note_arpeggio(notes: tuple[tuple[int, int], ...]) -> list[TabEvent]:
    """Preserve the image's four-note eighth-note order for a half bar."""
    return [
        _ev(index * 0.5, 0.5, note)
        for index, note in enumerate(notes)
    ]


def chord_chart_arpeggio_document() -> SheetDocument:
    """Transcription of the supplied four-bar descending-bass chord chart."""
    pairs = [
        (("Am", ((4, 7), (3, 5), (1, 5), (2, 5))), ("Am/G#", ((4, 6), (3, 5), (1, 5), (2, 5)))),
        (("Am/G", ((4, 5), (3, 5), (1, 5), (2, 5))), ("Am/F#", ((4, 4), (3, 5), (1, 5), (2, 5)))),
        (("Fmaj7", ((4, 3), (3, 2), (1, 0), (2, 1))), ("G6", ((4, 5), (3, 4), (1, 0), (2, 3)))),
        (("Cmaj7", ((5, 3), (4, 2), (1, 0), (2, 0))), ("E/B", ((5, 2), (4, 2), (1, 0), (2, 0)))),
    ]
    measures: list[Measure] = []
    for number, (first, second) in enumerate(pairs, start=1):
        first_name, first_frets = first
        second_name, second_frets = second
        second_events = [
            event.model_copy(update={"beat": event.beat + 2.0})
            for event in _four_note_arpeggio(second_frets)
        ]
        measures.append(
            Measure(
                number=number,
                chords=[ChordAnno(beat=0, name=first_name), ChordAnno(beat=2, name=second_name)],
                events=_four_note_arpeggio(first_frets) + second_events,
                end_bar="final" if number == 4 else "single",
            )
        )
    diagram_names = ("Am", "Am/G#", "Am/G", "Am/F#", "Fmaj7", "G6", "Cmaj7", "E/B")
    diagram_specs = {
        "Am": {"base_fret": 5, "frets": [5, 5, 5, 7, "x", "x"], "fingers": [1, 1, 1, 3, None, None]},
        "Am/G": {"base_fret": 5, "frets": [5, 5, 5, 5, "x", "x"], "fingers": [1, 1, 1, 1, None, None]},
        "Am/F#": {"base_fret": 4, "frets": [5, 5, 5, 4, "x", "x"], "fingers": [2, 2, 2, 1, None, None]},
        "G6": {"base_fret": 1, "frets": [0, 3, 4, 5, "x", "x"], "fingers": [0, 1, 2, 3, None, None]},
    }
    diagrams = [
        ChordDiagram(name=name, **(diagram_specs.get(name) or DIAGRAM_LIBRARY[name]))
        for name in diagram_names
    ]
    return SheetDocument(
        version=1,
        header=_header(
            "Am Descending-Bass Chord Arpeggio",
            "A minor",
            artist="Chord Chart Study",
            credit="Transcribed from the supplied chord chart · Guitar Leaner",
        ),
        diagrams=diagrams,
        systems=[StaffSystem(time_signature=[4, 4], measures=measures)],
    )


SEED_SPECS: list[dict] = [
    {
        "title": "Am Descending-Bass Chord Arpeggio",
        "artist": "Chord Chart Study",
        "key": "A minor",
        "play": "A minor",
        "capo": 0,
        "tuning": "E A D G B E",
        "tags": ["exercise", "arpeggio", "descending bass", "A minor"],
        "build": chord_chart_arpeggio_document,
        "notes": [
            "每个和弦弹四个八分音符，保持高音声部连贯。",
            "前两小节只移动最低音，横按位置尽量保持稳定。",
        ],
    },
    {
        "title": "Open-Position Am Arpeggio Walk-Down",
        "artist": ARTIST,
        "key": "A minor",
        "play": "A minor",
        "capo": 0,
        "tuning": "E A D G B E",
        "tags": ["exercise", "arpeggio", "A minor"],
        "build": am_walkdown_document,
        "notes": [
            "Mute the sixth string on Am; let it ring when the bass walks to G, F-sharp, and F.",
            "Keep the Am shape still in the left hand; only the bass finger moves.",
        ],
    },
    {
        "title": "Twelve-Bar Blues in A",
        "artist": ARTIST,
        "key": "A",
        "play": "A",
        "capo": 0,
        "tuning": "E A D G B E",
        "tags": ["exercise", "blues", "shuffle"],
        "build": blues_document,
        "notes": [
            "Accent beats 2 and 4 so the shuffle does not flatten out.",
            "The bar-12 walk on the low E is optional; a plain E7 also works.",
        ],
    },
    {
        "title": "Open C Workshop — Strum and Arpeggio",
        "artist": ARTIST,
        "key": "C major",
        "play": "C major",
        "capo": 0,
        "tuning": "E A D G B E",
        "tags": ["exercise", "open chords", "C major"],
        "build": c_workshop_document,
        "notes": [
            "Mute the 6th string on C and Am to keep the bass tidy.",
            "Swap F for Fmaj7 (xx3210) until the barre feels comfortable.",
        ],
    },
    {
        "title": "开放把位 Em 分解练习",
        "artist": "练习谱工作坊",
        "key": "E小调",
        "play": "Em",
        "capo": 0,
        "tuning": "E A D G B E",
        "tags": ["练习", "分解", "E小调"],
        "build": em_workshop_document,
        "notes": [
            "分解时每个音的音量尽量均匀，换和弦时左手少挪动。",
            "扫弦手腕放松，后半拍的上拨轻轻带过即可。",
        ],
    },
]


def _apply_spec(tab: Tab, spec: dict, *, stamp_times: bool) -> None:
    document: SheetDocument = spec["build"]()
    now = utcnow()
    tab.title = spec["title"]
    tab.artist = spec["artist"]
    tab.key = spec["key"]
    tab.play = spec["play"]
    tab.capo = spec["capo"]
    tab.tuning = spec["tuning"]
    tab.tags = json.dumps(spec["tags"], ensure_ascii=False)
    tab.content = export_ascii(document)
    tab.document = document_to_json(document)
    if stamp_times:
        tab.created_at = now
        tab.updated_at = now
    else:
        tab.updated_at = now


def seed_if_empty(db: Session) -> int:
    """Insert the practice sheets when no tabs exist. Returns the number created."""
    if db.query(Tab).count() > 0:
        return 0

    created = 0
    for spec in SEED_SPECS:
        tab = Tab()
        _apply_spec(tab, spec, stamp_times=True)
        db.add(tab)
        db.flush()
        for text in spec["notes"]:
            db.add(Note(tab_id=tab.id, content=text, created_at=utcnow()))
        created += 1

    db.commit()
    return created


def ensure_official_seeds(db: Session) -> int:
    """Insert any official practice sheet that is missing, by title."""
    existing = {row[0] for row in db.query(Tab.title).all()}
    added = 0
    for spec in SEED_SPECS:
        if spec["title"] in existing:
            continue
        tab = Tab()
        _apply_spec(tab, spec, stamp_times=True)
        db.add(tab)
        db.flush()
        for text in spec["notes"]:
            db.add(Note(tab_id=tab.id, content=text, created_at=utcnow()))
        added += 1
    if added:
        db.commit()
    return added


def upgrade_known_seeds(db: Session) -> int:
    """Refresh official practice sheets to the structured document format.

    Existing user notes are kept. Official starter notes are replaced only when
    they still match the previous seed wording (or the current official wording).
    """
    updated = 0
    by_title = {spec["title"]: spec for spec in SEED_SPECS}
    tabs = db.query(Tab).all()
    for tab in tabs:
        spec = by_title.get(tab.title)
        if not spec:
            # Migrate any other ASCII-only row into a parsed document.
            if document_is_empty(document_from_unknown(tab.document)) and tab.content:
                from .parse_ascii import parse_ascii

                parsed = parse_ascii(
                    tab.content,
                    title=tab.title,
                    artist=tab.artist,
                    key=tab.key,
                    play=tab.play or tab.key,
                    capo=tab.capo,
                    tuning=tab.tuning,
                )
                tab.play = tab.play or tab.key
                tab.document = document_to_json(parsed)
                updated += 1
            continue
        _apply_spec(tab, spec, stamp_times=False)
        official = list(spec["notes"])
        existing = list(tab.notes or [])
        existing_texts = [note.content for note in existing]
        if existing_texts == official:
            pass
        elif set(existing_texts) <= (OLD_AM_NOTES | set(official)) and len(existing) <= 2:
            for note in list(existing):
                db.delete(note)
            db.flush()
            for text in official:
                db.add(Note(tab_id=tab.id, content=text, created_at=utcnow()))
        updated += 1
    if updated:
        db.commit()
    return updated
