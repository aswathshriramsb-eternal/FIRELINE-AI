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
    const val CHANNEL_CRITICAL = "fireline_critical_alerts"
    const val CHANNEL_STANDARD = "fireline_standard_alerts"
    const val CHANNEL_MONITORING = "fireline_monitoring_service"
    const val EXTRA_ALERT_ID = "extra_alert_id"

    fun ensureChannels(context: Context) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return
        val mgr = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager

        val critical = NotificationChannel(
            CHANNEL_CRITICAL,
            "Critical & High Wildfire Alerts",
            NotificationManager.IMPORTANCE_HIGH
        ).apply {
            description = "Immediate alerts for HIGH and CRITICAL wildfire events."
            enableVibration(true)
        }

        val standard = NotificationChannel(
            CHANNEL_STANDARD,
            "Moderate & Low Wildfire Alerts",
            NotificationManager.IMPORTANCE_DEFAULT
        ).apply {
            description = "Standard wildfire monitoring alerts."
        }

        val monitoring = NotificationChannel(
            CHANNEL_MONITORING,
            "Local Monitoring Connection",
            NotificationManager.IMPORTANCE_LOW
        ).apply {
            description = "Persistent status for local Wi-Fi WebSocket monitoring."
        }

        mgr.createNotificationChannel(critical)
        mgr.createNotificationChannel(standard)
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

    fun showFireAlert(context: Context, alert: AlertEntity, withSound: Boolean) {
        if (!hasNotificationPermission(context)) return
        ensureChannels(context)

        val isUrgent = alert.severity == "CRITICAL" || alert.severity == "HIGH"
        val channelId = if (isUrgent) CHANNEL_CRITICAL else CHANNEL_STANDARD
        val simPrefix = if (alert.simulationMode) "[SIMULATION] " else ""
        val title = "$simPrefix${alert.severity} Wildfire Alert — ${alert.locationName}"
        val body = "${alert.affectedZone} • ${alert.message}"

        val intent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            putExtra(EXTRA_ALERT_ID, alert.alertId)
        }
        val pendingIntent = PendingIntent.getActivity(
            context,
            alert.incidentId.hashCode(),
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )

        val builder = NotificationCompat.Builder(context, channelId)
            .setSmallIcon(android.R.drawable.ic_dialog_alert)
            .setContentTitle(title)
            .setContentText(body)
            .setStyle(NotificationCompat.BigTextStyle().bigText("$body\nIncident: ${alert.incidentId} (${alert.latitude}, ${alert.longitude})"))
            .setPriority(if (isUrgent) NotificationCompat.PRIORITY_HIGH else NotificationCompat.PRIORITY_DEFAULT)
            .setAutoCancel(true)
            .setContentIntent(pendingIntent)

        if (!withSound) {
            builder.setSilent(true)
        }

        // Keyed by incidentId hashCode so duplicate alerts for the same incident overwrite rather than spam
        NotificationManagerCompat.from(context).notify(alert.incidentId.hashCode(), builder.build())
    }

    fun showTestNotification(context: Context) {
        val sample = AlertEntity(
            alertId = "TEST-LOCAL-${System.currentTimeMillis()}",
            incidentId = "TEST-INC-LOCAL",
            source = "LOCAL_TEST",
            simulationMode = true,
            severity = "HIGH",
            locationName = "Ooty–Coonoor Test Sector",
            latitude = 11.3820,
            longitude = 76.7420,
            affectedZone = "Test Monitoring Zone",
            message = "[DEMO SIMULATION] Local Android notification channel verification.",
            detectedAt = "2026-12-19T00:00:00Z",
            status = "ACTIVE"
        )
        showFireAlert(context, sample, withSound = true)
    }
}
