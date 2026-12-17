
from __future__ import annotations
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db.session import init_db
from app.api.routes_chat import router as chat_router
from app.api.routes_notes import router as notes_router
from app.api.routes_reminders import router as reminders_router
from app.api.routes_system import router as system_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

# For local desktop/mobile dev. Tighten for production deployments.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(system_router)
app.include_router(chat_router)
app.include_router(notes_router)
app.include_router(reminders_router)

@app.get("/")
async def root():
    return {"name": settings.app_name, "status": "ok", "docs": "/docs", "health": "/api/health"}


@app.get("/health")
async def health_alias():
    return {"ok": True, "name": settings.app_name, "status": "ok"}
