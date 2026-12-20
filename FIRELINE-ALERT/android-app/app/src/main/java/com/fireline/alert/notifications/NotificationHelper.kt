package com.fireline.alert.notifications

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import com.fireline.alert.MainActivity
import com.fireline.alert.data.model.AlertEntity

object NotificationHelper {
    const val CHANNEL_OPS_CRITICAL = "fireline_ops_critical"
    const val CHANNEL_OPS_STANDARD = "fireline_ops_standard"
    const val CHANNEL_COMMUNITY = "fireline_community_advisories"
    const val CHANNEL_MONITORING = "fireline_monitoring_service"
    const val EXTRA_ALERT_ID = "extra_alert_id"

    fun ensureChannels(context: Context) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return
        val mgr = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager

        val opsCritical = NotificationChannel(
            CHANNEL_OPS_CRITICAL,
            "System A: Critical Operations Alerts",
            NotificationManager.IMPORTANCE_HIGH
        ).apply {
            description = "Immediate internal alerts for Control Room, Incident Managers, and Firefighting Units."
            enableVibration(true)
        }

        val opsStandard = NotificationChannel(
            CHANNEL_OPS_STANDARD,
            "System A: Standard Operations Alerts",
            NotificationManager.IMPORTANCE_DEFAULT
        ).apply {
            description = "Routine operational telemetry and moderate wildfire alerts."
        }

        val community = NotificationChannel(
            CHANNEL_COMMUNITY,
            "System B: Community Geo-Advisories",
            NotificationManager.IMPORTANCE_HIGH
        ).apply {
            description = "Authorised area-targeted community wildfire advisories (Tamil & English)."
            enableVibration(true)
        }

        val monitoring = NotificationChannel(
            CHANNEL_MONITORING,
            "Local Monitoring Connection",
            NotificationManager.IMPORTANCE_LOW
        ).apply {
            description = "Persistent status for local Wi-Fi WebSocket monitoring."
        }

        mgr.createNotificationChannel(opsCritical)
        mgr.createNotificationChannel(opsStandard)
        mgr.createNotificationChannel(community)
        mgr.createNotificationChannel(monitoring)
    }

    fun hasNotificationPermission(context: Context): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            ContextCompat.checkSelfPermission(
                context,
                Manifest.permission.POST_NOTIFICATIONS
            ) == PackageManager.PERMISSION_GRANTED
        } else {
            NotificationManagerCompat.from(context).areNotificationsEnabled()
        }
    }

    fun showFireAlert(context: Context, alert: AlertEntity, withSound: Boolean, language: String = "en") {
        if (!hasNotificationPermission(context)) return
        ensureChannels(context)

        val isCommunity = alert.channel.equals("COMMUNITY", ignoreCase = true)
        val isUrgent = alert.severity == "CRITICAL" || alert.severity == "HIGH"
        val channelId = when {
            isCommunity -> CHANNEL_COMMUNITY
            isUrgent -> CHANNEL_OPS_CRITICAL
            else -> CHANNEL_OPS_STANDARD
        }

        val isTamil = language == "ta"
        val rawTitle = if (isTamil && alert.titleTa.isNotBlank()) alert.titleTa else alert.titleEn.ifBlank {
            val simPrefix = if (alert.simulationMode) "[DEMO / SIMULATION] " else ""
            "$simPrefix${alert.severity} Wildfire Alert — ${alert.locationName}"
        }
        val rawBody = if (isTamil && alert.messageTa.isNotBlank()) alert.messageTa else alert.message
        val body = if (isCommunity) {
            "$rawBody\n[Approved by: ${alert.approvedBy ?: "Duty Officer"}]"
        } else {
            "${alert.affectedZone} • $rawBody"
        }

        val intent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            putExtra(EXTRA_ALERT_ID, alert.alertId)
        }
        val notifId = "${alert.incidentId}:${alert.channel}".hashCode()
        val pendingIntent = PendingIntent.getActivity(
            context,
            notifId,
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )

        val builder = NotificationCompat.Builder(context, channelId)
            .setSmallIcon(android.R.drawable.ic_dialog_alert)
            .setContentTitle(rawTitle)
            .setContentText(body)
            .setStyle(
                NotificationCompat.BigTextStyle().bigText(
                    "$body\nIncident: ${alert.incidentId} (${alert.channel}) • (${alert.latitude}, ${alert.longitude})"
                )
            )
            .setPriority(if (isUrgent || isCommunity) NotificationCompat.PRIORITY_HIGH else NotificationCompat.PRIORITY_DEFAULT)
            .setAutoCancel(true)
            .setContentIntent(pendingIntent)

        if (!withSound) {
            builder.setSilent(true)
        }

        NotificationManagerCompat.from(context).notify(notifId, builder.build())
    }

    fun showTestNotification(context: Context, language: String = "en") {
        val sample = AlertEntity(
            alertId = "TEST-LOCAL-${System.currentTimeMillis()}",
            incidentId = "TEST-INC-LOCAL",
            channel = "OPERATIONS",
            eventType = "MANUAL_DEMO",
            source = "LOCAL_TEST",
            simulationMode = true,
            severity = "HIGH",
            locationName = "Ooty–Coonoor Test Sector",
            latitude = 11.3820,
            longitude = 76.7420,
            affectedZone = "Test Monitoring Zone",
            titleEn = "[DEMO / SIMULATION] HIGH OPS ALERT — Ooty–Coonoor Test Sector",
            titleTa = "[மாதிரி / ஒத்திகை] உயர் எச்சரிக்கை — ஊட்டி–குன்னூர்",
            message = "[DEMO / SIMULATION] Local Android notification channel verification.",
            messageTa = "[மாதிரி / ஒத்திகை] ஆண்ட்ராய்டு அறிவிப்பு சேவை சோதனை.",
            detectedAt = "2026-12-20T00:00:00Z",
            status = "ACTIVE"
        )
        showFireAlert(context, sample, withSound = true, language = language)
    }
}
