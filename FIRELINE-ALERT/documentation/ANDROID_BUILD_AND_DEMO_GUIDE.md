# Android APK Build & Local Wi-Fi Demonstration Guide

## 1. Prerequisites
- **Android Studio** (Ladybug or newer) with **Android SDK Platform 35** (`compileSdk = 35`), **Build-Tools 35**, and **JDK 17+**.
- *Note on current build host:* Android Studio / Android SDK / `adb` are not installed on this machine, so APK compilation and device screenshot capture must be executed on a workstation with Android Studio installed.

## 2. Building the APK
1. Open `FIRELINE-ALERT/android-app` in **Android Studio**.
2. Allow Gradle sync to download dependencies (`libs.versions.toml`).
3. Build a debug APK:
   - From Android Studio: **Build -> Build Bundle(s) / APK(s) -> Build APK(s)**
   - Or from terminal (once Gradle Wrapper / Android SDK is configured):
     ```bash
     ./gradlew assembleDebug
     ```
   - Output APK: `app/build/outputs/apk/debug/app-debug.apk`.

## 3. Local Wi-Fi Demonstration (No Internet Required)
1. Connect both the laptop and Android phone to the **same local Wi-Fi network** (or mobile hotspot).
2. Find the laptop's LAN IP (e.g. `ipconfig` -> `192.168.x.x`).
3. Start the backend on the laptop bound to all interfaces:
   ```powershell
   cd FIRELINE-ALERT\backend
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8010
   ```
4. Open **FIRELINE ALERT** on the Android phone, grant notification permission (`POST_NOTIFICATIONS`), go to **Settings**, enter the laptop LAN IP and port `8010`, and tap **Save & Reconnect**.
5. Tap **Trigger Simulated Wildfire Alert** in Settings (or `POST /api/demo/trigger-alert` from the laptop).
6. Observe the Android system notification, tap it to open the **Incident Detail** dialog, and verify **Alert History** remains viewable offline.

> **Delivery Note:** Android may suspend background WebSocket connections under Doze/battery restrictions if the Foreground Monitoring Service is disabled. Keep the Foreground Monitoring Service enabled during local demonstrations.
