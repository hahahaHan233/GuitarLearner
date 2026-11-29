"""Build original (non-commercial) import fixtures. Run from this directory or as a module."""

from __future__ import annotations

import json
import zipfile
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parent

MUSICXML = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 3.1 Partwise//EN"
  "http://www.musicxml.org/dtds/partwise.dtd">
<score-partwise version="3.1">
  <work>
    <work-title>Open G Drill</work-title>
  </work>
  <identification>
    <creator type="composer">Practice Folio Exercises</creator>
  </identification>
  <part-list>
    <score-part id="P1">
      <part-name>Guitar</part-name>
    </score-part>
    <score-part id="P2">
      <part-name>Count-in</part-name>
    </score-part>
  </part-list>
  <part id="P1">
    <measure number="1">
      <attributes>
        <divisions>2</divisions>
        <key>
          <fifths>1</fifths>
          <mode>major</mode>
        </key>
        <time>
          <beats>4</beats>
          <beat-type>4</beat-type>
        </time>
        <clef>
          <sign>TAB</sign>
          <line>5</line>
        </clef>
        <staff-details>
          <staff-lines>6</staff-lines>
          <staff-tuning line="1"><tuning-step>E</tuning-step><tuning-octave>2</tuning-octave></staff-tuning>
          <staff-tuning line="2"><tuning-step>A</tuning-step><tuning-octave>2</tuning-octave></staff-tuning>
          <staff-tuning line="3"><tuning-step>D</tuning-step><tuning-octave>3</tuning-octave></staff-tuning>
          <staff-tuning line="4"><tuning-step>G</tuning-step><tuning-octave>3</tuning-octave></staff-tuning>
          <staff-tuning line="5"><tuning-step>B</tuning-step><tuning-octave>3</tuning-octave></staff-tuning>
          <staff-tuning line="6"><tuning-step>E</tuning-step><tuning-octave>4</tuning-octave></staff-tuning>
        </staff-details>
      </attributes>
      <harmony>
        <root><root-step>G</root-step></root>
        <kind>major</kind>
      </harmony>
      <note>
        <pitch><step>G</step><octave>2</octave></pitch>
        <duration>8</duration>
        <type>whole</type>
        <notations><technical><string>6</string><fret>3</fret></technical></notations>
      </note>
      <note>
        <chord/>
        <pitch><step>B</step><octave>2</octave></pitch>
        <duration>8</duration>
        <type>whole</type>
        <notations><technical><string>5</string><fret>2</fret></technical></notations>
      </note>
      <note>
        <chord/>
        <pitch><step>D</step><octave>3</octave></pitch>
        <duration>8</duration>
        <type>whole</type>
        <notations><technical><string>4</string><fret>0</fret></technical></notations>
      </note>
      <note>
        <chord/>
        <pitch><step>G</step><octave>3</octave></pitch>
        <duration>8</duration>
        <type>whole</type>
        <notations><technical><string>3</string><fret>0</fret></technical></notations>
      </note>
      <note>
        <chord/>
        <pitch><step>B</step><octave>3</octave></pitch>
        <duration>8</duration>
        <type>whole</type>
        <notations><technical><string>2</string><fret>0</fret></technical></notations>
      </note>
      <note>
        <chord/>
        <pitch><step>G</step><octave>4</octave></pitch>
        <duration>8</duration>
        <type>whole</type>
        <notations><technical><string>1</string><fret>3</fret></technical></notations>
        <lyric number="1"><syllabic>single</syllabic><text>hold</text></lyric>
      </note>
    </measure>
    <measure number="2">
      <note>
        <pitch><step>G</step><octave>2</octave></pitch>
        <duration>1</duration>
        <type>eighth</type>
        <notations><technical><string>6</string><fret>3</fret></technical></notations>
      </note>
      <note>
        <pitch><step>B</step><octave>2</octave></pitch>
        <duration>1</duration>
        <type>eighth</type>
        <notations><technical><string>5</string><fret>2</fret></technical></notations>
      </note>
      <note>
        <pitch><step>D</step><octave>3</octave></pitch>
        <duration>1</duration>
        <type>eighth</type>
        <notations><technical><string>4</string><fret>0</fret></technical></notations>
      </note>
      <note>
        <pitch><step>G</step><octave>3</octave></pitch>
        <duration>1</duration>
        <type>eighth</type>
        <notations><technical><string>3</string><fret>0</fret></technical></notations>
      </note>
      <note>
        <pitch><step>B</step><octave>3</octave></pitch>
        <duration>1</duration>
        <type>eighth</type>
        <notations><technical><string>2</string><fret>0</fret></technical></notations>
      </note>
      <note>
        <pitch><step>G</step><octave>4</octave></pitch>
        <duration>1</duration>
        <type>eighth</type>
        <notations><technical><string>1</string><fret>3</fret></technical></notations>
      </note>
      <note>
        <pitch><step>B</step><octave>3</octave></pitch>
        <duration>1</duration>
        <type>eighth</type>
        <notations><technical><string>2</string><fret>0</fret></technical></notations>
      </note>
      <note>
        <pitch><step>G</step><octave>3</octave></pitch>
        <duration>1</duration>
        <type>eighth</type>
        <notations><technical><string>3</string><fret>0</fret></technical></notations>
      </note>
      <barline location="right">
        <bar-style>light-heavy</bar-style>
      </barline>
    </measure>
  </part>
  <part id="P2">
    <measure number="1">
      <attributes>
        <divisions>1</divisions>
        <time><beats>4</beats><beat-type>4</beat-type></time>
      </attributes>
      <note><rest/><duration>4</duration><type>whole</type></note>
    </measure>
    <measure number="2">
      <note><rest/><duration>4</duration><type>whole</type></note>
    </measure>
  </part>
