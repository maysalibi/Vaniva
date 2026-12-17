# Android Setup (Scaffold)

## Status
An Android native scaffold exists in `android/` (Kotlin + Jetpack Compose structure). It is **not build-verified** in this workspace because Android SDK/Gradle toolchain is not configured here.

## Intended stack
- Kotlin, Jetpack Compose, Material 3
- Room (local DB)
- Retrofit/OkHttp (backend sync)
- Foreground service / assistant integration (platform-compliant)
- Android permissions for microphone/contacts/calendar/notifications as needed

## What to do on a machine with Android Studio
1. Open `android/` in Android Studio.
2. Ensure Gradle wrapper and SDK versions match your installed SDK.
3. Set backend URL/token in app settings (to be implemented).
4. Build debug APK:
   ```bash
   ./gradlew assembleDebug
   ```
5. Build release AAB (after signing config):
   ```bash
   ./gradlew bundleRelease
   ```

## Required permissions (planned)
- RECORD_AUDIO (voice)
- POST_NOTIFICATIONS (reminders)
- READ_CONTACTS / CALL_PHONE (only with explicit user action)
- READ_CALENDAR / WRITE_CALENDAR (calendar integration)
- Storage/media access via platform-compliant pickers/SAF

## Current limitations
- No verified APK/AAB in this environment.
- No real call/contact/calendar/background assistant implementation yet.
- All Android capabilities must be implemented with Android permission and background-execution rules.
