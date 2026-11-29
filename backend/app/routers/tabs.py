"""Tab sheet routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import Tab, utcnow
from ..schemas import TabCreate, TabOut, TabUpdate
from ..serialize import tab_to_out, tags_to_str
from ..sheets import resolve_sheet

router = APIRouter(prefix="/api/tabs", tags=["tabs"])


def _get_tab_or_404(db: Session, tab_id: int) -> Tab:
    tab = db.scalars(
        select(Tab).options(selectinload(Tab.notes)).where(Tab.id == tab_id)
    ).first()
    if tab is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="找不到这张曲谱")
    return tab


@router.get("", response_model=list[TabOut])
def list_tabs(
    q: str | None = Query(default=None, description="Search title or artist"),
    db: Session = Depends(get_db),
) -> list[TabOut]:
    stmt = select(Tab).options(selectinload(Tab.notes)).order_by(Tab.created_at.desc(), Tab.id.desc())
    needle = (q or "").strip()
    if needle:
        pattern = f"%{needle.lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(Tab.title).like(pattern),
                func.lower(Tab.artist).like(pattern),
            )
        )
    tabs = db.scalars(stmt).all()
    return [tab_to_out(tab) for tab in tabs]


@router.post("", response_model=TabOut, status_code=status.HTTP_201_CREATED)
def create_tab(payload: TabCreate, db: Session = Depends(get_db)) -> TabOut:
    play, content, document_json, _doc = resolve_sheet(
        title=payload.title,
        artist=payload.artist,
        key=payload.key,
        play=payload.play,
        capo=payload.capo,
        tuning=payload.tuning,
        content=payload.content,
        document=payload.document,
        content_provided=True,
        document_provided=True,
        credit=payload.document.header.credit if payload.document else "",
    )
    now = utcnow()
    tab = Tab(
        title=payload.title,
        artist=payload.artist,
        key=payload.key,
        play=play,
        capo=payload.capo,
        tuning=payload.tuning,
        tags=tags_to_str(payload.tags),
        content=content,
        document=document_json,
        created_at=now,
        updated_at=now,
    )
    db.add(tab)
    db.commit()
    db.refresh(tab)
    tab = _get_tab_or_404(db, tab.id)
    return tab_to_out(tab)


@router.get("/{tab_id}", response_model=TabOut)
def get_tab(tab_id: int, db: Session = Depends(get_db)) -> TabOut:
    return tab_to_out(_get_tab_or_404(db, tab_id))


@router.put("/{tab_id}", response_model=TabOut)
def update_tab(tab_id: int, payload: TabUpdate, db: Session = Depends(get_db)) -> TabOut:
    tab = _get_tab_or_404(db, tab_id)
    # Keep nested Pydantic models intact. model_dump() turns SheetDocument into
    # a dict, which made full-form saves fail when reading its header below.
    data = {field: getattr(payload, field) for field in payload.model_fields_set}
    if "tags" in data:
        tab.tags = tags_to_str(data.pop("tags"))

    provided_content = "content" in data
    provided_document = "document" in data
    if "title" in data:
        tab.title = data.pop("title")
    if "artist" in data:
        tab.artist = data.pop("artist")
    if "key" in data:
        tab.key = data.pop("key")
    if "play" in data:
        tab.play = data.pop("play") or tab.play
    if "capo" in data:
        tab.capo = data.pop("capo")
    if "tuning" in data:
        tab.tuning = data.pop("tuning")
    incoming_content = data.pop("content", None)
    incoming_document = data.pop("document", None)
    for field, value in data.items():
        setattr(tab, field, value)

    credit = None
    if incoming_document is not None:
        credit = incoming_document.header.credit
    play, content, document_json, _doc = resolve_sheet(
        title=tab.title,
        artist=tab.artist,
        key=tab.key,
        play=tab.play,
        capo=tab.capo,
        tuning=tab.tuning,
        content=incoming_content if provided_content else tab.content,
        document=incoming_document if provided_document else None,
        existing_content=tab.content,
        existing_document=tab.document,
        content_provided=provided_content,
        document_provided=provided_document,
        credit=credit,
    )
    tab.play = play
    tab.content = content
    tab.document = document_json
    tab.updated_at = utcnow()
    db.commit()
    return tab_to_out(_get_tab_or_404(db, tab.id))


@router.delete("/{tab_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tab(tab_id: int, db: Session = Depends(get_db)) -> None:
    tab = _get_tab_or_404(db, tab_id)
    db.delete(tab)
    db.commit()
