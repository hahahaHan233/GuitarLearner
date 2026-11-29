# Development notes

The user-facing UI chrome is Simplified Chinese (`zh-Hans`). Stored sheet titles, artists, lyrics, and other document content are left as entered.

## Architecture

```
guitar-tab-app/
  backend/                 FastAPI + SQLAlchemy + SQLite
    app/main.py            App, CORS, lifespan (init, seed, upgrade), POST /api/parse, import routes
    app/database.py        Engine, session, and additive schema migration
    app/models.py          Tab, Note
    app/document.py        Structured sheet document (Pydantic)
    app/parse_ascii.py     ASCII six-line tab → document
    app/ascii_export.py    Document → ASCII tab
    app/importers/         Format registry (ASCII, JSON, Guitar Pro, MusicXML, ChordPro)
    app/sheets.py          Keeps content and document in sync on write
    app/schemas.py         Request/response models
    app/seed.py            Original practice sheets (structured)
    app/routers/           /api/tabs, /api/notes, /api/import, and /api/theory
    theory_assets/         Official theory SVGs used when seeding
    data/tabs.db           Persistent SQLite file
    tests/                 pytest + httpx TestClient
  frontend/                Vue 3 + Vite + Vue Router (Composition API)
    src/views/             Library, engraved sheet, add/edit form
    src/components/        SheetPage, TabStaff (SVG), ChordDiagram, LyricChart
    src/notation.js        Beaming, rests, duration helpers
    src/api.js             fetch wrappers against /api
  docs/                    This folder
  scripts/                 Windows CMD and Unix launchers
  preview/                 Screenshot previews of the UI
```

The Vite dev server proxies `/api` to `http://127.0.0.1:8000`. CORS is also enabled for the Vite origins (`http://127.0.0.1:5173`, `http://localhost:5173`, and the next two ports) so a direct API call still works during local development.

## Data model

**Tab** — `id`, `title`, `artist`, `key`, `play` (defaults to the key), `capo` (0–12), `tuning`, `tags` (JSON list stored as text), `content` (ASCII tab text, kept for ingest and export), `document` (JSON text of the structured sheet), `created_at`, `updated_at`.

**Note** — `id`, `tab_id` (FK, cascade delete), `content`, `created_at`. Notes belong to one sheet and are unchanged by the engraving work.

Timestamps are stored in UTC and displayed in the UI as Asia/Shanghai local time.

On startup, `migrate_schema()` adds `play` and `document` if a older database is missing them. Official practice sheets are then upgraded in place (user notes are kept).

## Structured document shape

`document` is versioned JSON. String 1 is high e, string 6 is low E. `beat` is 0-based within the bar; `duration` is in beats (0.5 = eighth, 1 = quarter, 1.5 = dotted quarter, 2 = half, 4 = whole). Diagram `frets` also run string 1 → 6; `"x"` mutes a string, `0` is open, and `base_fret` is the leftmost fret shown (1 means the nut).

A short original example (not a commercial song):

```json
{
  "version": 1,
  "header": {
    "title": "Open G drill",
    "artist": "Practice Folio Exercises",
    "key": "G major",
    "play": "G major",
    "capo": 0,
    "tuning": "E A D G B E",
    "credit": "Original practice study · Guitar Leaner"
  },
  "diagrams": [
    { "name": "G", "base_fret": 1, "frets": [3, 0, 0, 0, 2, 3], "fingers": [4, 0, 0, 0, 2, 3] }
  ],
  "systems": [
    {
      "time_signature": [4, 4],
      "measures": [
        {
          "number": 1,
          "chords": [{ "beat": 0, "name": "G" }],
          "end_bar": "final",
          "events": [
            {
              "beat": 0,
              "duration": 4,
              "notes": [
                { "string": 1, "fret": 3 },
                { "string": 2, "fret": 0 },
                { "string": 3, "fret": 0 },
                { "string": 4, "fret": 0 },
                { "string": 5, "fret": 2 },
                { "string": 6, "fret": 3 }
              ]
            }
          ]
        }
      ]
    }
  ],
  "lyric_sections": [
    {
      "label": "Drill",
      "mark": null,
      "lines": [
        { "segments": [{ "chord": "G", "text": "let every string speak" }], "repeat": 2, "mark": null }
      ]
    }
  ]
}
```

