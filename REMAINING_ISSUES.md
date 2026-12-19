# FIRELINE AI — Remaining Issues (`REMAINING_ISSUES.md`)

1. **FIRELINE ALERT Android APK Build & Device Testing (`Blocked`):**
   - Kotlin/Jetpack Compose source in `FIRELINE-ALERT/android-app/` is complete, but this Windows workstation lacks Android SDK (`ANDROID_HOME`/`ANDROID_SDK_ROOT` unset), Gradle, and `adb`/emulator. APK build (`.\gradlew.bat assembleDebug`) and device notifications must be verified in Android Studio.
2. **Live NASA FIRMS Satellite Key (`Partial`):**
   - Local FIRMS CSV ingestion and offline fallback are verified; live FIRMS API polling requires an optional free user `MAP_KEY`.
3. **Open-Meteo Non-Commercial Licence Condition (`Note`):**
   - Open-Meteo is free (`$0`) for hackathon/academic/non-commercial use; commercial deployment requires self-hosting Open-Meteo (AGPLv3) or switching to a public-domain meteorological feed.
