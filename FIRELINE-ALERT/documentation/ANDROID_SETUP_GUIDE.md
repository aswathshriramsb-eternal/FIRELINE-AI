# FIRELINE ALERT — Android Setup & Build Guide

This guide covers building, configuring, and running the standalone **FIRELINE ALERT** Android companion application (`FIRELINE-ALERT/android-app/`).

---

## 1. Prerequisites

- **Android Studio** (Ladybug 2024.2+ or newer)
- **Android SDK**:
  - `compileSdk = 35` (Android 15)
  - `targetSdk = 35`
  - `minSdk = 26` (Android 8.0 Oreo)
- **JDK**: Java 17 (`sourceCompatibility = JavaVersion.VERSION_17`, `jvmTarget = "17"`)
- **Gradle**: Android Gradle Plugin `8.7.3`, Kotlin `2.0.21`, KSP `2.0.21-1.0.27`

> **Host Verification Note:** If building from CLI outside Android Studio, ensure `ANDROID_HOME` / `ANDROID_SDK_ROOT` is set and an Android SDK Platform 35 is installed.

---

## 2. Opening & Building the Project

1. Open **Android Studio** -> **Open** -> select `FIRELINE-ALERT/android-app`.
2. Allow Gradle Sync to resolve dependencies from `gradle/libs.versions.toml`:
   - Jetpack Compose BOM `2024.11.00` + Material 3 + Material Icons Extended
   - Room `2.6.1` (`room-runtime`, `room-ktx`, `room-compiler` via KSP)
   - Retrofit `2.11.0` + `converter-gson`
   - OkHttp `4.12.0` (WebSocket client)
   - Kotlin Coroutines `1.9.0`
   - `osmdroid-android` `6.1.20` (OpenStreetMap mapping)
3. Connect an Android device (USB debugging enabled) or launch an Android Emulator (API 26–35).
4. Click **Run** (`app`), or build from terminal inside `FIRELINE-ALERT/android-app`:

```bash
./gradlew assembleDebug
```

On Windows PowerShell:

```powershell
.\gradlew.bat assembleDebug
```

---

## 3. Emulator & Physical Device Network Setup

| Target | Backend Host in Settings | Port | Notes |
|---|---|---|---|
| **Android Emulator** | `10.0.2.2` | `8010` | Maps directly to host machine `127.0.0.1` |
| **Physical Phone (Local Wi-Fi)** | Host LAN IP (e.g., `192.168.1.42`) | `8010` | Phone and backend host must be on the same Wi-Fi subnet; allow TCP port `8010` in Windows Firewall |

1. Open the **Settings** tab inside **FIRELINE ALERT**.
2. Set **Backend Host / IP** and **Port** (`8010` by default).
3. Tap **Test Connection** (`GET /health`) to verify reachability and see the live server status.

---

## 4. Permissions & Notification Setup

- **Android 13+ (`API 33+`)**: The app checks and requests `POST_NOTIFICATIONS` on startup and provides a permission status indicator on the **Home Dashboard** and **Settings** screen.
- **If notification permission is denied**: The app continues to function without crashing; alerts still populate in **Live Alerts** and **Alert History** (stored in Room).
- **Foreground Monitoring Service**: When enabled in Settings, a foreground service maintains the `OkHttp` WebSocket connection to `ws://<host>:<port>/ws/alerts` while the app is backgrounded, subject to Android OEM battery/process policies.
- **Notification Channels**: Separate channels for standard alerts and critical wildfire alerts, using `incident_id` / `alert_id` deduplication so repeated deliveries do not spam duplicate system notifications.

---

## 5. Localisation (English & Tamil)

- Language switching between **English (`en`)** and **Tamil (`ta`)** is supported at runtime from **Settings** (`AppStrings.kt` + `res/values-ta/strings.xml`).
- Technical identifiers (`incident_id`, `alert_id`) remain untranslated in Tamil mode for unambiguous emergency coordination.

---

## 6. Offline & Demo Operation

- **Room Local Storage**: All received and demo alerts are persisted locally in Room (`AlertHistoryScreen` supports severity/date filtering and text search offline).
- **Demo Mode**: Can be toggled in **Settings** or tested via **Send Test Notification** / `POST /api/demo/trigger-alert`. All demo alerts are explicitly labelled `DEMO / SIMULATION`.
- **Map Behaviour**: `IncidentMapScreen` uses `osmdroid` OpenStreetMap tiles and includes an explicit offline notice when tile connectivity is unavailable while still plotting incident coordinates and monitoring zones.
