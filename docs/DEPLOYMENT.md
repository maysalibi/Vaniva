# Deployment / Packaging

## Current local deployment (dev/MVP)
- Backend runs locally on `127.0.0.1:8000`.
- SQLite DB stored in `./data/vaniva.db` by default.
- Windows MVP runs as a local Python/Tkinter app.

## Windows installer (planned, not produced here)
Target: Tauri 2 + NSIS/MSI.
Requirements on build machine:
- Rust toolchain (`rustup`, cargo)
- Node.js
- Tauri CLI/prereqs
- WebView2

Planned command:
```bat
cd windows
npm install
npm run tauri build
```

## Android packaging (planned, not produced here)
Requirements:
- Android Studio / Android SDK
- JDK 17+
- Gradle wrapper

Commands:
```bash
cd android
./gradlew assembleDebug   # APK
./gradlew bundleRelease   # AAB (signed)
```

## Docker (backend only, planned)
A Dockerfile can containerize the FastAPI backend, but device-control features must run on the user device. Do not claim a containerized backend equals a native desktop/mobile assistant.
