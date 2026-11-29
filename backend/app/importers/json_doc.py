from __future__ import annotations

import json

from pydantic import ValidationError

from ..document import SheetDocument, document_from_unknown, document_is_empty
from .common import apply_overrides, ascii_for, finalize_document, filename_stem
from .detect import _decode
from .result import ImportError, ImportResult


def import_json(data: bytes, filename: str, **overrides) -> ImportResult:
    text = _decode(data).strip()
    if not text:
        raise ImportError("JSON 文件是空的。")
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ImportError(f"无法读取这个 JSON 文件：{exc.msg}。") from exc

    content = ""
    try:
        if isinstance(payload, dict) and "document" in payload and isinstance(payload["document"], dict):
            document = document_from_unknown(payload["document"])
            raw_content = payload.get("content")
            if isinstance(raw_content, str):
                content = raw_content
            header = payload if "title" in payload else {}
            if not overrides.get("title") and isinstance(header.get("title"), str):
                overrides = {**overrides, "title": header["title"]}
        else:
            document = document_from_unknown(payload)
    except (ValidationError, ValueError, TypeError) as exc:
        raise ImportError("这个 JSON 文件不是有效的 Guitar Leaner 曲谱。") from exc

    if document_is_empty(document) and not content.strip():
        raise ImportError("这个 JSON 文件不是 Guitar Leaner 曲谱。")

    if not document.header.title:
        document.header.title = filename_stem(filename)
    apply_overrides(
        document,
        title=overrides.get("title") or "",
        artist=overrides.get("artist") or "",
        key=overrides.get("key") or "",
        play=overrides.get("play") or "",
        capo=overrides.get("capo"),
        tuning=overrides.get("tuning") or "",
        credit=overrides.get("credit") or "",
    )
    finalize_document(document, attach_diagrams=not document.diagrams)
    return ImportResult(
        format="json",
        format_label="Guitar Leaner JSON",
        document=document,
        content=content or ascii_for(document),
        source_filename=filename,
    )
