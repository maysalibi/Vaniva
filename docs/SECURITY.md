# Security Notes

## Immediate actions taken
- Removed hardcoded OpenAI API key from active project files.
- Removed exposed key file from workspace.
- Added `.env.example`; `.env` is gitignored.
- Added local token auth for backend API endpoints.

## Required user action
- **Revoke/rotate the previously exposed OpenAI API key** in the provider dashboard. The key existed in plaintext in this workspace before cleanup.

## Current controls
- Secrets loaded from environment variables.
- Local backend API requires `X-Vaniva-Token` (generated locally in data dir).
- File actions are limited to allowed roots (Desktop/Documents/Downloads/OneDrive) in the Windows MVP.
- Agent does not execute arbitrary shell commands from model output.
- Web/weather/content should be treated as untrusted data (prompt-injection aware design).

## Gaps (to implement)
- Full permission matrix + user confirmation UI for risky actions.
- Encrypted storage for sensitive memory/sync payloads.
- Device pairing with mutual auth and revocation.
- Audit log UI and retention controls.
- Sandboxed tool execution policies and rate limits.
- Secure wake-word/microphone indicators and privacy controls.
