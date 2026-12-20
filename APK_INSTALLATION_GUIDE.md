# FIRELINE ALERT — APK Installation & Operator Setup Guide (`APK_INSTALLATION_GUIDE.md`)

> **Build Prerequisite:** Because Android SDK (`ANDROID_HOME`) and `adb` are not installed on this development machine, compile and sign `FIRELINE_ALERT_RELEASE.apk` first using Android Studio following [ANDROID_DEPLOYMENT.md](file:///d:/OneDrive/Documents/fireline/ANDROID_DEPLOYMENT.md).

## 1. Installing on an Android Device
1. Transfer the signed `FIRELINE_ALERT_RELEASE.apk` to your Android phone (Android 8.0+ / API 26+, Notification permission prompt on Android 13+).
2. Enable **Install unknown apps** for your file manager when prompted, and install **FIRELINE ALERT**.
3. Open **FIRELINE ALERT** and **Allow** Notification permission (`POST_NOTIFICATIONS`) when prompted.

## 2. Connecting to the Deployed Backend or Local Demo
1. Open the **Settings** tab inside **FIRELINE ALERT**.
2. Set **Server Host / URL**:
   - **Deployed Cloud Backend (HTTPS/WSS):** Enter `https://<your-alert-hub-domain>` (e.g. `https://fireline-alert-hub.onrender.com`) and port `443`.
   - **Android Emulator (Local):** Default `10.0.2.2`, port `8010`.
   - **Physical Phone on Same Wi-Fi:** Enter your laptop's LAN IP (e.g. `192.168.1.25`), port `8010`.
3. Select Audience Mode:
   - **System A: Operations** (`CONTROL_ROOM_OPERATOR` / `INCIDENT_MANAGER` / `RESPONSE_TEAM`)
   - **System B: Community** (select locality, radius km, language English/Tamil, and grant explicit opt-in consent).
4. Tap **Test Connection** → verify `/health` `200 OK` and **WS Live** indicator.
5. Tap **Trigger Demo Alert** (or emit an incident from the FIRELINE AI web console) to verify Android notification delivery and incident acknowledgement sync.
