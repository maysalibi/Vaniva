
from __future__ import annotations
import secrets
from pathlib import Path
from fastapi import Header, HTTPException, status
from .config import settings

def get_or_create_local_token() -> str:
    token_path = settings.data_dir / settings.local_auth_token_file
    if token_path.exists():
        return token_path.read_text(encoding="utf-8").strip()
    token = secrets.token_urlsafe(32)
    token_path.write_text(token, encoding="utf-8")
    return token

LOCAL_TOKEN = get_or_create_local_token()

async def require_local_auth(authorization: str | None = Header(default=None), x_vaniva_token: str | None = Header(default=None)):
    token = None
    if x_vaniva_token:
        token = x_vaniva_token.strip()
    elif authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
    if not token or token != LOCAL_TOKEN:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return True
