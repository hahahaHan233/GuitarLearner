# Guitar Leaner

A local practice folio for guitar tab sheets and a separate music-theory section: browse a library, paste or upload new sheets, and leave margin notes. The sheet page engraves a standard 6-line tablature staff (SVG) from structured JSON stored in SQLite. Built as a small FastAPI + Vue 3 app that runs on your machine. The app chrome is Simplified Chinese; stored sheet titles, artists, and lyrics are left as entered.

This repository stores original practice studies only. It does not ship copyrighted commercial tabs.

Import Guitar Pro 3–5 (`.gp3`, `.gp4`, `.gp5`, `.gpx`), MusicXML (`.musicxml`, `.xml`, `.mxl`), ChordPro (`.cho`, `.chopro`, `.crd`, `.pro`), ASCII tab (`.txt`, `.md`), or a Guitar Leaner JSON document. Guitar Pro 7/8 (`.gp`) and PDF/image files are not supported. Imports convert into the same structured document used to engrave the staff.

- Start the app: see [docs/STARTUP.md](docs/STARTUP.md)
- Architecture and tests: see [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)
