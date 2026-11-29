"""Create and update helpers that keep ASCII content and structured documents in sync."""

from __future__ import annotations

from .ascii_export import export_ascii
from .document import SheetDocument, document_from_unknown, document_is_empty, document_to_json, sync_header
from .parse_ascii import parse_ascii


def resolve_sheet(
    *,
    title: str,
    artist: str,
    key: str,
    play: str | None,
    capo: int,
    tuning: str,
    content: str | None,
    document: SheetDocument | None,
    existing_content: str = "",
    existing_document: str | SheetDocument | None = None,
    content_provided: bool = True,
    document_provided: bool = True,
    credit: str | None = None,
) -> tuple[str, str, str, SheetDocument]:
    """Return (play, content, document_json, document)."""
    resolved_play = (play or "").strip() or key

    current = None
    if existing_document:
        loaded = document_from_unknown(existing_document)
        if not document_is_empty(loaded):
            current = loaded

    resolved: SheetDocument | None = None
    if document_provided and document is not None and not document_is_empty(document):
        resolved = document
    elif content_provided and content:
        resolved = parse_ascii(
            content,
            title=title,
            artist=artist,
            key=key,
            play=resolved_play,
            capo=capo,
            tuning=tuning,
            credit=credit or (current.header.credit if current else ""),
        )
    elif current is not None:
        resolved = current
    elif content or existing_content:
        resolved = parse_ascii(
            content or existing_content,
            title=title,
            artist=artist,
            key=key,
            play=resolved_play,
            capo=capo,
            tuning=tuning,
            credit=credit or "",
        )
    else:
        resolved = SheetDocument()

    if credit is None and current is not None and current.header.credit:
        credit = current.header.credit
    sync_header(
        resolved,
        title=title,
        artist=artist,
        key=key,
        play=resolved_play,
        capo=capo,
        tuning=tuning,
        credit=credit,
    )

    if content_provided and content is not None:
        resolved_content = content
    elif existing_content:
        resolved_content = existing_content
    else:
        resolved_content = export_ascii(resolved)

    if not resolved_content.strip() and not document_is_empty(resolved):
        resolved_content = export_ascii(resolved)

    return resolved_play, resolved_content, document_to_json(resolved), resolved
