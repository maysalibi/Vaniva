
from __future__ import annotations
from datetime import datetime, timezone
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.entities import Note

async def list_notes(db: AsyncSession, q: str | None = None, limit: int = 50):
    stmt = select(Note).where(Note.is_deleted == False).order_by(desc(Note.updated_at)).limit(limit)  # noqa: E712
    res = await db.execute(stmt)
    notes = list(res.scalars().all())
    if q:
        ql = q.lower()
        notes = [n for n in notes if ql in n.title.lower() or ql in (n.content or "").lower() or any(ql in t.lower() for t in (n.tags or []))]
    return notes

async def create_note(db: AsyncSession, title: str, content: str = "", tags: list[str] | None = None):
    note = Note(title=title.strip() or "Untitled", content=content or "", tags=tags or [])
    db.add(note)
    await db.commit()
    await db.refresh(note)
    return note

async def get_note(db: AsyncSession, note_id: str):
    return await db.get(Note, note_id)

async def update_note(db: AsyncSession, note: Note, **fields):
    for k, v in fields.items():
        if v is not None:
            setattr(note, k, v)
    note.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(note)
    return note

async def delete_note(db: AsyncSession, note: Note):
    note.is_deleted = True
    note.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return note
