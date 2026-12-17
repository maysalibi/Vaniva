# Testing

## Automated tests (verified)
Run:
```bat
.venv\Scripts\python -m pytest backend/tests -q
```

Current coverage:
- health endpoint
- local auth token enforcement
- notes CRUD
- chat intent: create note (real DB write)
- chat intent: get time
- reminders: due + complete

Result at time of writing: `6 passed`.

## Manual smoke test
1. Start backend: `run_backend.bat`
2. Start Windows MVP: `run_windows_mvp.bat`
3. In Assistant: ask `Quelle heure est-il ?` (should return local time)
4. Ask `Crée une note appelée Test et écris: bonjour` (note should appear in Notes)
5. Files & Apps: search for `vaniva` and open a file from allowed folders
6. Files & Apps: open `notepad` or a URL

## Additional manual checks performed in this workspace
- Windows toast notification helper executed (`notify_windows`) — returned OK.
- Windows MVP UI smoke-instantiated (Tk) and redesigned app compiles.

## Not yet tested / requires hardware/toolchains
- Tauri installer, tray, global hotkey
- Android APK build/install, permissions, calls/contacts, background services
- Wake word
- Background reminder notifications when app is closed / reboot persistence
- Cross-device sync
