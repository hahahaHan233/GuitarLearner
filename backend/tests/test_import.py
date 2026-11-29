"""Tests for the multi-format import pipeline and POST /api/import."""

from __future__ import annotations

from pathlib import Path

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _upload(client, name: str, data: bytes | None = None, extra: dict | None = None, save: bool = False):
    payload = data if data is not None else (FIXTURES / name).read_bytes()
    form = {"save": "true" if save else "false"}
    if extra:
        form.update(extra)
    return client.post(
        "/api/import",
        files={"file": (name, payload)},
        data=form,
    )


def test_list_import_formats(client):
    response = client.get("/api/import/formats")
    assert response.status_code == 200
    body = response.json()
    ids = {item["id"] for item in body["formats"]}
    assert ids == {"ascii", "json", "guitar-pro", "musicxml", "chordpro"}
    for ext in (".gp5", ".gpx", ".musicxml", ".mxl", ".cho", ".txt", ".json"):
        assert ext in body["extensions"]
    deferred = {item["extension"] for item in body["deferred"]}
    assert ".gp" in deferred
    assert ".pdf" in deferred


def test_import_guitar_pro_preview(client):
    response = _upload(client, "open-g-drill.gp5")
    assert response.status_code == 200
    body = response.json()
    assert body["format"] == "guitar-pro"
    assert "Guitar Pro 5" in body["format_label"]
    assert body["tab"] is None
    assert body["document"]["header"]["title"] == "Open G Drill"
    assert body["document"]["header"]["artist"] == "Practice Folio Exercises"
    assert body["document"]["header"]["key"] == "G major"
    assert body["document"]["header"]["tuning"] == "E A D G B E"
    measures = [m for s in body["document"]["systems"] for m in s["measures"]]
    assert len(measures) == 2
    first = measures[0]["events"][0]
    assert first["beat"] == 0
    assert first["duration"] == 4
    frets = {(n["string"], n["fret"]) for n in first["notes"]}
    assert frets == {(1, 3), (2, 0), (3, 0), (4, 0), (5, 2), (6, 3)}
    assert measures[0]["chords"][0]["name"] == "G"
    assert body["document"]["diagrams"][0]["name"] == "G"
    assert body["track_name"] == "Guitar"
    assert "Guitar" in body["tracks"] and "Count-in" in body["tracks"]
    assert any("2 条音轨" in warning for warning in body["warnings"])
    assert body["dropped"]
    assert "e |" in body["content"] or "e|" in body["content"].replace(" ", "")
    assert client.get("/api/tabs").json() == []


def test_import_musicxml_and_mxl(client):
    xml = _upload(client, "open-g-drill.musicxml")
    mxl = _upload(client, "open-g-drill.mxl")
    assert xml.status_code == 200
    assert mxl.status_code == 200
    for body in (xml.json(), mxl.json()):
        assert body["format"] == "musicxml"
        assert body["document"]["header"]["title"] == "Open G Drill"
        assert body["document"]["header"]["key"] == "G major"
        measures = [m for s in body["document"]["systems"] for m in s["measures"]]
        assert len(measures) == 2
        assert len(measures[1]["events"]) == 8
        assert measures[1]["events"][0]["duration"] == 0.5
        assert measures[1]["events"][0]["notes"][0]["string"] == 6
        assert measures[1]["events"][0]["notes"][0]["fret"] == 3
        assert any(s["label"] == "Lyrics" for s in body["document"]["lyric_sections"])
        assert any("2 个分谱" in warning for warning in body["warnings"])


def test_import_chordpro(client):
    response = _upload(client, "open-g-warmup.cho")
    assert response.status_code == 200
    body = response.json()
    assert body["format"] == "chordpro"
    header = body["document"]["header"]
    assert header["title"] == "Open G Warmup"
    assert header["artist"] == "Practice Folio Exercises"
    assert header["key"] == "G major"
    names = [d["name"] for d in body["document"]["diagrams"]]
    assert names == ["G", "C", "D"]
    g = body["document"]["diagrams"][0]
    assert g["frets"] == [3, 0, 0, 0, 2, 3]
    labels = [s["label"] for s in body["document"]["lyric_sections"]]
    assert labels == ["Drill", "Strum cue"]
    first_line = body["document"]["lyric_sections"][0]["lines"][0]["segments"]
    assert any(seg["chord"] == "G" and "let every string" in seg["text"] for seg in first_line)
    assert body["document"]["systems"] == []
    assert any("没有谱表" in warning or "六线谱" in warning for warning in body["warnings"])


