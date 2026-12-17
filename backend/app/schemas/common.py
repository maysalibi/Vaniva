
from __future__ import annotations
from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    conversation_id: str | None = None
    device_id: str | None = None
    language: str | None = None
    speak: bool = False

class ActionResult(BaseModel):
    action: str
    ok: bool
    message: str
    data: dict[str, Any] | None = None

class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    language: str
    intent: str
    actions: list[ActionResult] = []
    requires_confirmation: bool = False
    confirmation_id: str | None = None

class NoteCreate(BaseModel):
    title: str
    content: str = ""
    tags: list[str] = []

class NoteUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    tags: list[str] | None = None

class ReminderCreate(BaseModel):
    title: str
    due_at: datetime
    timezone: str = "UTC"
    recurrence: str | None = None

class ReminderUpdate(BaseModel):
    title: str | None = None
    due_at: datetime | None = None
    timezone: str | None = None
    status: Literal["scheduled", "done", "cancelled"] | None = None
    recurrence: str | None = None

class TaskCreate(BaseModel):
    title: str
    description: str = ""

class DeviceRegister(BaseModel):
    name: str
    platform: Literal["windows", "android", "ios", "other"]
    capabilities: dict[str, Any] = {}

class MemoryUpsert(BaseModel):
    key: str
    value: str
    category: str = "preference"
