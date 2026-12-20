package com.fireline.alert.notifications

import com.fireline.alert.data.model.AlertEntity
import com.fireline.alert.service.RepositoryProvider
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

/**
 * Handles background & terminated-state Firebase Cloud Messaging (FCM) push notifications
 * for both System A (Operations) and System B (Authorised Community Warnings).
 */
class FirelineFirebaseMessagingService : FirebaseMessagingService() {
    private val serviceScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    override fun onNewToken(token: String) {
        super.onNewToken(token)
        val repo = RepositoryProvider.get(applicationContext)
        repo.settingsStore.update { it.copy(fcmToken = token) }
        serviceScope.launch {
            repo.registerCurrentDevice()
        }
    }

    override fun onMessageReceived(remoteMessage: RemoteMessage) {
        super.onMessageReceived(remoteMessage)
        val data = remoteMessage.data
        val repo = RepositoryProvider.get(applicationContext)
        val settings = repo.settingsStore.settings.value

        val alertId = data["alert_id"] ?: return
        val incidentId = data["incident_id"] ?: alertId
        val channel = (data["channel"] ?: "OPERATIONS").uppercase()

        val entity = AlertEntity(
            alertId = alertId,
            incidentId = incidentId,
            channel = channel,
            eventType = data["event_type"] ?: "FIRE_IGNITION",
            source = "FCM_PUSH",
            simulationMode = (data["simulation_mode"] ?: "true").toBoolean(),
            severity = (data["severity"] ?: "HIGH").uppercase(),
            locationName = data["location_name"] ?: "Nilgiris Study Area",
            latitude = data["latitude"]?.toDoubleOrNull() ?: 11.3820,
            longitude = data["longitude"]?.toDoubleOrNull() ?: 76.7420,
            affectedZone = data["affected_zone"] ?: "Nilgiris Sector",
            titleEn = data["title_en"] ?: remoteMessage.notification?.title ?: "FIRELINE ALERT",
            titleTa = data["title_ta"] ?: remoteMessage.notification?.title ?: "FIRELINE ALERT",
            message = data["message_en"] ?: remoteMessage.notification?.body ?: "[DEMO / SIMULATION] Wildfire alert",
            messageTa = data["message_ta"] ?: remoteMessage.notification?.body ?: "[மாதிரி] காட்டுத்தீ எச்சரிக்கை",
            approvedBy = data["approved_by"],
            detectedAt = java.time.Instant.now().toString(),
            status = if (channel == "COMMUNITY") "DISPATCHED" else "ACTIVE"
        )

        serviceScope.launch {
            val inserted = repo.insertFromPushIfNew(entity)
            if (inserted && settings.notificationsEnabled) {
                NotificationHelper.showFireAlert(
                    context = applicationContext,
                    alert = entity,
                    withSound = settings.criticalSoundEnabled,
                    language = settings.language
                )
            }
        }
    }
}