def test_import_ascii_and_json(client):
    ascii_res = _upload(client, "open-g-drill.txt")
    json_res = _upload(client, "open-g-drill.json")
    assert ascii_res.status_code == 200
    assert json_res.status_code == 200
    ascii_body = ascii_res.json()
    json_body = json_res.json()
    assert ascii_body["format"] == "ascii"
    assert json_body["format"] == "json"
    assert ascii_body["document"]["systems"]
    notes = ascii_body["document"]["systems"][0]["measures"][0]["events"][0]["notes"]
    assert {(n["string"], n["fret"]) for n in notes} == {(1, 3), (2, 0), (3, 0), (4, 0), (5, 2), (6, 3)}
    assert json_body["document"]["header"]["title"] == "Open G Drill"
    assert json_body["document"]["lyric_sections"][0]["label"] == "Drill"


def test_import_overrides_and_save(client):
    response = _upload(
        client,
        "open-g-drill.gp5",
        extra={"title": "Workshop G Drill", "artist": "Studio Notes", "key": "G", "tags": "exercise, import"},
        save=True,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["tab"] is not None
    tab = body["tab"]
    assert tab["title"] == "Workshop G Drill"
    assert tab["artist"] == "Studio Notes"
    assert tab["key"] == "G"
    assert tab["tags"] == ["exercise", "import"]
    assert tab["id"] >= 1
    fetched = client.get(f"/api/tabs/{tab['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["title"] == "Workshop G Drill"
    assert fetched.json()["document"]["systems"]


def test_save_without_title_when_file_has_none(client):
    # JSON with a blank title should 422 on save if the form also omits one.
    bare = {
        "version": 1,
        "header": {"title": "", "artist": "Practice Folio Exercises", "key": "C major"},
        "diagrams": [],
        "systems": [],
        "lyric_sections": [
            {"label": "Cue", "lines": [{"segments": [{"chord": "C", "text": "count in"}]}]}
        ],
    }
    import json

    # A nameless ".json" file has no stem, so the importer cannot invent a title.
    response = _upload(client, ".json", data=json.dumps(bare).encode(), save=True)
    assert response.status_code == 422
    assert "曲名" in response.json()["detail"]
    assert client.get("/api/tabs").json() == []


def test_empty_file(client):
    response = _upload(client, "empty.txt")
    assert response.status_code == 400
    assert "空" in response.json()["detail"]


def test_unsupported_type(client):
    response = _upload(client, "notes.pdf")
    assert response.status_code == 400
    assert "PDF" in response.json()["detail"]

    response = _upload(client, "solo.xyz", data=b"random binary \x00\x01")
    assert response.status_code == 400
    assert "不支持" in response.json()["detail"]


def test_guitar_pro_7_deferred(client):
    response = _upload(client, "open-g-drill.gp")
    assert response.status_code == 400
    detail = response.json()["detail"]
    assert "暂不支持" in detail
    assert ".gp5" in detail or "MusicXML" in detail


def test_corrupt_guitar_pro_and_musicxml(client):
    gp = _upload(client, "corrupt.gp5")
    assert gp.status_code == 400
    assert "Guitar Pro" in gp.json()["detail"]

    xml = _upload(client, "corrupt.musicxml")
    assert xml.status_code == 400
    assert "MusicXML" in xml.json()["detail"] or "XML" in xml.json()["detail"]


def test_invalid_capo_is_422(client):
    response = _upload(client, "open-g-drill.txt", extra={"capo": "99"})
    assert response.status_code == 422
    assert "变调夹" in response.json()["detail"]
