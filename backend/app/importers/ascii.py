from __future__ import annotations

from ..document import SheetDocument
from ..parse_ascii import parse_ascii
from .common import apply_overrides, ascii_for, finalize_document, filename_stem
from .detect import _decode
from .result import ImportError, ImportResult


def import_ascii(data: bytes, filename: str, **overrides) -> ImportResult:
    text = _decode(data).strip()
    if not text:
        raise ImportError("谱面文件是空的。")
    title = overrides.get("title") or filename_stem(filename)
    document = parse_ascii(
        text,
        title=title,
        artist=overrides.get("artist") or "",
        key=overrides.get("key") or "",
        play=overrides.get("play") or "",
        capo=overrides.get("capo") if overrides.get("capo") is not None else 0,
        tuning=overrides.get("tuning") or "E A D G B E",
        credit=overrides.get("credit") or "",
    )
    apply_overrides(document, **{k: overrides.get(k) or "" for k in ("title", "artist", "key", "play", "tuning", "credit")}, capo=overrides.get("capo"))
    if overrides.get("title"):
        document.header.title = overrides["title"]
    finalize_document(document)
    content = text if text.endswith("\n") else text + "\n"
    if not document.systems:
        # Still store the text; the user may have pasted lyrics-only ASCII.
        warnings = ["这段文本里没有找到六线谱，已将原文保留为谱面文本。"]
    else:
        warnings = []
    return ImportResult(
        format="ascii",
        format_label="ASCII 六线谱",
        document=document,
        content=content or ascii_for(document),
        warnings=warnings,
        source_filename=filename,
    )
