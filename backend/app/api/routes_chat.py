
from __future__ import annotations
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.schemas.common import ChatRequest, ChatResponse
from app.services.agent import handle_chat
from app.core.security import require_local_auth

router = APIRouter(prefix="/api/chat", tags=["chat"])

@router.post("", response_model=ChatResponse, dependencies=[Depends(require_local_auth)])
async def chat(req: ChatRequest, db: AsyncSession = Depends(get_db)):
    return await handle_chat(db, message=req.message, conversation_id=req.conversation_id, device_id=req.device_id, language=req.language)