The frontend engraves this as a typeset page: centered title and artist, KEY / PLAY on the right, a row of chord diagrams, SVG 6-line tablature with a TAB clef, 4/4 time signature, barlines, measure numbers, fret figures on the strings, rhythm stems/beams under the staff, then lyric/chord rows with repeats and rehearsal marks.

Published commercial arrangements are not stored or rendered as seed content. The layout of a printed Chinese lead sheet was used as a typographic reference only.

Official seeds are four original exercises: the Am walk-down, the 12-bar blues in A, the open C workshop, and a Chinese-language open-position Em study titled 开放把位 Em 分解练习 (artist 练习谱工作坊, credit 练习谱 · Guitar Leaner). It is not a transcription of a commercial song. Missing official titles are inserted on startup by `ensure_official_seeds`.

## Chinese typography

The engraved plate is designed for mixed Latin and Simplified Chinese:

- Display/body stacks keep Fraunces and Source Serif 4 for Latin, then fall through to **Noto Serif SC** (Google Fonts; Source Han Serif), with **Noto Serif CJK SC** / Source Han Serif SC as local fallbacks.
- UI/meta uses Source Sans 3, then **Noto Sans SC** / Noto Sans CJK SC.
- `font-synthesis: none` prevents faux-italic CJK next to real Fraunces italics. Chord symbols and TAB glyphs stay Latin.
- A plate is marked `lang="zh-Hans"` when the title, artist, credit, or lyric cues contain CJK. Chinese plates use 调弦 / 变调夹 on the left, keep the published-sheet KEY / PLAY labels on the right, and wrap section names in 《》 rather than [].


## API

