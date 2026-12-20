package com.fireline.alert.data.model

import androidx.room.Entity
import androidx.room.Index
import androidx.room.PrimaryKey
import com.google.gson.annotations.SerializedName

data class AlertDto(
    @SerializedName("alert_id") val alertId: String,
    @SerializedName("incident_id") val incidentId: String,
    @SerializedName("source") val source: String,
    @SerializedName("simulation_mode") val simulationMode: Boolean,
    @SerializedName("severity") val severity: String,
    @SerializedName("location_name") val locationName: String,
    @SerializedName("latitude") val latitude: Double,
    @SerializedName("longitude") val longitude: Double,
    @SerializedName("affected_zone") val affectedZone: String,
    @SerializedName("message") val message: String,
    @SerializedName("detected_at") val detectedAt: String,
    @SerializedName("status") val status: String,
    @SerializedName("channel") val channel: String? = "OPERATIONS",
    @SerializedName("event_type") val eventType: String? = "FIRE_IGNITION",
    @SerializedName("title_en") val titleEn: String? = null,
    @SerializedName("title_ta") val titleTa: String? = null,
    @SerializedName("message_ta") val messageTa: String? = null
)

data class OperationsAlertDto(
    @SerializedName("alert_id") val alertId: String,
    @SerializedName("incident_id") val incidentId: String,
    @SerializedName("channel") val channel: String = "OPERATIONS",
    @SerializedName("event_type") val eventType: String = "FIRE_IGNITION",
    @SerializedName("severity") val severity: String,
    @SerializedName("timestamp") val timestamp: String,
    @SerializedName("location_name") val locationName: String,
    @SerializedName("latitude") val latitude: Double,
    @SerializedName("longitude") val longitude: Double,
    @SerializedName("affected_zone") val affectedZone: String,
    @SerializedName("source") val source: String,
    @SerializedName("simulation_mode") val simulationMode: Boolean,
    @SerializedName("title_en") val titleEn: String,
    @SerializedName("title_ta") val titleTa: String,
    @SerializedName("message_en") val messageEn: String,
    @SerializedName("message_ta") val messageTa: String,
    @SerializedName("status") val status: String
)

data class MatchedSubDto(
    @SerializedName("subscription_id") val subscriptionId: String,
    @SerializedName("locality_name") val localityName: String,
    @SerializedName("distance_km") val distanceKm: Double,
    @SerializedName("reason") val reason: String
)

data class CommunityAlertDto(
    @SerializedName("alert_id") val alertId: String,
    @SerializedName("incident_id") val incidentId: String,
    @SerializedName("channel") val channel: String = "COMMUNITY",
    @SerializedName("state") val state: String,
    @SerializedName("severity") val severity: String,
    @SerializedName("location_name") val locationName: String,
    @SerializedName("latitude") val latitude: Double,
    @SerializedName("longitude") val longitude: Double,
    @SerializedName("impact_radius_km") val impactRadiusKm: Double,
    @SerializedName("source") val source: String,
    @SerializedName("simulation_mode") val simulationMode: Boolean,
    @SerializedName("title_en") val titleEn: String,
    @SerializedName("title_ta") val titleTa: String,
    @SerializedName("message_en") val messageEn: String,
    @SerializedName("message_ta") val messageTa: String,
    @SerializedName("proposed_at") val proposedAt: String,
    @SerializedName("approved_by") val approvedBy: String? = null,
    @SerializedName("approved_role") val approvedRole: String? = null,
    @SerializedName("matched_subscriptions") val matchedSubscriptions: List<MatchedSubDto> = emptyList()
)

data class AlertCreateResponseDto(
    @SerializedName("status") val status: String,
    @SerializedName("duplicate") val duplicate: Boolean,
    @SerializedName("alert") val alert: AlertDto
)

data class DemoTriggerRequestDto(
    @SerializedName("location_name") val locationName: String = "Coonoor Ridge Sector B",
    @SerializedName("severity") val severity: String = "HIGH",
    @SerializedName("latitude") val latitude: Double = 11.353,
    @SerializedName("longitude") val longitude: Double = 76.7959,
    @SerializedName("affected_zone") val affectedZone: String = "Ooty–Coonoor Corridor (6.4 km Grid)",
    @SerializedName("message") val message: String = "Simulated wildfire perimeter expansion detected."
)

data class DeviceRegistrationDto(
    @SerializedName("device_id") val deviceId: String,
    @SerializedName("fcm_token") val fcmToken: String?,
    @SerializedName("platform") val platform: String = "android",
    @SerializedName("audience") val audience: String,
    @SerializedName("role_or_locality") val roleOrLocality: String,
    @SerializedName("language_pref") val languagePref: String,
    @SerializedName("consent_granted") val consentGranted: Boolean = true
)

data class LocalityDto(
    @SerializedName("name") val name: String,
    @SerializedName("kind") val kind: String,
    @SerializedName("lat") val lat: Double,
    @SerializedName("lon") val lon: Double
)

data class LocalitiesResponseDto(
    @SerializedName("count") val count: Int,
    @SerializedName("source") val source: String,
    @SerializedName("localities") val localities: List<LocalityDto>
)

