# Vaniva Architecture (Current)

## Overview
Vaniva is split into a local backend (AI/orchestration/state) and native device clients (execution/UI).

```
Windows MVP (Tkinter) / future Tauri shell / Android app
        |  HTTP (local, token-protected)
        v
FastAPI backend (app.main)
  - chat/orchestration (services.agent)
  - AI provider abstraction (services.ai) [OpenAI-compatible]
  - NLU extraction (services.nlu)
  - tools/services: notes, reminders, weather, memory
  - SQLite persistence (SQLAlchemy async)
        |
        v
Local data dir (data/vaniva.db, local_auth.token)
```

## Key design decisions
- **AI proposes, code validates/executes.** The backend returns structured action results; device clients execute only supported local actions.
- **No secrets in frontend/code.** API key is read from env (`VANIVA_AI_API_KEY`).
- **Local auth token** protects local API endpoints from accidental unauthenticated access.
- **Rule-first intents** for actionable commands; AI used for general conversation when configured.
- **Allowed file roots** enforced by Windows client for file search/open.

## Current modules
- `backend/app/models/entities.py`: Device, Conversation, Message, Note, Reminder, Task, MemoryItem, AuditLog.
- `backend/app/services/agent.py`: intent routing + action execution + response.
- `backend/app/services/weather.py`: Open-Meteo geocode + forecast.
- `windows_agent/app.py`: local Windows UI + local action executor.

## Next architecture steps
1. Replace Tkinter MVP with Tauri 2 + React + Rust command layer.
2. Move local actions into Rust/Android native capability providers with explicit permission grants.
3. Add scheduler/notification workers (Windows Task Scheduler / toast notifications; Android AlarmManager/WorkManager).
4. Add device pairing, sync API, conflict resolution, and encryption for sensitive data.
5. Add tool registry with risk levels and confirmation gates.
