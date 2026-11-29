"""Unified file import: detect a format, convert to a sheet, optionally save."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..importers import ImportError, import_bytes, supported_extensions, supported_formats
from ..models import Tab, utcnow
from ..schemas import ImportFormatsOut, ImportOut
from ..serialize import tab_to_out, tags_to_str
from ..sheets import resolve_sheet

router = APIRouter(tags=["import"])


def _form_capo(value: str | None) -> int | None:
    if value is None or value == "":
        return None
    try:
        capo = int(value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="变调夹必须是 0 到 12 之间的整数。") from exc
    if capo < 0 or capo > 12:
        raise HTTPException(status_code=422, detail="变调夹必须是 0 到 12 之间的整数。")
    return capo


def _truthy(value: str | bool) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


@router.get("/api/import/formats", response_model=ImportFormatsOut)
def list_import_formats() -> ImportFormatsOut:
    return ImportFormatsOut(
        formats=supported_formats(),
        extensions=supported_extensions(),
        deferred=[
            {
                "extension": ".gp",
                "reason": "暂不支持 Guitar Pro 7/8（.gp）。请导出为 Guitar Pro 5（.gp5）或 MusicXML。",
            },
            {
                "extension": ".pdf",
                "reason": "暂不支持导入 PDF 或图片（OCR）。",
            },
        ],
    )


@router.post("/api/import", response_model=ImportOut)
async def import_file(
    file: UploadFile = File(...),
    save: str = Form("false"),
    title: str = Form(""),
    artist: str = Form(""),
    key: str = Form(""),
    play: str = Form(""),
    capo: str | None = Form(None),
    tuning: str = Form(""),
    credit: str = Form(""),
    tags: str = Form(""),
    db: Session = Depends(get_db),
) -> ImportOut:
    filename = file.filename or "upload"
    data = await file.read()
    overrides = {
        "title": (title or "").strip(),
        "artist": (artist or "").strip(),
        "key": (key or "").strip(),
        "play": (play or "").strip(),
        "capo": _form_capo(capo),
        "tuning": (tuning or "").strip(),
        "credit": (credit or "").strip(),
    }
    try:
        result = import_bytes(data, filename, **overrides)
    except ImportError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    header = result.document.header
    payload = ImportOut(
        format=result.format,
        format_label=result.format_label,
        filename=filename,
        warnings=result.warnings,
        dropped=result.dropped,
        tracks=result.tracks,
        track_name=result.track_name,
        content=result.content,
        document=result.document,
    )

    if not _truthy(save):
        return payload

    resolved_title = overrides["title"] or header.title
    if not resolved_title:
        raise HTTPException(status_code=422, detail="保存曲谱需要填写曲名。")
    resolved_artist = overrides["artist"] or header.artist or "Unknown"
    resolved_key = overrides["key"] or header.key or "C major"
    resolved_play = overrides["play"] or header.play or resolved_key
    resolved_capo = header.capo if overrides["capo"] is None else overrides["capo"]
    resolved_tuning = overrides["tuning"] or header.tuning or "E A D G B E"
    resolved_credit = overrides["credit"] or header.credit

    play_value, content, document_json, _doc = resolve_sheet(
        title=resolved_title,
        artist=resolved_artist,
        key=resolved_key,
        play=resolved_play,
        capo=resolved_capo,
        tuning=resolved_tuning,
        content=result.content,
        document=result.document,
        content_provided=True,
        document_provided=True,
        credit=resolved_credit,
    )
    tag_list = [part.strip() for part in (tags or "").split(",") if part.strip()]
    now = utcnow()
    tab = Tab(
        title=resolved_title,
        artist=resolved_artist,
        key=resolved_key,
        play=play_value,
        capo=resolved_capo,
        tuning=resolved_tuning,
        tags=tags_to_str(tag_list),
        content=content,
        document=document_json,
        created_at=now,
        updated_at=now,
    )
    db.add(tab)
    db.commit()
    db.refresh(tab)
    payload.tab = tab_to_out(tab)
    return payload
