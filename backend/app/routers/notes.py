"""Notes routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Note, Tab, utcnow
from ..schemas import NoteCreate, NoteOut
from ..serialize import note_to_out

tabs_notes_router = APIRouter(prefix="/api/tabs", tags=["notes"])
notes_router = APIRouter(prefix="/api/notes", tags=["notes"])


def _get_tab_or_404(db: Session, tab_id: int) -> Tab:
    tab = db.get(Tab, tab_id)
    if tab is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="找不到这张曲谱")
    return tab


@tabs_notes_router.get("/{tab_id}/notes", response_model=list[NoteOut])
def list_notes(tab_id: int, db: Session = Depends(get_db)) -> list[NoteOut]:
    _get_tab_or_404(db, tab_id)
    notes = db.scalars(
        select(Note).where(Note.tab_id == tab_id).order_by(Note.created_at.asc(), Note.id.asc())
    ).all()
    return [note_to_out(note) for note in notes]


@tabs_notes_router.post("/{tab_id}/notes", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
def create_note(tab_id: int, payload: NoteCreate, db: Session = Depends(get_db)) -> NoteOut:
    _get_tab_or_404(db, tab_id)
    note = Note(tab_id=tab_id, content=payload.content, created_at=utcnow())
    db.add(note)
    db.commit()
    db.refresh(note)
    return note_to_out(note)


@notes_router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, db: Session = Depends(get_db)) -> None:
    note = db.get(Note, note_id)
    if note is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="找不到这条批注")
    db.delete(note)
    db.commit()
