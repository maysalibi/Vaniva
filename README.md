# Vaniva (Phase 1 Foundation + MVP)

Vaniva is a personal AI assistant project being rebuilt from a small Python voice-script prototype into a cross-platform assistant.

## Current status (real / verified in this workspace)

### Audited legacy prototype (moved to `legacy/`)
- `vaniva.py` used Google STT (`speech_recognition`), gTTS playback, hardcoded OpenAI key, and basic commands (time / open YouTube/Google/Spotify).
- `voiceassistant_full.py` used local `pyttsx3` TTS + Google STT.
- `config.json` was malformed and contained a plaintext API key (security issue).
- No backend, no native Windows app package, no Android app, no persistence, no permissions model, no tests.

### Security remediation performed
- Removed plaintext API key from active config.
- Removed the key-bearing text file from the workspace.
- Moved legacy prototype scripts to `legacy/` (gitignored).
- Added `.env.example` and `.gitignore`.
- **Important:** the exposed OpenAI key was present in plaintext before cleanup; it should be revoked/rotated immediately in the OpenAI dashboard.

### Implemented now (runnable MVP)
- **Backend (FastAPI + SQLite)**: `backend/`
  - Health/meta endpoints
  - Local auth token for protected local API (`X-Vaniva-Token`)
  - Chat endpoint with rule-first intent handling + optional OpenAI-compatible model
  - Notes CRUD
  - Reminders CRUD (persisted in DB)
  - Weather via Open-Meteo (real API)
  - Memory endpoints
  - SQLAlchemy models for devices/conversations/messages/notes/reminders/tasks/memory/audit
- **Windows MVP desktop app (Tkinter)**: `windows_agent/app.py`
  - Vaniva cream/lavender/baby-pink UI
  - Chat with backend
  - Notes and reminders screens
  - Real local actions: open URL/path/known app, search files in allowed folders, open selected file
  - Optional voice input (SpeechRecognition + mic) and TTS (pyttsx3) when installed
- **Android scaffold**: `android/` (native Kotlin/Compose skeleton; not build-verified in this environment)
- **Tests**: `backend/tests/test_api.py` (5 passing)

## Quick start (Windows)

Before first run, you can check setup:
```bat
.venv\Scripts\python doctor.py
```

### Option A (easiest)
Double-click `START_VANIVA.bat`.
It starts the backend and then the Vaniva desktop app.

Then (for AI replies): open **Settings** in Vaniva, paste your API key in **Configuration IA (clé API)**, click **Enregistrer**, and restart the backend.

### Option B (manual)
1. Backend:
```bat
run_backend.bat
```
2. Windows app (second terminal):
```bat
run_windows_mvp.bat
```

Open http://127.0.0.1:8000/docs for API docs.

> If you see `ERR_CONNECTION_REFUSED` on `127.0.0.1:8000`, the backend is not running. Start `run_backend.bat` first and keep it open.

## Configuration (API key / everything needed)

1. Copy `.env.example` to `.env` (or use `START_VANIVA.bat`, which creates it).
2. Set your API key in `.env`:
   ```env
   VANIVA_AI_API_KEY=your_key_here
   VANIVA_AI_BASE_URL=https://api.openai.com/v1
   VANIVA_AI_MODEL=gpt-4o-mini
   ```
3. You can also set this from the app: **Settings > Configuration IA (clé API)** -> paste key -> Save -> restart backend.

- The key is stored locally in `.env` (gitignored). It is **never hardcoded**.
- No key = Vaniva still works in local rule-based mode (time/date/weather/notes/reminders/open/find files). It will not fake AI actions.
- After changing `.env`, restart `run_backend.bat`.

## Real capabilities in this MVP
- Create/list/update/delete notes (persisted in SQLite).
- Create/list reminders (persisted in SQLite). OS notification scheduling is not yet implemented.
- Get current local time/date.
- Get weather from Open-Meteo.
- Open a URL/path/known app on Windows (real local action).
- Search files by name in allowed roots only: Desktop, Documents, Downloads, OneDrive.
- Open a found file (only if inside allowed roots).

## Not yet implemented (planned)
- Tauri 2 production Windows shell, installer, tray, global hotkey, Rust system integration.
- Real wake-word engine ("Hey Vaniva") with local detection.
- Android APK/AAB build, permissions flows, call/SMS/calendar intents, background assistant behavior.
- OS-level reminder notifications and reboot persistence.
- Browser automation, desktop UI automation, autonomous multi-step planner.
- Cross-device pairing/sync/E2EE.
- Full permission confirmation UI and audit UI.

See `docs/ROADMAP.md` and `docs/ARCHITECTURE.md`.
