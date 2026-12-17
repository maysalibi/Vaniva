
from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.schemas.common import ReminderCreate, ReminderUpdate
from app.services import reminders as reminders_svc
from app.core.security import require_local_auth

router = APIRouter(prefix="/api/reminders", tags=["reminders"], dependencies=[Depends(require_local_auth)])

@router.get("")
async def list_reminders(status: str | None = None, db: AsyncSession = Depends(get_db)):
    items = await reminders_svc.list_reminders(db, status=status)
    return [{"id": r.id, "title": r.title, "due_at": r.due_at, "timezone": r.timezone, "status": r.status, "recurrence": r.recurrence} for r in items]


@router.get("/due")
async def list_due_reminders(db: AsyncSession = Depends(get_db)):
    from datetime import datetime
    now = datetime.now().astimezone().replace(tzinfo=None)
    items = await reminders_svc.list_due_reminders(db, now=now)
    return [{"id": r.id, "title": r.title, "due_at": r.due_at, "timezone": r.timezone, "status": r.status, "recurrence": r.recurrence} for r in items]


@router.post("/{reminder_id}/complete")
async def complete_reminder(reminder_id: str, db: AsyncSession = Depends(get_db)):
    r = await reminders_svc.get_reminder(db, reminder_id)
    if not r:
        raise HTTPException(status_code=404, detail="Reminder not found")
    r = await reminders_svc.update_reminder(db, r, status="done")
    return {"ok": True, "id": r.id, "status": r.status}

@router.post("")
async def create_reminder(payload: ReminderCreate, db: AsyncSession = Depends(get_db)):
    r = await reminders_svc.create_reminder(db, title=payload.title, due_at=payload.due_at, timezone=payload.timezone, recurrence=payload.recurrence)
    return {"id": r.id, "title": r.title, "due_at": r.due_at, "timezone": r.timezone, "status": r.status, "recurrence": r.recurrence}

@router.patch("/{reminder_id}")
async def update_reminder(reminder_id: str, payload: ReminderUpdate, db: AsyncSession = Depends(get_db)):
    r = await reminders_svc.get_reminder(db, reminder_id)
    if not r:
        raise HTTPException(status_code=404, detail="Reminder not found")
    r = await reminders_svc.update_reminder(db, r, **payload.model_dump(exclude_none=True))
    return {"id": r.id, "title": r.title, "due_at": r.due_at, "timezone": r.timezone, "status": r.status, "recurrence": r.recurrence}

@router.post("/{reminder_id}/cancel")
async def cancel_reminder(reminder_id: str, db: AsyncSession = Depends(get_db)):
    r = await reminders_svc.get_reminder(db, reminder_id)
    if not r:
        raise HTTPException(status_code=404, detail="Reminder not found")
    r = await reminders_svc.update_reminder(db, r, status="cancelled")
    return {"ok": True, "id": r.id, "status": r.status}