All endpoints return JSON (deletes return `204` with an empty body). Invalid input returns `422`. Missing rows return `404`.

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/health` | Liveness |
| GET | `/api/tabs` | List sheets, newest first. `?q=` searches title or artist (case-insensitive) |
| POST | `/api/tabs` | Create a sheet from ASCII `content` and/or a structured `document` |
| GET | `/api/tabs/{id}` | Fetch one sheet, including `document` and `content` |
| PUT | `/api/tabs/{id}` | Partial update of metadata, ASCII, and/or document |
| DELETE | `/api/tabs/{id}` | Delete a sheet and its notes |
| POST | `/api/parse` | Parse ASCII tab text and return a structured `document` (no write) |
| GET | `/api/import/formats` | Supported import formats, extensions, and deferred types |
| GET | `/api/theory` | Music-theory index, grouped, without inline SVG |
| GET | `/api/theory/{slug}` | One theory article, including the SVG markup |
| GET | `/api/theory/{slug}/svg` | The article SVG as `image/svg+xml` |
| POST | `/api/import` | Multipart file import: detect, convert, preview, or save |
| GET | `/api/tabs/{id}/notes` | List notes, oldest first |
| POST | `/api/tabs/{id}/notes` | Add a plain-text note |
| DELETE | `/api/notes/{id}` | Delete a note |

Create requires a title and either non-empty `content` or a non-empty `document`. If only ASCII is sent, the server parses it into `document` and attaches chord diagrams from a small open-position library when the names are known. If only a document is sent, ASCII `content` is generated. `play` defaults to `key`.

## Ingest

`POST /api/import` is the unified import path. Send a multipart file plus optional form fields (`title`, `artist`, `key`, `play`, `capo`, `tuning`, `credit`, `tags`). `save` defaults to `false` (dry-run preview). `save=true` creates a sheet through `resolve_sheet` and returns the new tab in the same payload. Missing title on save returns `422`. Empty, unsupported, or unreadable files return `400` with a clear message.

The add/edit form’s file picker accepts these types, shows the detected format, and previews the engraved staff (or lyric chart) before you save. Paste-ASCII and the JSON editor remain. **Parse into staff** still calls `POST /api/parse` for text already in the box.

Supported formats, all converted into the existing `SheetDocument` JSON (and generated or preserved ASCII `content`):

- **ASCII tab** — `.txt`, `.md` (six-line `e| B| G| D| A| E|` or `1`–`6` staves). Rhythm is inferred on a 16th-note grid.
- **Guitar Leaner JSON** — `.json`, either a bare `SheetDocument` or a wrapper with `document` and optional `content`.
- **Guitar Pro 3–5 / GPX** — `.gp3`, `.gp4`, `.gp5`, `.gpx`, via [pyguitarpro](https://pypi.org/project/pyguitarpro/) 0.11. **Guitar Pro 7/8 (`.gp`)** is detected and rejected with a message asking for a `.gp5` or MusicXML export. Do not treat a `.gp` refusal as a successful import.
- **MusicXML** — `.musicxml`, `.xml`, and compressed `.mxl`.
- **ChordPro** — `.cho`, `.chopro`, `.crd`, `.pro`, and chord-over-lyric text that is clearly ChordPro (`{title:…}`, `[C]lyric`). ChordPro `{define}` fret lists are low-E first and are reversed to match the document (string 1 = high e).

PDF and image OCR are not supported.

For Guitar Pro and MusicXML files with several tracks, the importer picks the first six-string guitar (or tablature) track that has string/fret data; if none, the first track that has fret data. The response lists every track name and a warning naming the one that was used.

Mapped when present: measures, time signature, string (1 = high e … 6 = low E), fret, duration/beat, chord names, diagrams, lyric sections, and simple barline styles already in the document (`single`, `double`, `final`). Repeat close bars are stored as `double`. Dropped: dynamics, bends/slides/harmonics and other playing effects, standard-notation staves, playback (tempo, mixes), and complex jump/repeat flows (coda, segno, alternate endings). Those omissions are listed in the import result as `dropped`.

## Notes

On a sheet page, notes are listed under the engraved plate. Adding a note `POST`s to `/api/tabs/{id}/notes`. Deleting a note calls `DELETE /api/notes/{id}` after a confirm dialog. Everything persists in SQLite.

## Running tests

From `backend/`, with the virtualenv active:

```bash
cd backend
source .venv/bin/activate    # Windows: .venv\Scripts\activate
python -m pytest -q
```

Tests use a temporary SQLite file (`TAB_DB_PATH`) and set `TAB_SKIP_SEED=1` so each case starts empty. Seeding is checked by calling `seed_if_empty` directly. It is idempotent: a second call does nothing if sheets already exist.

Frontend production build:

```bash
cd frontend
npm run build
```


## Theory knowledge base

The 乐理 section is independent of the tab library. Items live in `theory_items`, not in `tabs` / `notes`. Official diagrams (12 major-scale fretboards, a solfege map, an F-major path, major scales up/down, and a note/semitone line) are seeded on startup by `ensure_theory_seeds`, which reads SVG files from `backend/theory_assets/` and stores the markup in the table so the data is self-contained.

| Column | Purpose |
|--------|---------|
| `id` | Integer primary key |
| `slug` | Stable URL key, unique (`major-c`, `solfege-fretboard`, …) |
| `title` | Display title |
| `category` | `major-scales`, `solfege`, `scale-path`, `scales-up-down`, or `note-line` |
| `summary` | Short lede |
| `body` | Longer explanation |
| `svg` | Full SVG document (UTF-8 text) |
| `key_name` | `C`, `D♭`, `F♯`, … when the article is a single key; otherwise empty |
| `sort_order` | Display order |
| `tags` | JSON list stored as text |
| `created_at`, `updated_at` | UTC timestamps |

A downloadable copy with only this table (no songs) can be written with `write_standalone_theory_db`. The checked-in export is `preview/guitar-leaner-theory.db`.

## Known limitations

- Single local user; no accounts, auth, or sharing.
- ASCII parsing infers rhythm from column spacing and a 16th-note grid. Hand-authored documents (including the seed sheets) are more precise than a first-pass parse.
- The SVG staff is tablature with rhythm, not a full standard-notation engraving engine (no pitch clef, no playback).
- Guitar Pro 7/8 (`.gp`) import is not supported yet. PDF and image import are out of scope.
- Guitar Pro and MusicXML imports drop effects, dynamics, standard-notation staves, playback, and complex jump/repeat flows.
- The chord-diagram library covers common open-position shapes; unknown names are omitted from the diagram row unless you add them to the document.
- Tags are free-text labels, not a controlled vocabulary.
- Search is a simple substring match on title and artist, not full-text search of tab content.
- The seed sheets are original exercises for local demos. Do not paste copyrighted commercial tabs into the library if you intend to share the database.
