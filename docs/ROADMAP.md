# Roadmap

## Phase 1 — Foundation (in progress)
- [x] Audit existing prototype
- [x] Create backend skeleton + SQLite persistence
- [x] Create Windows runnable MVP client
- [x] Create Android native project scaffold
- [x] Local API auth token
- [ ] Tauri 2 + Rust native shell
- [ ] Proper auth/device registration

## Phase 2 — Core intelligence (MVP started)
- [x] Chat endpoint + conversation/message storage
- [x] Rule-first intent routing
- [x] OpenAI-compatible provider abstraction (env-configured)
- [x] Memory endpoints
- [ ] Better multilingual NLU / entity extraction / confirmations

## Phase 3 — Voice assistant (partial)
- [x] Optional mic STT + local TTS in Windows MVP (dependency-dependent)
- [ ] Wake-word engine (real, local)
- [ ] Streaming STT/TTS, interruption, audio indicators

## Phase 4 — Device control (MVP started)
- [x] Open app/path/URL (Windows MVP)
- [x] File search/open in allowed roots (Windows MVP)
- [x] Notes
- [x] Reminders persisted
- [ ] OS notifications/scheduler
- [ ] Contacts/calls/messages/calendar integrations

## Phase 5-8
- Browser automation, desktop UI automation, autonomous planner, cross-device sync, installers/APK/AAB, security hardening, full test matrix.
