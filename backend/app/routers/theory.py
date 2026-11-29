"""Music-theory knowledge base (independent of the tab library)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import TheoryItem
from ..schemas import TheoryGroupOut, TheoryIndexOut, TheoryItemOut
from ..seed_theory import THEORY_GROUPS
from ..serialize import theory_to_out, theory_to_summary

router = APIRouter(prefix="/api/theory", tags=["theory"])


def _ordered(db: Session) -> list[TheoryItem]:
    return list(
        db.scalars(
            select(TheoryItem).order_by(TheoryItem.sort_order.asc(), TheoryItem.id.asc())
        ).all()
    )


@router.get("", response_model=TheoryIndexOut)
def list_theory(db: Session = Depends(get_db)) -> TheoryIndexOut:
    items = _ordered(db)
    by_cat: dict[str, list[TheoryItem]] = {}
    for item in items:
        by_cat.setdefault(item.category, []).append(item)
    groups: list[TheoryGroupOut] = []
    seen: set[str] = set()
    for meta in THEORY_GROUPS:
        category = meta["category"]
        seen.add(category)
        groups.append(
            TheoryGroupOut(
                category=category,
                title=meta["title"],
                lede=meta["lede"],
                items=[theory_to_summary(item) for item in by_cat.get(category, [])],
            )
        )
    for category, rows in by_cat.items():
        if category in seen:
            continue
        groups.append(
            TheoryGroupOut(
                category=category,
                title=category,
                items=[theory_to_summary(item) for item in rows],
            )
        )
    return TheoryIndexOut(groups=groups, total=len(items))


@router.get("/{slug}", response_model=TheoryItemOut)
def get_theory(slug: str, db: Session = Depends(get_db)) -> TheoryItemOut:
    item = db.scalars(select(TheoryItem).where(TheoryItem.slug == slug)).first()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="找不到这篇乐理内容")
    return theory_to_out(item)


@router.get("/{slug}/svg")
def get_theory_svg(slug: str, db: Session = Depends(get_db)) -> Response:
    item = db.scalars(select(TheoryItem).where(TheoryItem.slug == slug)).first()
    if item is None or not (item.svg or "").strip():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="找不到这张乐理图")
    return Response(content=item.svg, media_type="image/svg+xml; charset=utf-8")
