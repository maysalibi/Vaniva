# Windows Setup (MVP)

## Prerequisites
- Windows 10/11
- Python 3.11+ (tested with Python 3.13 in this workspace)
- Microphone permission for voice input (optional)

## Run
1. Copy `.env.example` to `.env` and set `VANIVA_AI_API_KEY` if you want full AI responses.
2. Easiest: double-click `START_VANIVA.bat`.
   Or manually start backend then app:
   ```bat
   run_backend.bat
   ```
   ```bat
   run_windows_mvp.bat
   ```

## Voice note
- Text chat works out of the box.
- TTS may work if local engine is available.
- Microphone STT requires a working PyAudio install. On some Python/Windows setups PyAudio is not available; in that case the app will show a clear message and you can still use text chat.

## What works now
- Chat with Vaniva (local rule mode, or AI mode when key configured)
- Notes CRUD (persisted in local SQLite)
- Reminders CRUD (persisted in local SQLite)
- Real local actions: open URL/path/known app, search files in allowed folders, open selected file
- Optional voice input/TTS if dependencies and microphone are available

## Current limitations
- This is a Tkinter MVP shell, not the final Tauri 2 native shell.
- No global hotkey, no system tray, no MSI/NSIS installer yet.
- No wake-word engine.
- Reminder notifications are in-app only when the MVP is running (no OS background scheduler yet).
- File access is intentionally limited to Desktop/Documents/Downloads/OneDrive.

## Next Windows milestone
- Tauri 2 + React UI + Rust command layer
- Tray, global shortcut, installer
- Windows notifications + persistent scheduler
- UI Automation/Desktop automation with permission gates
