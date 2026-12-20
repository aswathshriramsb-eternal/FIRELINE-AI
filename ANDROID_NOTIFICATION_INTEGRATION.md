# ANDROID NOTIFICATION INTEGRATION — FIRELINE ALERT v2.0

## Architecture Updates in `FIRELINE-ALERT/android-app`

1. **Firebase Cloud Messaging (`FirelineFirebaseMessagingService.kt`):**
   - Receives background/terminated FCM data messages (`onMessageReceived`) for both `OPERATIONS` and `COMMUNITY` channels.
   - Persists new FCM registration tokens in `SettingsStore` and syncs them via `POST /api/devices/register`.
   - Conditional `google-services` Gradle plugin in [app/build.gradle.kts](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/android-app/app/build.gradle.kts): applies automatically when `app/google-services.json` is present, and still allows offline/local Wi-Fi builds without `google-services.json`.
2. **Notification Channels (`NotificationHelper.kt`):**
   - `fireline_ops_critical` (`IMPORTANCE_HIGH`) — System A Critical & High operations alerts.
   - `fireline_ops_standard` (`IMPORTANCE_DEFAULT`) — System A Moderate & Low alerts.
   - `fireline_community_advisories` (`IMPORTANCE_HIGH`) — System B human-approved community advisories.
   - `fireline_monitoring_service` (`IMPORTANCE_LOW`) — Foreground local WebSocket service status.
3. **Android 13+ Runtime Permission (`POST_NOTIFICATIONS`):**
   - Checked via `NotificationHelper.hasNotificationPermission()` and requested via `ActivityResultContracts.RequestPermission()` in `MainActivity.kt`.
4. **Dual Channel Mode & Voluntary Geo-Subscription (`SettingsScreen.kt`):**
   - Users switch between `OPERATIONS` mode (with operational role selector) and `COMMUNITY` mode (selecting real Nilgiris localities from `GET /api/community/localities`, radius in km, Tamil/English language, and explicit opt-in consent).
   - Connects WebSocket dynamically to `/ws/operations` or `/ws/community` and syncs missed history via `AlertRepository.syncMissedAlerts()`.
5. **Deduplication & Offline History (`AlertDatabase.kt` v2, `AlertDao.kt`):**
   - Room unique index on `(incidentId, channel)` plus `OnConflictStrategy.IGNORE` ensures a notification arriving via both FCM and WebSocket is stored and alerted once.
   - NotificationManager ID is keyed by `"${incidentId}:${channel}".hashCode()`.
6. **Tamil & English Support:**
   - Displays `titleTa`/`messageTa` when `language == "ta"` and `titleEn`/`message` when `language == "en"`.
