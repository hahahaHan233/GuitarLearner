"""API and seed tests for the independent music-theory section."""

from __future__ import annotations

from pathlib import Path

from app.seed_theory import ensure_theory_seeds, write_standalone_theory_db


def test_theory_index_empty_without_seed(client):
    response = client.get("/api/theory")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 0
    assert body["groups"]


def test_ensure_theory_seeds_and_index(client):
    from app.database import SessionLocal

    db = SessionLocal()
    try:
        added = ensure_theory_seeds(db)
        again = ensure_theory_seeds(db)
    finally:
        db.close()
    assert added == 16
    assert again == 0

    response = client.get("/api/theory")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 16
    categories = [group["category"] for group in body["groups"]]
    assert categories == [
        "major-scales",
        "solfege",
        "scale-path",
        "scales-up-down",
        "note-line",
    ]
    majors = body["groups"][0]
    assert majors["title"].startswith("12 个大调")
    assert "不限定" in majors["lede"]
    keys = [item["key_name"] for item in majors["items"]]
    assert keys == ["C", "D♭", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B"]
    assert all(item["has_svg"] for item in majors["items"])
    # List payload stays light: no inline SVG.
    assert "svg" not in majors["items"][0]
    # Theory is not mixed into the tab library.
    assert client.get("/api/tabs").json() == []


def test_theory_detail_and_svg(client):
    from app.database import SessionLocal

    db = SessionLocal()
    try:
        ensure_theory_seeds(db)
    finally:
        db.close()

    detail = client.get("/api/theory/major-c")
    assert detail.status_code == 200
    body = detail.json()
    assert body["slug"] == "major-c"
    assert body["title"].startswith("C 大调")
    assert body["category"] == "major-scales"
    assert body["key_name"] == "C"
    assert body["svg"].lstrip().startswith("<svg")
    assert "C 大调指板音阶顺序图" in body["svg"]

    svg = client.get("/api/theory/major-c/svg")
    assert svg.status_code == 200
    assert "svg" in svg.headers["content-type"]
    assert svg.text.lstrip().startswith("<svg")

    solfege = client.get("/api/theory/solfege-fretboard")
    assert solfege.status_code == 200
    assert "唱名" in solfege.json()["title"] or "唱名" in solfege.json()["summary"]

    missing = client.get("/api/theory/does-not-exist")
    assert missing.status_code == 404
    assert "乐理" in missing.json()["detail"]


def test_standalone_theory_db(client, tmp_path):
    from app.database import SessionLocal
    import sqlite3

    db = SessionLocal()
    try:
        ensure_theory_seeds(db)
        dest = tmp_path / "guitar-leaner-theory.db"
        write_standalone_theory_db(dest, db=db)
    finally:
        db.close()

    assert dest.is_file()
    assert dest.stat().st_size > 10_000
    conn = sqlite3.connect(dest)
    try:
        tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "theory_items" in tables
        assert "tabs" not in tables
        assert "notes" not in tables
        count = conn.execute("SELECT COUNT(*) FROM theory_items").fetchone()[0]
        assert count == 16
        slugs = [row[0] for row in conn.execute("SELECT slug FROM theory_items ORDER BY sort_order")]
        assert slugs[0] == "major-c"
        assert "solfege-fretboard" in slugs
        svg = conn.execute("SELECT svg FROM theory_items WHERE slug='major-c'").fetchone()[0]
        assert svg.lstrip().startswith("<svg")
    finally:
        conn.close()
