from __future__ import annotations
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def ok(msg): print(f"[OK] {msg}")
def warn(msg): print(f"[WARN] {msg}")
def bad(msg): print(f"[ERROR] {msg}")


def main():
    print("Vaniva setup check\n")
    # Python
    ok(f"Python {sys.version.split()[0]}")

    # venv
    venv = ROOT / '.venv'
    if venv.exists():
        ok(".venv exists")
    else:
        warn(".venv not found (run_backend.bat will create it)")

    # env
    env = ROOT / '.env'
    if env.exists():
        ok(".env exists")
        text = env.read_text(encoding='utf-8', errors='ignore')
        has_key = any(line.startswith('VANIVA_AI_API_KEY=') and line.strip() != 'VANIVA_AI_API_KEY=' for line in text.splitlines())
        if has_key:
            ok("VANIVA_AI_API_KEY is set in .env (value hidden)")
        else:
            warn("VANIVA_AI_API_KEY is empty (Vaniva will run in local rule-based mode)")
    else:
        bad(".env missing (copy .env.example to .env)")

    # deps
    try:
        import fastapi, uvicorn, sqlalchemy, httpx, pydantic  # noqa
        ok("Backend dependencies installed")
    except Exception as e:
        bad(f"Missing backend dependency: {e}")

    # voice deps
    try:
        import speech_recognition  # noqa
        ok("SpeechRecognition installed")
    except Exception:
        warn("SpeechRecognition not installed (optional)")
    try:
        import pyttsx3  # noqa
        ok("pyttsx3 installed")
    except Exception:
        warn("pyttsx3 not installed (optional)")
    try:
        import pyaudio  # noqa
        ok("PyAudio installed (microphone STT possible)")
    except Exception:
        warn("PyAudio not available (microphone STT disabled; text chat still works)")

    # backend import
    sys.path.insert(0, str(ROOT / 'backend'))
    try:
        from app.core.config import Settings
        s = Settings()
        ok(f"Config loads (AI configured: {bool(s.ai_api_key)}, model: {s.ai_model})")
    except Exception as e:
        bad(f"Backend config import failed: {e}")

    # db/data dir
    data = ROOT / 'data'
    if data.exists():
        ok("data/ directory exists")
    else:
        warn("data/ directory not created yet (created automatically on first backend start)")

    print("\nNext steps:")
    print("1. Double-click START_VANIVA.bat")
    print("2. If you changed .env, restart the backend")
    print("3. Open http://127.0.0.1:8000/docs to verify backend")


if __name__ == '__main__':
    main()
