
from __future__ import annotations
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.security import require_local_auth, LOCAL_TOKEN
from app.db.session import get_db
from app.services.weather import get_weather
from app.services import memory as memory_svc
from app.schemas.common import MemoryUpsert

router = APIRouter(prefix="/api", tags=["system"])

@router.get("/health")
async def health():
    return {"ok": True, "name": settings.app_name, "time": datetime.now(timezone.utc).isoformat(), "version": "0.1.0-foundation"}

@router.get("/meta")
async def meta():
    # Exposes non-secret runtime info. Token is available locally for bootstrap/dev only.
    return {
        "name": settings.app_name,
        "host": settings.host,
        "port": settings.port,
        "data_dir": str(settings.data_dir),
        "db_path": str(settings.db_path),
        "ai_configured": bool(settings.ai_api_key),
        "ai_model": settings.ai_model,
        "default_language": settings.default_language,
        "wake_word": settings.wake_word,
        "local_auth_token": LOCAL_TOKEN,
    }

@router.get("/time", dependencies=[Depends(require_local_auth)])
async def get_time():
    now = datetime.now().astimezone()
    return {"iso": now.isoformat(), "time": now.strftime("%H:%M"), "date": now.strftime("%Y-%m-%d"), "timezone": str(now.tzinfo)}

@router.get("/weather", dependencies=[Depends(require_local_auth)])
async def weather(location: str | None = None):
    loc = location or settings.default_location
    try:
        return await get_weather(loc)
    except Exception as e:
        return {"ok": False, "message": f"Weather unavailable: {e}", "location": loc}


@router.get("/ai/status", dependencies=[Depends(require_local_auth)])
async def ai_status():
    return {
        "configured": bool(settings.ai_api_key),
        "provider": "openai_compatible",
        "base_url": settings.ai_base_url,
        "model": settings.ai_model,
        "note": "Set VANIVA_AI_API_KEY in .env and restart backend to enable full AI responses."
    }


@router.get("/setup/status")
async def setup_status():
    return {
        "ok": True,
        "checks": {
            "env_file_expected": True,
            "ai_key_configured": bool(settings.ai_api_key),
            "weather_provider": "open-meteo (no key required)",
            "db": str(settings.db_path),
            "data_dir": str(settings.data_dir),
        },
        "next_steps": [
            "Start backend with run_backend.bat",
            "Start app with run_windows_mvp.bat or START_VANIVA.bat",
            "Add VANIVA_AI_API_KEY in .env or Settings to enable full AI replies",
            "Restart backend after changing .env",
        ],
    }


@router.get("/capabilities", dependencies=[Depends(require_local_auth)])
async def capabilities():
    return {
        "assistant": {"chat": True, "notes": True, "reminders": True, "weather": True, "time_date": True},
        "device_actions": {
            "windows_mvp": {
                "open_app_or_url_or_path": True,
                "search_files_allowed_roots": True,
                "open_file_allowed_roots": True,
                "wake_word": False,
                "background_os_reminders": False,
                "ui_automation": False,
            },
            "android": {
                "implemented": False,
                "reason": "Scaffold only in this workspace; Android SDK/Gradle not available here."
            }
        }
    }

@router.get("/memory", dependencies=[Depends(require_local_auth)])
async def list_memory(db: AsyncSession = Depends(get_db)):
    items = await memory_svc.list_memory(db)
    return [{"key": i.key, "value": i.value, "category": i.category, "updated_at": i.updated_at} for i in items]

@router.put("/memory", dependencies=[Depends(require_local_auth)])
async def upsert_memory(payload: MemoryUpsert, db: AsyncSession = Depends(get_db)):
    i = await memory_svc.upsert_memory(db, key=payload.key, value=payload.value, category=payload.category)
    return {"key": i.key, "value": i.value, "category": i.category, "updated_at": i.updated_at}

@router.delete("/memory/{key}", dependencies=[Depends(require_local_auth)])
async def delete_memory(key: str, db: AsyncSession = Depends(get_db)):
    ok = await memory_svc.delete_memory(db, key)
    return {"ok": ok}
