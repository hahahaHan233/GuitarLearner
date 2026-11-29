"""API tests for tabs, notes, validation, search, and seeding."""

from __future__ import annotations

from app.database import SessionLocal
from app.seed import seed_if_empty


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "guitar-leaner"


def test_list_empty(client):
    response = client.get("/api/tabs")
    assert response.status_code == 200
    assert response.json() == []


def test_create_and_get_tab(client, sample_tab):
    created = client.post("/api/tabs", json=sample_tab)
    assert created.status_code == 201
    body = created.json()
    assert body["title"] == sample_tab["title"]
    assert body["artist"] == sample_tab["artist"]
    assert body["key"] == "G major"
    assert body["capo"] == 0
    assert body["tuning"] == "E A D G B E"
    assert body["tags"] == ["exercise", "draft"]
    assert body["content"].startswith("e |---3---|")
    assert body["note_count"] == 0
    assert "id" in body
    assert "created_at" in body
    assert body["created_at"].endswith("+00:00") or body["created_at"].endswith("Z")

    fetched = client.get(f"/api/tabs/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["title"] == sample_tab["title"]


def test_create_requires_title_and_content(client, sample_tab):
    missing_title = dict(sample_tab, title="  ")
    response = client.post("/api/tabs", json=missing_title)
    assert response.status_code == 422

    missing_content = dict(sample_tab, content="")
    response = client.post("/api/tabs", json=missing_content)
    assert response.status_code == 422


def test_capo_range_validation(client, sample_tab):
    response = client.post("/api/tabs", json=dict(sample_tab, capo=13))
    assert response.status_code == 422


def test_list_and_search(client, sample_tab):
    client.post("/api/tabs", json=sample_tab)
    client.post(
        "/api/tabs",
        json=dict(sample_tab, title="A-minor study", artist="Other Writer", key="A minor"),
    )

    all_tabs = client.get("/api/tabs")
    assert all_tabs.status_code == 200
    assert len(all_tabs.json()) == 2

    by_title = client.get("/api/tabs", params={"q": "minor"})
    assert by_title.status_code == 200
    assert len(by_title.json()) == 1
    assert by_title.json()[0]["title"] == "A-minor study"

    by_artist = client.get("/api/tabs", params={"q": "workshop"})
    assert by_artist.status_code == 200
    assert len(by_artist.json()) == 1
    assert by_artist.json()[0]["artist"] == "Workshop Draft"


def test_update_tab(client, sample_tab):
    tab_id = client.post("/api/tabs", json=sample_tab).json()["id"]
    updated = client.put(
        f"/api/tabs/{tab_id}",
        json={"title": "G-major revision", "capo": 2, "tags": ["revised"]},
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["title"] == "G-major revision"
    assert body["capo"] == 2
    assert body["tags"] == ["revised"]
    assert body["artist"] == sample_tab["artist"]
    assert body["content"] == sample_tab["content"]


def test_update_tab_with_full_document_payload(client, sample_tab):
    created = client.post("/api/tabs", json=sample_tab).json()
    payload = {
        field: created[field]
        for field in ("title", "artist", "key", "play", "capo", "tuning", "tags", "content", "document")
    }
    payload["title"] = "Saved from the edit form"

    updated = client.put(f"/api/tabs/{created['id']}", json=payload)

    assert updated.status_code == 200, updated.text
    body = updated.json()
    assert body["title"] == "Saved from the edit form"
    assert body["document"]["header"]["title"] == "Saved from the edit form"
    assert body["document"]["systems"] == created["document"]["systems"]


def test_delete_tab(client, sample_tab):
    tab_id = client.post("/api/tabs", json=sample_tab).json()["id"]
    deleted = client.delete(f"/api/tabs/{tab_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/tabs/{tab_id}").status_code == 404
    assert client.get("/api/tabs").json() == []


def test_missing_tab_is_404(client):
    assert client.get("/api/tabs/999").status_code == 404
    assert client.put("/api/tabs/999", json={"title": "Nope"}).status_code == 404
    assert client.delete("/api/tabs/999").status_code == 404
    assert client.get("/api/tabs/999/notes").status_code == 404
    assert client.post("/api/tabs/999/notes", json={"content": "hi"}).status_code == 404


def test_notes_lifecycle(client, sample_tab):
    tab_id = client.post("/api/tabs", json=sample_tab).json()["id"]

    empty = client.get(f"/api/tabs/{tab_id}/notes")
    assert empty.status_code == 200
    assert empty.json() == []

    created = client.post(f"/api/tabs/{tab_id}/notes", json={"content": "  Watch the muted string.  "})
    assert created.status_code == 201
    note = created.json()
    assert note["content"] == "Watch the muted string."
    assert note["tab_id"] == tab_id
    assert "created_at" in note

    listed = client.get(f"/api/tabs/{tab_id}/notes")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    sheet = client.get(f"/api/tabs/{tab_id}")
    assert sheet.json()["note_count"] == 1

    blank = client.post(f"/api/tabs/{tab_id}/notes", json={"content": "   "})
    assert blank.status_code == 422

    removed = client.delete(f"/api/notes/{note['id']}")
    assert removed.status_code == 204
    assert client.get(f"/api/tabs/{tab_id}/notes").json() == []
    assert client.get(f"/api/tabs/{tab_id}").json()["note_count"] == 0


def test_delete_missing_note_is_404(client):
    assert client.delete("/api/notes/999").status_code == 404


def test_deleting_tab_cascades_notes(client, sample_tab):
    tab_id = client.post("/api/tabs", json=sample_tab).json()["id"]
    note_id = client.post(f"/api/tabs/{tab_id}/notes", json={"content": "temporary"}).json()["id"]
    assert client.delete(f"/api/tabs/{tab_id}").status_code == 204
    assert client.delete(f"/api/notes/{note_id}").status_code == 404


def test_seed_populates_official_sheets_with_notes(client):
    db = SessionLocal()
    try:
        created = seed_if_empty(db)
        again = seed_if_empty(db)
    finally:
        db.close()

    assert created == 5
    assert again == 0

    tabs = client.get("/api/tabs").json()
    assert len(tabs) == 5
    titles = {tab["title"] for tab in tabs}
    assert "Open-Position Am Arpeggio Walk-Down" in titles
    assert "Twelve-Bar Blues in A" in titles
    assert "Open C Workshop — Strum and Arpeggio" in titles
    assert "开放把位 Em 分解练习" in titles
    assert "Am Descending-Bass Chord Arpeggio" in titles
    for tab in tabs:
        assert tab["note_count"] == 2
        notes = client.get(f"/api/tabs/{tab['id']}/notes").json()
        assert len(notes) == 2
        assert all(note["content"] for note in notes)
        # Seed sheets are original exercises, not commercial song transcriptions.
        blob = tab["content"] + tab["title"] + tab["artist"] + json_dumps(tab.get("document") or {})
        for banned in ("爱我别走", "Love Me Don't Go", "秘密", "中国曲谱网", "张震岳"):
            assert banned not in blob, f"{banned} found in {tab['title']}"


def test_create_parses_ascii_into_document(client, sample_tab):
    body = client.post("/api/tabs", json=sample_tab).json()
    document = body["document"]
    assert document["version"] == 1
    assert document["header"]["title"] == sample_tab["title"]
    assert document["header"]["key"] == "G major"
    assert body["play"] == "G major"
    systems = document["systems"]
    assert systems
    notes = [note for measure in systems[0]["measures"] for event in measure["events"] for note in event["notes"]]
    frets_by_string = {note["string"]: note["fret"] for note in notes}
    # G major open: e3 B0 G0 D0 A2 E3
    assert frets_by_string[1] == 3
    assert frets_by_string[6] == 3
    assert frets_by_string[5] == 2


def test_create_from_document_without_content(client):
    document = {
        "version": 1,
        "header": {
            "title": "Open G drill",
            "artist": "Workshop Draft",
            "key": "G major",
            "play": "G major",
            "capo": 0,
            "tuning": "E A D G B E",
            "credit": "Original practice study",
        },
        "diagrams": [
            {
                "name": "G",
                "base_fret": 1,
                "frets": [3, 0, 0, 0, 2, 3],
                "fingers": [4, 0, 0, 0, 2, 3],
            }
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
                "lines": [
                    {
                        "segments": [{"chord": "G", "text": "let every string speak"}],
                        "repeat": 2,
                    }
                ],
            }
        ],
    }
    created = client.post(
        "/api/tabs",
        json={
            "title": "Open G drill",
            "artist": "Workshop Draft",
            "key": "G major",
            "play": "G major",
            "document": document,
        },
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["content"].strip()
    assert body["document"]["diagrams"][0]["name"] == "G"
    assert body["document"]["systems"][0]["measures"][0]["events"][0]["notes"][0]["string"] == 1
    assert body["document"]["lyric_sections"][0]["label"] == "Drill"


def test_seed_documents_are_structured_and_original(client):
    from app.database import SessionLocal
    from app.seed import seed_if_empty

    db = SessionLocal()
    try:
        seed_if_empty(db)
    finally:
        db.close()

    tabs = client.get("/api/tabs").json()
    assert len(tabs) == 5
    for tab in tabs:
        document = tab["document"]
        assert document["systems"], tab["title"]
        assert document["diagrams"], tab["title"]
        first_measure = document["systems"][0]["measures"][0]
        assert first_measure["events"]
        assert first_measure["events"][0]["notes"]
        blob = tab["content"] + json_dumps(document)
        for banned in ("爱我别走", "Love Me Don't Go", "秘密", "中国曲谱网"):
            assert banned not in blob, f"{banned} found in {tab['title']}"


def test_imported_chord_chart_matches_image_positions(client):
    db = SessionLocal()
    try:
        seed_if_empty(db)
    finally:
        db.close()

    tabs = client.get("/api/tabs").json()
    chart = next(tab for tab in tabs if tab["title"] == "Am Descending-Bass Chord Arpeggio")
    measures = chart["document"]["systems"][0]["measures"]
    actual = [
        [(note["string"], note["fret"]) for event in measure["events"] for note in event["notes"]]
        for measure in measures
    ]
    assert actual == [
        [(4, 7), (3, 5), (1, 5), (2, 5), (4, 6), (3, 5), (1, 5), (2, 5)],
        [(4, 5), (3, 5), (1, 5), (2, 5), (4, 4), (3, 5), (1, 5), (2, 5)],
        [(4, 3), (3, 2), (1, 0), (2, 1), (4, 5), (3, 4), (1, 0), (2, 3)],
        [(5, 3), (4, 2), (1, 0), (2, 0), (5, 2), (4, 2), (1, 0), (2, 0)],
    ]
    diagrams = {item["name"]: item["frets"] for item in chart["document"]["diagrams"]}
    assert diagrams["G6"] == [0, 3, 4, 5, "x", "x"]


def json_dumps(value):
    import json

    return json.dumps(value, ensure_ascii=False)



def test_chinese_seed_is_original_practice(client):
    from app.database import SessionLocal
    from app.seed import seed_if_empty

    db = SessionLocal()
    try:
        seed_if_empty(db)
    finally:
        db.close()

    tabs = {tab["title"]: tab for tab in client.get("/api/tabs").json()}
    sheet = tabs["开放把位 Em 分解练习"]
    assert sheet["artist"] == "练习谱工作坊"
    assert sheet["key"] == "E小调"
    assert sheet["play"] == "Em"
    document = sheet["document"]
    assert document["header"]["credit"] == "练习谱 · Guitar Leaner"
    labels = [section["label"] for section in document["lyric_sections"]]
    assert "分解" in labels and "扫弦" in labels
    cues = " ".join(
        segment["text"]
        for section in document["lyric_sections"]
        for line in section["lines"]
        for segment in line["segments"]
    )
    assert "低音先出" in cues
    assert document["diagrams"] and document["systems"]
    blob = sheet["content"] + json_dumps(document)
    for banned in ("秘密", "张震岳", "爱我别走", "Love Me Don't Go", "中国曲谱网"):
        assert banned not in blob
