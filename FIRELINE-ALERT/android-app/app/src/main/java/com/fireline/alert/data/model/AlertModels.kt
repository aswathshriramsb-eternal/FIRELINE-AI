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
    @SerializedName("status") val status: String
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

data class WsEventDto(
    @SerializedName("type") val type: String,
    @SerializedName("alert") val alert: AlertDto? = null,
    @SerializedName("timestamp") val timestamp: String? = null
)

@Entity(
    tableName = "alerts",
    indices = [Index(value = ["incidentId"], unique = true)]
)
data class AlertEntity(
    @PrimaryKey val alertId: String,
    val incidentId: String,
    val source: String,
    val simulationMode: Boolean,
    val severity: String,
    val locationName: String,
    val latitude: Double,
    val longitude: Double,
    val affectedZone: String,
    val message: String,
    val detectedAt: String,
    val status: String
)

fun AlertDto.toEntity(): AlertEntity = AlertEntity(
    alertId = alertId,
    incidentId = incidentId,
    source = source,
    simulationMode = simulationMode,
    severity = severity.uppercase(),
    locationName = locationName,
    latitude = latitude,
    longitude = longitude,
    affectedZone = affectedZone,
    message = message,
    detectedAt = detectedAt,
    status = status.uppercase()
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
