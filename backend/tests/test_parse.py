"""Tests for the ASCII tab parser and exporter, using original practice fragments only."""

from __future__ import annotations

from app.ascii_export import export_ascii
from app.document import document_from_unknown
from app.parse_ascii import parse_ascii


SAMPLE = """\
    G
e |---3---|
B |---0---|
G |---0---|
D |---0---|
A |---2---|
E |---3---|
"""

MULTI = """\
    A7              D7
e |-----0-----0---|-----------------|
B |-----2-----2---|-----1-----1-----|
G |-----0-----0---|-----2-----2-----|
D |-----2-----2---|-----0-----0-----|
A |-0-------------|---------------|
E |---------------|-----------------|
"""


def test_parse_single_g_chord_stack():
    document = parse_ascii(SAMPLE, title="G drill", key="G major")
    assert len(document.systems) == 1
    measure = document.systems[0].measures[0]
    strings = {note.string: note.fret for event in measure.events for note in event.notes}
    assert strings == {1: 3, 2: 0, 3: 0, 4: 0, 5: 2, 6: 3}
    assert measure.chords and measure.chords[0].name == "G"
    assert document.diagrams and document.diagrams[0].name == "G"


def test_parse_two_measures_and_chords():
    document = parse_ascii(MULTI, title="Shuffle fragment", key="A")
    measures = document.systems[0].measures
    assert len(measures) >= 2
    assert measures[0].chords[0].name == "A7"
    assert measures[1].chords[0].name == "D7"
    assert any(event.notes for event in measures[0].events)
    names = {diagram.name for diagram in document.diagrams}
    assert {"A7", "D7"} <= names


def test_export_round_trip_keeps_notes():
    document = parse_ascii(SAMPLE, title="G drill", key="G major")
    ascii_text = export_ascii(document)
    again = parse_ascii(ascii_text, title="G drill", key="G major")
    first = {(n.string, n.fret) for e in document.systems[0].measures[0].events for n in e.notes}
    second = {(n.string, n.fret) for e in again.systems[0].measures[0].events for n in e.notes}
    assert first == second


def test_document_from_empty_string():
    assert document_from_unknown("{}").systems == []
    assert document_from_unknown(None).version == 1


def test_parse_endpoint(client):
    response = client.post(
        "/api/parse",
        json={
            "title": "G drill",
            "key": "G major",
            "content": "e |---3---|\nB |---0---|\nG |---0---|\nD |---0---|\nA |---2---|\nE |---3---|",
        },
    )
    assert response.status_code == 200
    document = response.json()["document"]
    notes = [
        (n["string"], n["fret"])
        for m in document["systems"][0]["measures"]
        for e in m["events"]
        for n in e["notes"]
    ]
    assert (1, 3) in notes and (6, 3) in notes
