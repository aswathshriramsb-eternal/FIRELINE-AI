package com.fireline.alert.data.local

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

data class AppSettings(
    val serverHost: String = "10.0.2.2",
    val serverPort: Int = 8010,
    val language: String = "en",
    val notificationsEnabled: Boolean = true,
    val criticalSoundEnabled: Boolean = true,
    val foregroundMonitoringEnabled: Boolean = true,
    val demoMode: Boolean = true,
    val darkTheme: Boolean = true
) {
    val httpBaseUrl: String get() = "http://${serverHost.trim()}:$serverPort/"
    fun wsUrl(since: String?): String {
        val base = "ws://${serverHost.trim()}:$serverPort/ws/alerts"
        return if (since.isNullOrBlank()) base else "$base?since=${java.net.URLEncoder.encode(since, "UTF-8")}"
    }
}

class SettingsStore(context: Context) {
    private val prefs = context.applicationContext.getSharedPreferences("fireline_alert_prefs", Context.MODE_PRIVATE)
    private val _settings = MutableStateFlow(load())
    val settings: StateFlow<AppSettings> = _settings.asStateFlow()

    private fun load(): AppSettings = AppSettings(
        serverHost = prefs.getString("server_host", "10.0.2.2") ?: "10.0.2.2",
        serverPort = prefs.getInt("server_port", 8010),
        language = prefs.getString("language", "en") ?: "en",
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
            .putBoolean("notifications_enabled", next.notificationsEnabled)
            .putBoolean("critical_sound", next.criticalSoundEnabled)
            .putBoolean("fg_monitoring", next.foregroundMonitoringEnabled)
            .putBoolean("demo_mode", next.demoMode)
            .putBoolean("dark_theme", next.darkTheme)
            .apply()
        _settings.value = next
    }
}
