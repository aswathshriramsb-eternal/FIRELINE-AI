package com.fireline.alert.ui

import android.app.Application
import android.content.Intent
import androidx.core.content.ContextCompat
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.fireline.alert.data.local.AppSettings
import com.fireline.alert.data.model.AlertEntity
import com.fireline.alert.data.model.DemoTriggerRequestDto
import com.fireline.alert.data.model.LocalityDto
import com.fireline.alert.data.remote.ConnectionState
import com.fireline.alert.notifications.NotificationHelper
import com.fireline.alert.service.AlertForegroundService
import com.fireline.alert.service.RepositoryProvider
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

class MainViewModel(application: Application) : AndroidViewModel(application) {
    private val repo = RepositoryProvider.get(application)

    val alerts: StateFlow<List<AlertEntity>> = repo.alerts
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val connectionState: StateFlow<ConnectionState> = repo.connectionState
    val settings: StateFlow<AppSettings> = repo.settingsStore.settings

    private val _localities = MutableStateFlow<List<LocalityDto>>(emptyList())
    val localities: StateFlow<List<LocalityDto>> = _localities.asStateFlow()

    private val _selectedAlert = MutableStateFlow<AlertEntity?>(null)
    val selectedAlert: StateFlow<AlertEntity?> = _selectedAlert.asStateFlow()

    private val _statusBanner = MutableStateFlow<String?>(null)
    val statusBanner: StateFlow<String?> = _statusBanner.asStateFlow()

    private val _hasNotificationPermission = MutableStateFlow(
        NotificationHelper.hasNotificationPermission(application)
    )
    val hasNotificationPermission: StateFlow<Boolean> = _hasNotificationPermission.asStateFlow()

    private val _lastSyncAt = MutableStateFlow<String>("Never")
    val lastSyncAt: StateFlow<String> = _lastSyncAt.asStateFlow()

    init {
        startMonitoring()
        refreshLocalities()
    }

    fun refreshPermissionStatus() {
        _hasNotificationPermission.value = NotificationHelper.hasNotificationPermission(getApplication())
    }

    fun refreshLocalities() {
        viewModelScope.launch {
            repo.fetchLocalities().onSuccess { _localities.value = it }
        }
    }

    fun startMonitoring() {
        val ctx = getApplication<Application>()
        if (settings.value.foregroundMonitoringEnabled) {
            runCatching {
                ContextCompat.startForegroundService(ctx, Intent(ctx, AlertForegroundService::class.java))
            }.onFailure {
                repo.connectAndSync()
            }
        } else {
            repo.connectAndSync()
        }
    }

    fun reconnect() {
        repo.reconnect()
        _statusBanner.value = "Reconnecting (${settings.value.audienceMode}) to ${settings.value.httpBaseUrl}"
    }

    fun syncNow() {
        viewModelScope.launch {
            repo.registerCurrentDevice()
            repo.syncMissedAlerts()
                .onSuccess { count ->
                    _lastSyncAt.value = java.time.Instant.now().toString()
                    _statusBanner.value = "Synced $count alert(s) across Operations & Community."
                }
                .onFailure { err -> _statusBanner.value = "Sync failed (offline?): ${err.message}" }
        }
    }

    fun subscribeCommunityArea(locality: LocalityDto, radiusKm: Double, consentGranted: Boolean) {
        viewModelScope.launch {
            repo.subscribeCommunityArea(locality, radiusKm, consentGranted)
                .onSuccess { sub ->
                    repo.reconnect()
                    _statusBanner.value = "Subscribed to ${sub.localityName} (${sub.radiusKm} km)."
                }
                .onFailure { err ->
                    _statusBanner.value = "Subscription failed: ${err.message}"
                }
        }
    }

    fun testConnection() {
        viewModelScope.launch {
            runCatching {
                com.fireline.alert.data.remote.AlertApiService.create(settings.value.httpBaseUrl).health()
            }.onSuccess {
                _lastSyncAt.value = java.time.Instant.now().toString()
                _statusBanner.value = "Backend /health OK (${settings.value.httpBaseUrl})"
            }.onFailure { err ->
                _statusBanner.value = "Connection test failed: ${err.message}"
            }
        }
    }

    fun selectAlert(alert: AlertEntity?) {
        _selectedAlert.value = alert
    }

    fun openAlertById(alertId: String) {
        viewModelScope.launch {
            _selectedAlert.value = repo.getAlertById(alertId)
        }
    }

    fun acknowledgeAlert(alertId: String) {
        viewModelScope.launch {
            repo.acknowledgeAlert(alertId)
                .onSuccess {
                    _selectedAlert.value = repo.getAlertById(alertId)
                    _statusBanner.value = "Operations alert acknowledged."
                }
                .onFailure {
                    _statusBanner.value = "Marked acknowledged locally; server unreachable."
                }
        }
    }

    fun updateSettings(transform: (AppSettings) -> AppSettings) {
        repo.settingsStore.update(transform)
        viewModelScope.launch { repo.registerCurrentDevice() }
    }

    fun triggerDemoAlert(location: String, severity: String, lat: Double, lon: Double, message: String) {
        viewModelScope.launch {
            repo.triggerDemoAlert(
                DemoTriggerRequestDto(
                    locationName = location,
                    severity = severity,
                    latitude = lat,
                    longitude = lon,
                    message = message
                )
            ).onSuccess {
                _statusBanner.value = "Demo simulation alert triggered."
            }.onFailure { err ->
                _statusBanner.value = "Demo trigger failed: ${err.message}"
            }
        }
    }

    fun sendTestNotification() {
        NotificationHelper.showTestNotification(getApplication(), language = settings.value.language)
        _statusBanner.value = if (NotificationHelper.hasNotificationPermission(getApplication())) {
            "Test notification posted."
        } else {
            "Notification permission denied — enable in Android Settings."
        }
    }

    fun clearBanner() {
        _statusBanner.value = null
    }
}
