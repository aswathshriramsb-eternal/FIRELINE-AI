# FIRELINE AI — Remaining Issues & Honest Limitations

1. **FIRELINE ALERT Android APK Build & Device Testing (`BLOCKED`):**
   - Complete Kotlin/Jetpack Compose source is present in `FIRELINE-ALERT/android-app/`, but this Windows host lacks Android SDK (`ANDROID_HOME`/`ANDROID_SDK_ROOT`), Gradle, and `adb`/emulator. APK compilation (`.\gradlew.bat assembleDebug`) and physical/emulator notification verification must be run in Android Studio or on an Android build host.
2. **Real-World Historical Ignition Labels (`PARTIAL`):**
   - Live NASA FIRMS satellite ingestion requires an optional free `MAP_KEY`. Without it, Model 01 runs its documented transparent heuristic baseline and `IncidentsView` uses offline fallback / `[DEMO / SIMULATION]` incidents.
3. **Open-Meteo Commercial Term (`NOTE`):**
   - Open-Meteo is `$0` for hackathon/academic/non-commercial use; commercial deployment requires self-hosting Open-Meteo (AGPLv3) or switching to a public-domain meteorological feed.
4. **Offline Plotly Bundle Size (`LOW`):**
   - `plotly.js-dist-min` is intentionally bundled locally for 100% offline operation, resulting in a `1.47 MB` gzipped vendor chunk.
