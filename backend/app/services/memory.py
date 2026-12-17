
from __future__ import annotations
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.entities import MemoryItem

async def list_memory(db: AsyncSession):
    res = await db.execute(select(MemoryItem).order_by(MemoryItem.key))
    return list(res.scalars().all())

async def upsert_memory(db: AsyncSession, key: str, value: str, category: str = "preference"):
    res = await db.execute(select(MemoryItem).where(MemoryItem.key == key))
    item = res.scalar_one_or_none()
    if item:
        item.value = value
        item.category = category
        item.updated_at = datetime.now(timezone.utc)
    else:
        item = MemoryItem(key=key, value=value, category=category)
        db.add(item)
    await db.commit()
    await db.refresh(item)
    return item

async def delete_memory(db: AsyncSession, key: str) -> bool:
    res = await db.execute(select(MemoryItem).where(MemoryItem.key == key))
    item = res.scalar_one_or_none()
    if not item:
        return False
    await db.delete(item)
    await db.commit()
    return True
