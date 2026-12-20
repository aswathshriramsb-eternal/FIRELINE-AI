package com.fireline.alert.data.repository

import android.content.Context
import com.fireline.alert.data.local.AlertDatabase
import com.fireline.alert.data.local.SettingsStore
import com.fireline.alert.data.model.AcknowledgeBodyDto
import com.fireline.alert.data.model.AlertEntity
import com.fireline.alert.data.model.CommunitySubscriptionDto
import com.fireline.alert.data.model.CommunitySubscriptionRequestDto
import com.fireline.alert.data.model.DemoTriggerRequestDto
import com.fireline.alert.data.model.DeviceRegistrationDto
import com.fireline.alert.data.model.LocalityDto
import com.fireline.alert.data.model.toEntity
import com.fireline.alert.data.remote.AlertApiService
import com.fireline.alert.data.remote.AlertWebSocketClient
import com.fireline.alert.data.remote.ConnectionState
import com.fireline.alert.notifications.NotificationHelper
import com.google.firebase.FirebaseApp
import com.google.firebase.messaging.FirebaseMessaging
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlin.coroutines.resume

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
            if (evt.type == "ALERT_UPDATED" || evt.type == "OPS_ALERT_UPDATED") {
                dao.upsertAll(listOf(entity))
            } else {
                val insertedId = dao.insertIfNew(entity)
                val s = settingsStore.settings.value
                if (insertedId != -1L && s.notificationsEnabled) {
                    NotificationHelper.showFireAlert(
                        context = appContext,
                        alert = entity,
                        withSound = s.criticalSoundEnabled,
                        language = s.language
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
        scope.launch {
            fetchFcmTokenIfAvailable()
            registerCurrentDevice()
            syncMissedAlerts()
        }
    }

    fun reconnect() {
        wsClient.stop()
        connectAndSync()
    }

    suspend fun insertFromPushIfNew(entity: AlertEntity): Boolean {
        return dao.insertIfNew(entity) != -1L
    }

    suspend fun fetchFcmTokenIfAvailable(): String? {
        val hasFirebase = runCatching { FirebaseApp.getApps(appContext).isNotEmpty() }.getOrDefault(false)
        if (!hasFirebase) return settingsStore.settings.value.fcmToken
        return suspendCancellableCoroutine { cont ->
            runCatching {
                FirebaseMessaging.getInstance().token
                    .addOnSuccessListener { tok ->
                        settingsStore.update { it.copy(fcmToken = tok) }
                        if (cont.isActive) cont.resume(tok)
                    }
                    .addOnFailureListener {
                        if (cont.isActive) cont.resume(settingsStore.settings.value.fcmToken)
                    }
            }.onFailure {
                if (cont.isActive) cont.resume(settingsStore.settings.value.fcmToken)
            }
        }
    }

    suspend fun registerCurrentDevice(): Result<Unit> = runCatching {
        val s = settingsStore.settings.value
        val api = AlertApiService.create(s.httpBaseUrl)
        val roleOrLoc = if (s.audienceMode == "COMMUNITY") s.subscribedLocality else s.operatorRole
        api.registerDevice(
            DeviceRegistrationDto(
                deviceId = s.deviceId,
                fcmToken = s.fcmToken,
                platform = "android",
                audience = s.audienceMode,
                roleOrLocality = roleOrLoc,
                languagePref = s.language,
                consentGranted = true
            )
        )
        Unit
    }

    suspend fun syncMissedAlerts(): Result<Int> = runCatching {
        val s = settingsStore.settings.value
        val api = AlertApiService.create(s.httpBaseUrl)
        val opsEntities = runCatching { api.getOperationsAlerts(limit = 200).map { it.toEntity() } }.getOrDefault(emptyList())
        val commEntities = runCatching { api.getCommunityAlerts(state = "DISPATCHED").map { it.toEntity() } }.getOrDefault(emptyList())
        val legacyEntities = runCatching { api.getAlerts(limit = 200).map { it.toEntity() } }.getOrDefault(emptyList())
        val merged = (opsEntities + commEntities + legacyEntities).distinctBy { it.alertId }
        if (merged.isNotEmpty()) {
            dao.upsertAll(merged)
        }
        merged.size
    }

    suspend fun fetchLocalities(): Result<List<LocalityDto>> = runCatching {
        val api = AlertApiService.create(settingsStore.settings.value.httpBaseUrl)
        api.getLocalities().localities
    }

    suspend fun subscribeCommunityArea(locality: LocalityDto, radiusKm: Double, consentGranted: Boolean): Result<CommunitySubscriptionDto> = runCatching {
        val s = settingsStore.settings.value
        val api = AlertApiService.create(s.httpBaseUrl)
        val dto = api.createSubscription(
            CommunitySubscriptionRequestDto(
                subscriberLabel = "Android (${s.deviceId})",
                localityName = locality.name,
                latitude = locality.lat,
                longitude = locality.lon,
                radiusKm = radiusKm,
                languagePref = s.language,
                locationConsentGranted = consentGranted,
                deliveryChannel = if (s.fcmToken.isNullOrBlank()) "WEBSOCKET" else "FCM",
                deviceId = s.deviceId
            )
        )
        settingsStore.update { it.copy(audienceMode = "COMMUNITY", subscribedLocality = locality.name, subscribedRadiusKm = radiusKm) }
        registerCurrentDevice()
        dto
    }

    suspend fun acknowledgeAlert(alertId: String): Result<Unit> = runCatching {
        dao.markAcknowledged(alertId)
        val s = settingsStore.settings.value
        val api = AlertApiService.create(s.httpBaseUrl)
        api.acknowledge(alertId, AcknowledgeBodyDto(actorId = s.deviceId, actorRole = s.operatorRole))
        Unit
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