data class CommunitySubscriptionRequestDto(
    @SerializedName("subscriber_label") val subscriberLabel: String,
    @SerializedName("locality_name") val localityName: String,
    @SerializedName("latitude") val latitude: Double,
    @SerializedName("longitude") val longitude: Double,
    @SerializedName("radius_km") val radiusKm: Double,
    @SerializedName("language_pref") val languagePref: String,
    @SerializedName("location_consent_granted") val locationConsentGranted: Boolean,
    @SerializedName("delivery_channel") val deliveryChannel: String = "FCM",
    @SerializedName("device_id") val deviceId: String? = null
)

data class CommunitySubscriptionDto(
    @SerializedName("subscription_id") val subscriptionId: String,
    @SerializedName("subscriber_label") val subscriberLabel: String,
    @SerializedName("locality_name") val localityName: String,
    @SerializedName("latitude") val latitude: Double,
    @SerializedName("longitude") val longitude: Double,
    @SerializedName("radius_km") val radiusKm: Double,
    @SerializedName("language_pref") val languagePref: String,
    @SerializedName("delivery_channel") val deliveryChannel: String
)

data class AcknowledgeBodyDto(
    @SerializedName("actor_id") val actorId: String,
    @SerializedName("actor_role") val actorRole: String
)

data class WsEventDto(
    @SerializedName("type") val type: String,
    @SerializedName("channel") val channel: String? = null,
    @SerializedName("alert") val alert: AlertDto? = null,
    @SerializedName("timestamp") val timestamp: String? = null
)

@Entity(
    tableName = "alerts",
    indices = [Index(value = ["incidentId", "channel"], unique = true)]
)
data class AlertEntity(
    @PrimaryKey val alertId: String,
    val incidentId: String,
    val channel: String = "OPERATIONS",
    val eventType: String = "FIRE_IGNITION",
    val source: String,
    val simulationMode: Boolean,
    val severity: String,
    val locationName: String,
    val latitude: Double,
    val longitude: Double,
    val affectedZone: String,
    val titleEn: String = "",
    val titleTa: String = "",
    val message: String,
    val messageTa: String = "",
    val approvedBy: String? = null,
    val matchExplanation: String? = null,
    val detectedAt: String,
    val status: String
)

fun AlertDto.toEntity(): AlertEntity = AlertEntity(
    alertId = alertId,
    incidentId = incidentId,
    channel = (channel ?: "OPERATIONS").uppercase(),
    eventType = eventType ?: "FIRE_IGNITION",
    source = source,
    simulationMode = simulationMode,
    severity = severity.uppercase(),
    locationName = locationName,
    latitude = latitude,
    longitude = longitude,
    affectedZone = affectedZone,
    titleEn = titleEn ?: "${severity.uppercase()} Wildfire Alert — $locationName",
    titleTa = titleTa ?: "${severity.uppercase()} காட்டுத்தீ எச்சரிக்கை — $locationName",
    message = message,
    messageTa = messageTa ?: message,
    detectedAt = detectedAt,
    status = status.uppercase()
)

fun OperationsAlertDto.toEntity(): AlertEntity = AlertEntity(
    alertId = alertId,
    incidentId = incidentId,
    channel = "OPERATIONS",
    eventType = eventType,
    source = source,
    simulationMode = simulationMode,
    severity = severity.uppercase(),
    locationName = locationName,
    latitude = latitude,
    longitude = longitude,
    affectedZone = affectedZone,
    titleEn = titleEn,
    titleTa = titleTa,
    message = messageEn,
    messageTa = messageTa,
    detectedAt = timestamp,
    status = status.uppercase()
)

fun CommunityAlertDto.toEntity(): AlertEntity = AlertEntity(
    alertId = alertId,
    incidentId = incidentId,
    channel = "COMMUNITY",
    eventType = "COMMUNITY_ADVISORY",
    source = source,
    simulationMode = simulationMode,
    severity = severity.uppercase(),
    locationName = locationName,
    latitude = latitude,
    longitude = longitude,
    affectedZone = "Radius ${impactRadiusKm} km",
    titleEn = titleEn,
    titleTa = titleTa,
    message = messageEn,
    messageTa = messageTa,
    approvedBy = approvedBy,
    matchExplanation = matchedSubscriptions.firstOrNull()?.reason,
    detectedAt = proposedAt,
    status = state.uppercase()
)

data class MonitoringZone(
    val id: String,
    val name: String,
    val centerLat: Double,
    val centerLon: Double,
    val radiusKm: Double
)

object CachedMonitoringZones {
    val defaults = listOf(
        MonitoringZone("ZONE-OOTY-01", "Ooty–Coonoor 6.4 km Twin Grid", 11.3820, 76.7420, 3.2),
        MonitoringZone("ZONE-DODDA-02", "Doddabetta Reserve Ridge", 11.4009, 76.7359, 2.5),
        MonitoringZone("ZONE-PYKARA-03", "Pykara Grassland & Shola", 11.4610, 76.6010, 3.0)
    )
}
