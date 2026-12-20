# FIRELINE ALERT — Android Deployment Guide (`ANDROID_DEPLOYMENT.md`)

## 1. Architecture & Delivery Guarantee Boundaries
- **Kotlin / Jetpack Compose / Material 3** standalone mobile client in `FIRELINE-ALERT/android-app/`.
- Supports two isolated channels:
  - **System A (`OPERATIONS`):** Connects to `/ws/operations` and receives simulation/operational incident alerts.
  - **System B (`COMMUNITY`):** Voluntary named-locality opt-in (`/ws/community`), displaying **human-authorised** alerts only.
- **Background Delivery Reality:**
  - WebSockets (`AlertForegroundService`) deliver alerts reliably while the app or foreground service socket is alive on local Wi-Fi / LAN / HTTPS (`wss://`).
  - For reliable **background / app-killed push delivery** over mobile networks, **Firebase Cloud Messaging (FCM)** (`FirelineFirebaseMessagingService.kt`) is required via Firebase Spark (`$0`, unlimited messages).

## 2. HTTPS / WSS & Production Backend Support
[SettingsStore.kt](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/android-app/app/src/main/java/com/fireline/alert/data/local/SettingsStore.kt) supports both local LAN/emulator HTTP (`10.0.2.2:8010`, `192.168.x.x:8010`) and deployed cloud HTTPS/WSS origins (`https://fireline-alert-hub.onrender.com`, automatically selecting `wss://` without `:443`).
- `cleartextTraffic="true"` in `AndroidManifest.xml` remains enabled only to support local offline hackathon Wi-Fi demos; production release APKs targeting HTTPS backends should set `android:usesCleartextTraffic="false"` when local HTTP is no longer needed.

## 3. Building a Signed Release APK (`FIRELINE_ALERT_RELEASE.apk`)
> **Host Toolchain Status:** On the current Windows machine, Android SDK (`ANDROID_HOME`), `gradle`, and `adb` are **not installed** (Java is present, Android SDK is absent). Therefore `FIRELINE_ALERT_RELEASE.apk` cannot be compiled locally on this host and must be built in **Android Studio** or a CI runner with Android SDK 35 + Gradle 8.x.

### Steps to Build & Sign in Android Studio / CI:
1. *(Optional, for background FCM push)* Place your Firebase project's client-side `google-services.json` inside `FIRELINE-ALERT/android-app/app/` (already gitignored in `.gitignore`). Never bundle `FIREBASE_SERVICE_ACCOUNT_JSON` into the APK.
2. Open `FIRELINE-ALERT/android-app` in **Android Studio** (or install Android Command-Line Tools + Gradle 8.9).
3. Generate an upload/release keystore (outside the Git repository):
   ```bash
   keytool -genkey -v -keystore fireline-release.jks -keyalg RSA -keysize 2048 -validity 10000 -alias fireline-alert
   ```
4. Configure release signing via local `keystore.properties` (never committed) or Android Studio **Build → Generate Signed Bundle / APK → APK → release**.
5. Output path: `FIRELINE-ALERT/android-app/app/build/outputs/apk/release/app-release.apk` (rename to `FIRELINE_ALERT_RELEASE.apk` after explicit approval).
