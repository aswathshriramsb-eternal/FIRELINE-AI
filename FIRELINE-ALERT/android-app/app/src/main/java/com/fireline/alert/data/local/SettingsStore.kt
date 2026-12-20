package com.fireline.alert.data.local

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import java.util.UUID

data class AppSettings(
    val serverHost: String = "10.0.2.2",
    val serverPort: Int = 8010,
    val language: String = "en",
    val audienceMode: String = "OPERATIONS", // OPERATIONS | COMMUNITY
    val operatorRole: String = "CONTROL_ROOM_OPERATOR",
    val subscribedLocality: String = "Udhagamandalam",
    val subscribedRadiusKm: Double = 2.5,
    val deviceId: String = "",
    val fcmToken: String? = null,
    val notificationsEnabled: Boolean = true,
    val criticalSoundEnabled: Boolean = true,
    val foregroundMonitoringEnabled: Boolean = true,
    val demoMode: Boolean = true,
    val darkTheme: Boolean = true
) {
    private val normalizedHost: String
        get() = serverHost.trim().removeSuffix("/")

    private val isHttpsTarget: Boolean
        get() = normalizedHost.startsWith("https://", ignoreCase = true) || serverPort == 443

    val httpBaseUrl: String
        get() {
            val h = normalizedHost
            return when {
                h.startsWith("http://", ignoreCase = true) || h.startsWith("https://", ignoreCase = true) -> "$h/"
                serverPort == 443 -> "https://$h/"
                serverPort == 80 -> "http://$h/"
                else -> "http://$h:$serverPort/"
            }
        }

    fun wsUrl(since: String?): String {
        val path = if (audienceMode == "COMMUNITY") "/ws/community" else "/ws/operations"
        val h = normalizedHost
        val origin = when {
            h.startsWith("https://", ignoreCase = true) -> "wss://${h.removePrefix("https://")}"
            h.startsWith("http://", ignoreCase = true) -> "ws://${h.removePrefix("http://")}"
            isHttpsTarget -> "wss://$h"
            serverPort == 80 -> "ws://$h"
            else -> "ws://$h:$serverPort"
        }
        val base = "$origin$path"
        return if (since.isNullOrBlank()) base else "$base?since=${java.net.URLEncoder.encode(since, "UTF-8")}"
    }
}

class SettingsStore(context: Context) {
    private val prefs = context.applicationContext.getSharedPreferences("fireline_alert_prefs", Context.MODE_PRIVATE)
    private val _settings = MutableStateFlow(load())
    val settings: StateFlow<AppSettings> = _settings.asStateFlow()

    private fun ensureDeviceId(): String {
        val existing = prefs.getString("device_id", null)
        if (!existing.isNullOrBlank()) return existing
        val generated = "AND-${UUID.randomUUID().toString().take(8).uppercase()}"
        prefs.edit().putString("device_id", generated).apply()
        return generated
    }

    private fun load(): AppSettings = AppSettings(
        serverHost = prefs.getString("server_host", "10.0.2.2") ?: "10.0.2.2",
        serverPort = prefs.getInt("server_port", 8010),
        language = prefs.getString("language", "en") ?: "en",
        audienceMode = prefs.getString("audience_mode", "OPERATIONS") ?: "OPERATIONS",
        operatorRole = prefs.getString("operator_role", "CONTROL_ROOM_OPERATOR") ?: "CONTROL_ROOM_OPERATOR",
        subscribedLocality = prefs.getString("subscribed_locality", "Udhagamandalam") ?: "Udhagamandalam",
        subscribedRadiusKm = prefs.getFloat("subscribed_radius_km", 2.5f).toDouble(),
        deviceId = ensureDeviceId(),
        fcmToken = prefs.getString("fcm_token", null),
        notificationsEnabled = prefs.getBoolean("notifications_enabled", true),
        criticalSoundEnabled = prefs.getBoolean("critical_sound", true),
        foregroundMonitoringEnabled = prefs.getBoolean("fg_monitoring", true),
        demoMode = prefs.getBoolean("demo_mode", true),
        darkTheme = prefs.getBoolean("dark_theme", true)
    )

    fun update(transform: (AppSettings) -> AppSettings) {
        val next = transform(_settings.value)
        prefs.edit()
            .putString("server_host", next.serverHost.trim())
            .putInt("server_port", next.serverPort)
            .putString("language", next.language)
            .putString("audience_mode", next.audienceMode)
            .putString("operator_role", next.operatorRole)
            .putString("subscribed_locality", next.subscribedLocality)
            .putFloat("subscribed_radius_km", next.subscribedRadiusKm.toFloat())
            .putString("device_id", next.deviceId)
            .putString("fcm_token", next.fcmToken)
            .putBoolean("notifications_enabled", next.notificationsEnabled)
            .putBoolean("critical_sound", next.criticalSoundEnabled)
            .putBoolean("fg_monitoring", next.foregroundMonitoringEnabled)
            .putBoolean("demo_mode", next.demoMode)
            .putBoolean("dark_theme", next.darkTheme)
            .apply()
        _settings.value = next
    }
}
