package com.fireline.alert.ui.screens

import android.preference.PreferenceManager
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import com.fireline.alert.data.model.AlertEntity
import com.fireline.alert.data.model.CachedMonitoringZones
import com.fireline.alert.data.remote.ConnectionState
import com.fireline.alert.ui.LocalizedStrings
import com.fireline.alert.ui.theme.*
import org.osmdroid.config.Configuration
import org.osmdroid.tileprovider.tilesource.TileSourceFactory
import org.osmdroid.util.GeoPoint
import org.osmdroid.views.MapView
import org.osmdroid.views.overlay.Marker
import org.osmdroid.views.overlay.Polygon

@Composable
fun IncidentMapScreen(
    strings: LocalizedStrings,
    alerts: List<AlertEntity>,
    connectionState: ConnectionState,
    onSelectAlert: (AlertEntity) -> Unit
) {
    val context = LocalContext.current
    LaunchedEffect(Unit) {
        Configuration.getInstance().load(context, PreferenceManager.getDefaultSharedPreferences(context))
        Configuration.getInstance().userAgentValue = "FIRELINE-ALERT/1.0"
    }

    val focusLat = alerts.firstOrNull()?.latitude ?: 11.3820
    val focusLon = alerts.firstOrNull()?.longitude ?: 76.7420

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(NavyBg)
            .padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        Text(strings.mapTitle, style = MaterialTheme.typography.headlineSmall)
        Text(
            "Incidents: ${alerts.size} • Cached Monitoring Zones: ${CachedMonitoringZones.defaults.size}",
            style = MaterialTheme.typography.labelMedium
        )

        if (connectionState != ConnectionState.CONNECTED) {
            Card(
                colors = CardDefaults.cardColors(containerColor = NavyCard),
                border = BorderStroke(1.dp, EmergencyOrange)
            ) {
                Text(
                    strings.offlineMapNotice,
                    modifier = Modifier.padding(10.dp),
                    style = MaterialTheme.typography.labelMedium,
                    color = EmergencyOrange
                )
            }
        }

        Card(
            modifier = Modifier
                .fillMaxWidth()
                .weight(1f),
            border = BorderStroke(1.dp, NavyBorder),
            colors = CardDefaults.cardColors(containerColor = NavySurface)
        ) {
            AndroidView(
                modifier = Modifier.fillMaxSize(),
                factory = { ctx ->
                    MapView(ctx).apply {
                        setTileSource(TileSourceFactory.MAPNIK)
                        setMultiTouchControls(true)
                        controller.setZoom(11.5)
                        controller.setCenter(GeoPoint(focusLat, focusLon))
                    }
                },
                update = { map ->
                    map.overlays.clear()
                    CachedMonitoringZones.defaults.forEach { zone ->
                        val circle = Polygon(map).apply {
                            points = Polygon.pointsAsCircle(
                                GeoPoint(zone.centerLat, zone.centerLon),
                                zone.radiusKm * 1000.0
                            )
                            fillPaint.color = 0x2222C55E
                            outlinePaint.color = 0xAA22C55E.toInt()
                            outlinePaint.strokeWidth = 3f
                            title = "Cached Zone: ${zone.name}"
                        }
                        map.overlays.add(circle)
                    }
                    alerts.forEach { alert ->
                        val marker = Marker(map).apply {
                            position = GeoPoint(alert.latitude, alert.longitude)
                            title = "${alert.severity}: ${alert.locationName}"
                            snippet = "${alert.incidentId} (${alert.status})"
                            setOnMarkerClickListener { _, _ ->
                                onSelectAlert(alert)
                                true
                            }
                        }
                        map.overlays.add(marker)
                    }
                    map.invalidate()
                }
            )
        }
    }
}
