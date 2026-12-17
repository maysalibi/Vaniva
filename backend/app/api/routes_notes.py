
from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.schemas.common import NoteCreate, NoteUpdate
from app.services import notes as notes_svc
from app.core.security import require_local_auth

router = APIRouter(prefix="/api/notes", tags=["notes"], dependencies=[Depends(require_local_auth)])

@router.get("")
async def list_notes(q: str | None = None, limit: int = 50, db: AsyncSession = Depends(get_db)):
    notes = await notes_svc.list_notes(db, q=q, limit=limit)
    return [{"id": n.id, "title": n.title, "content": n.content, "tags": n.tags or [], "created_at": n.created_at, "updated_at": n.updated_at} for n in notes]

@router.post("")
async def create_note(payload: NoteCreate, db: AsyncSession = Depends(get_db)):
    n = await notes_svc.create_note(db, title=payload.title, content=payload.content, tags=payload.tags)
    return {"id": n.id, "title": n.title, "content": n.content, "tags": n.tags or [], "created_at": n.created_at, "updated_at": n.updated_at}

@router.get("/{note_id}")
async def get_note(note_id: str, db: AsyncSession = Depends(get_db)):
    n = await notes_svc.get_note(db, note_id)
    if not n or n.is_deleted:
        raise HTTPException(status_code=404, detail="Note not found")
    return {"id": n.id, "title": n.title, "content": n.content, "tags": n.tags or [], "created_at": n.created_at, "updated_at": n.updated_at}

@router.patch("/{note_id}")
async def update_note(note_id: str, payload: NoteUpdate, db: AsyncSession = Depends(get_db)):
    n = await notes_svc.get_note(db, note_id)
    if not n or n.is_deleted:
        raise HTTPException(status_code=404, detail="Note not found")
    n = await notes_svc.update_note(db, n, **payload.model_dump(exclude_none=True))
    return {"id": n.id, "title": n.title, "content": n.content, "tags": n.tags or [], "created_at": n.created_at, "updated_at": n.updated_at}

@router.delete("/{note_id}")
async def delete_note(note_id: str, db: AsyncSession = Depends(get_db)):
    n = await notes_svc.get_note(db, note_id)
    if not n or n.is_deleted:
        raise HTTPException(status_code=404, detail="Note not found")
    await notes_svc.delete_note(db, n)
    return {"ok": True}
