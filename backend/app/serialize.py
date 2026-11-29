"""Helpers for converting models into response schemas."""

from __future__ import annotations

import json

from .document import document_from_unknown
from .models import Note, Tab, TheoryItem
from .schemas import NoteOut, TabOut, TheoryItemOut, TheoryItemSummary


def tags_to_str(tags: list[str]) -> str:
    return json.dumps(tags, ensure_ascii=False)


def tags_from_str(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        value = json.loads(raw)
        if isinstance(value, list):
            return [str(item) for item in value]
    except json.JSONDecodeError:
        return [part.strip() for part in raw.split(",") if part.strip()]
    return []


def tab_to_out(tab: Tab) -> TabOut:
    note_count = len(tab.notes) if tab.notes is not None else 0
    return TabOut(
        id=tab.id,
        title=tab.title,
        artist=tab.artist,
        key=tab.key,
        play=tab.play or tab.key,
        capo=tab.capo,
        tuning=tab.tuning,
        tags=tags_from_str(tab.tags),
        content=tab.content,
        document=document_from_unknown(tab.document),
        created_at=tab.created_at,
        updated_at=tab.updated_at,
        note_count=note_count,
    )


def note_to_out(note: Note) -> NoteOut:
    return NoteOut.model_validate(note)



def theory_to_summary(item: TheoryItem) -> TheoryItemSummary:
    return TheoryItemSummary(
        id=item.id,
        slug=item.slug,
        title=item.title,
        category=item.category,
        summary=item.summary,
        key_name=item.key_name,
        sort_order=item.sort_order,
        tags=tags_from_str(item.tags),
        has_svg=bool((item.svg or "").strip()),
    )


def theory_to_out(item: TheoryItem, *, include_svg: bool = True) -> TheoryItemOut:
    return TheoryItemOut(
        id=item.id,
        slug=item.slug,
        title=item.title,
        category=item.category,
        summary=item.summary,
        body=item.body,
        svg=item.svg if include_svg else "",
        key_name=item.key_name,
        sort_order=item.sort_order,
        tags=tags_from_str(item.tags),
    )