</score-partwise>
"""

CHORDPRO = """{title: Open G Warmup}
{artist: Practice Folio Exercises}
{key: G major}
{capo: 0}
{tuning: E A D G B E}
{define: G base-fret 1 frets 3 2 0 0 0 3 fingers 3 2 0 0 0 4}
{define: C base-fret 1 frets x 3 2 0 1 0 fingers x 3 2 0 1 0}
{define: D base-fret 1 frets x x 0 2 3 2 fingers x x 0 1 3 2}
{start_of_verse: Drill}
[G]let every string speak  [C]then lift to C
[D]walk back through D     [G]and rest on G
{end_of_verse}
{start_of_chorus: Strum cue}
G           C
open voicing, even stroke
{end_of_chorus}
"""

ASCII = """Open G Drill — Practice Folio Exercises

    G
e |-----3-----|
B |-----0-----|
G |-----0-----|
D |-----0-----|
A |-----2-----|
E |-----3-----|
"""

JSON_DOC = {
    "version": 1,
    "header": {
        "title": "Open G Drill",
        "artist": "Practice Folio Exercises",
        "key": "G major",
        "play": "G major",
        "capo": 0,
        "tuning": "E A D G B E",
        "credit": "Original practice study",
    },
    "diagrams": [
        {"name": "G", "base_fret": 1, "frets": [3, 0, 0, 0, 2, 3], "fingers": [4, 0, 0, 0, 2, 3]}
    ],
    "systems": [
        {
            "time_signature": [4, 4],
            "measures": [
                {
                    "number": 1,
                    "chords": [{"beat": 0, "name": "G"}],
                    "end_bar": "final",
                    "events": [
                        {
                            "beat": 0,
                            "duration": 4,
                            "notes": [
                                {"string": 1, "fret": 3},
                                {"string": 2, "fret": 0},
                                {"string": 3, "fret": 0},
                                {"string": 4, "fret": 0},
                                {"string": 5, "fret": 2},
                                {"string": 6, "fret": 3},
                            ],
                        }
                    ],
                }
            ],
        }
    ],
    "lyric_sections": [
        {
            "label": "Drill",
            "lines": [{"segments": [{"chord": "G", "text": "let every string speak"}], "repeat": 2}],
        }
    ],
}


def write_gp5() -> None:
    import guitarpro as gp

    song = gp.Song()
    song.title = "Open G Drill"
    song.artist = "Practice Folio Exercises"
    song.tab = "Original practice study"
    song.key = gp.KeySignature.GMajor

    first = song.measureHeaders[0]
    first.keySignature = gp.KeySignature.GMajor
    first.timeSignature.numerator = 4
    first.start = 960

    second = gp.MeasureHeader()
    second.number = 2
    second.start = 960 + 4 * 960
    second.keySignature = gp.KeySignature.GMajor
    second.timeSignature.numerator = 4
    song.measureHeaders.append(second)

    song.tracks.clear()
    guitar = gp.Track(song, name="Guitar")
    click = gp.Track(song, name="Count-in")
    song.tracks.append(guitar)
    song.tracks.append(click)

    if len(guitar.measures) != 2:
        raise RuntimeError(f"expected 2 guitar measures, got {len(guitar.measures)}")

    def clear(track):
        for measure in track.measures:
            for voice in measure.voices:
                voice.beats.clear()

    clear(guitar)
    clear(click)

    # Measure 1: whole-note open G shape
    voice = guitar.measures[0].voices[0]
    beat = gp.Beat(voice, status=gp.BeatStatus.normal)
    beat.start = guitar.measures[0].start
    beat.duration = gp.Duration(value=gp.Duration.whole)
    chord = gp.Chord(7)
    chord.name = "G"
    chord.firstFret = 1
    # index 1..6 = string 1 (high e) .. 6 (low E)
    chord.strings = [-1, 3, 0, 0, 0, 2, 3]
    beat.effect.chord = chord
    for string, fret in ((1, 3), (2, 0), (3, 0), (4, 0), (5, 2), (6, 3)):
        beat.notes.append(gp.Note(beat, value=fret, string=string, type=gp.NoteType.normal))
    voice.beats.append(beat)

    # Measure 2: eighth-note arpeggio, low to high and back
    voice2 = guitar.measures[1].voices[0]
    pattern = ((6, 3), (5, 2), (4, 0), (3, 0), (2, 0), (1, 3), (2, 0), (3, 0))
    start = guitar.measures[1].start
    eighth = 960 // 2
    for index, (string, fret) in enumerate(pattern):
        b = gp.Beat(voice2, status=gp.BeatStatus.normal)
        b.start = start + index * eighth
        b.duration = gp.Duration(value=gp.Duration.eighth)
        b.notes.append(gp.Note(b, value=fret, string=string, type=gp.NoteType.normal))
        voice2.beats.append(b)

    # Empty bars on the second track so the file is multi-track.
    for measure in click.measures:
        rest = gp.Beat(measure.voices[0], status=gp.BeatStatus.rest)
        rest.start = measure.start
        rest.duration = gp.Duration(value=gp.Duration.whole)
        measure.voices[0].beats.append(rest)

    path = ROOT / "open-g-drill.gp5"
    with path.open("wb") as handle:
        gp.write(song, handle, version=(5, 1, 0))

    # Round-trip check
    parsed = gp.parse(str(path))
    measures = parsed.tracks[0].measures
    if len(measures) != 2:
        raise RuntimeError(f"written GP5 re-parsed with {len(measures)} measures")
    notes_m2 = sum(len(b.notes) for v in measures[1].voices for b in v.beats)
    if notes_m2 != 8:
        raise RuntimeError(f"measure 2 should have 8 notes, got {notes_m2}")


def main() -> None:
    (ROOT / "open-g-drill.musicxml").write_text(MUSICXML, encoding="utf-8")
    (ROOT / "open-g-drill.xml").write_text(MUSICXML, encoding="utf-8")

    mxl = ROOT / "open-g-drill.mxl"
    with zipfile.ZipFile(mxl, "w") as archive:
        archive.writestr(
            "META-INF/container.xml",
            """<?xml version="1.0" encoding="UTF-8"?>
<container>
  <rootfiles>
    <rootfile full-path="score.xml"/>
  </rootfiles>
</container>
""",
        )
        archive.writestr("score.xml", MUSICXML)

    (ROOT / "open-g-warmup.cho").write_text(CHORDPRO, encoding="utf-8")
    (ROOT / "open-g-drill.txt").write_text(ASCII, encoding="utf-8")
    (ROOT / "open-g-drill.json").write_text(json.dumps(JSON_DOC, indent=2) + "\n", encoding="utf-8")

    # Unsupported / error fixtures (original, not commercial).
    (ROOT / "empty.txt").write_bytes(b"")
    (ROOT / "corrupt.gp5").write_bytes(b"this is not a guitar pro file\n")
    (ROOT / "corrupt.musicxml").write_text("<score-partwise><not-closed>", encoding="utf-8")
    (ROOT / "notes.pdf").write_bytes(b"%PDF-1.4\n% not a real score\n")

    # Minimal GP7-shaped zip so the importer can refuse it cleanly.
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("Content/score.gpif", "<GPIF></GPIF>")
    (ROOT / "open-g-drill.gp").write_bytes(buffer.getvalue())

    write_gp5()
    print("fixtures written to", ROOT)


if __name__ == "__main__":
    main()
