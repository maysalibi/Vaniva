
from __future__ import annotations
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.entities import AuditLog

async def log_action(db: AsyncSession, action: str, status: str, detail: dict | None = None, device_id: str | None = None):
    entry = AuditLog(action=action, status=status, detail=detail or {}, device_id=device_id)
    db.add(entry)
    await db.commit()
    return entry
