# Vaniva API (MVP)

Base URL: `http://127.0.0.1:8000`

## Auth
Protected endpoints require local token:
- Header: `X-Vaniva-Token: <token>`
- or `Authorization: Bearer <token>`

Get token (local bootstrap): `GET /api/meta` -> `local_auth_token`.

## Endpoints

### Health/meta
- `GET /api/health` — status.
- `GET /api/meta` — non-secret runtime info + local token.
- `GET /api/time` — local time/date (auth).
- `GET /api/weather?location=Tunis` — weather from Open-Meteo (auth).
- `GET /api/ai/status` — AI config status (no secret key returned).

### Chat
- `POST /api/chat` (auth)
```json
{
  "message": "Crée une note appelée Test et écris: bonjour",
  "conversation_id": null,
  "device_id": null,
  "language": "fr"
}
```
Response includes `reply`, `intent`, `actions[]`, `conversation_id`.

### Notes
- `GET /api/notes?q=...` (auth)
- `POST /api/notes` (auth) `{ "title": "...", "content": "...", "tags": [] }`
- `GET /api/notes/{id}` (auth)
- `PATCH /api/notes/{id}` (auth)
- `DELETE /api/notes/{id}` (auth)

### Reminders
- `GET /api/reminders?status=scheduled` (auth)
- `POST /api/reminders` (auth)
```json
{ "title": "Send email", "due_at": "2026-12-13T09:00:00", "timezone": "Africa/Tunis" }
```
- `PATCH /api/reminders/{id}` (auth)
- `POST /api/reminders/{id}/cancel` (auth)

### Memory
- `GET /api/memory` (auth)
- `PUT /api/memory` (auth) `{ "key": "preferred_language", "value": "fr", "category": "preference" }`
- `DELETE /api/memory/{key}` (auth)
