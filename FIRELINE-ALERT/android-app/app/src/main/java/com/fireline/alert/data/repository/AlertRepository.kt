package com.fireline.alert.data.repository

import android.content.Context
import com.fireline.alert.data.local.AlertDatabase
import com.fireline.alert.data.local.SettingsStore
import com.fireline.alert.data.model.AlertEntity
import com.fireline.alert.data.model.DemoTriggerRequestDto
import com.fireline.alert.data.model.toEntity
import com.fireline.alert.data.remote.AlertApiService
import com.fireline.alert.data.remote.AlertWebSocketClient
import com.fireline.alert.data.remote.ConnectionState
import com.fireline.alert.notifications.NotificationHelper
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch

class AlertRepository(context: Context) {
    private val appContext = context.applicationContext
    private val db = AlertDatabase.getInstance(appContext)
    private val dao = db.alertDao()
    val settingsStore = SettingsStore(appContext)
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    val alerts: Flow<List<AlertEntity>> = dao.observeAll()

    val wsClient = AlertWebSocketClient(
        scope = scope,
        onEvent = { evt ->
            val dto = evt.alert ?: return@AlertWebSocketClient
            val entity = dto.toEntity()
            if (evt.type == "ALERT_UPDATED") {
                dao.upsertAll(listOf(entity))
            } else {
                val insertedId = dao.insertIfNew(entity)
                if (insertedId != -1L && settingsStore.settings.value.notificationsEnabled) {
                    NotificationHelper.showFireAlert(
                        context = appContext,
                        alert = entity,
                        withSound = settingsStore.settings.value.criticalSoundEnabled
                    )
                }
            }
        },
        getUrl = {
            val latest = dao.getLatestDetectedAt()
            settingsStore.settings.value.wsUrl(latest)
        }
    )

    val connectionState: StateFlow<ConnectionState> = wsClient.state

    fun connectAndSync() {
        wsClient.start()
        scope.launch { syncMissedAlerts() }
    }

    fun reconnect() {
        wsClient.stop()
        connectAndSync()
    }

    suspend fun syncMissedAlerts(): Result<Int> = runCatching {
        val api = AlertApiService.create(settingsStore.settings.value.httpBaseUrl)
        val remote = api.getAlerts(limit = 200)
        val entities = remote.map { it.toEntity() }
        dao.upsertAll(entities)
        entities.size
    }

    suspend fun acknowledgeAlert(alertId: String): Result<Unit> = runCatching {
        dao.markAcknowledged(alertId)
        val api = AlertApiService.create(settingsStore.settings.value.httpBaseUrl)
        api.acknowledge(alertId)
    }

    suspend fun triggerDemoAlert(req: DemoTriggerRequestDto): Result<AlertEntity> = runCatching {
        val api = AlertApiService.create(settingsStore.settings.value.httpBaseUrl)
        val resp = api.triggerDemo(req)
        val entity = resp.alert.toEntity()
        dao.insertIfNew(entity)
        entity
    }

    suspend fun getAlertById(alertId: String): AlertEntity? = dao.getById(alertId)
}
