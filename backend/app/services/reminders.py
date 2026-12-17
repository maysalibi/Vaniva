
from __future__ import annotations
from datetime import datetime, timezone
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.entities import Reminder

async def list_reminders(db: AsyncSession, status: str | None = None):
    stmt = select(Reminder).order_by(desc(Reminder.due_at))
    if status:
        stmt = stmt.where(Reminder.status == status)
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def list_due_reminders(db: AsyncSession, now: datetime):
    stmt = select(Reminder).where(Reminder.status == "scheduled").where(Reminder.due_at <= now).order_by(Reminder.due_at)
    res = await db.execute(stmt)
    return list(res.scalars().all())

async def create_reminder(db: AsyncSession, title: str, due_at: datetime, timezone: str = "UTC", recurrence: str | None = None):
    reminder = Reminder(title=title.strip(), due_at=due_at, timezone=timezone, recurrence=recurrence, status="scheduled")
    db.add(reminder)
    await db.commit()
    await db.refresh(reminder)
    return reminder

async def get_reminder(db: AsyncSession, reminder_id: str):
    return await db.get(Reminder, reminder_id)

async def update_reminder(db: AsyncSession, reminder: Reminder, **fields):
    for k, v in fields.items():
        if v is not None:
            setattr(reminder, k, v)
    reminder.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(reminder)
    return reminder
