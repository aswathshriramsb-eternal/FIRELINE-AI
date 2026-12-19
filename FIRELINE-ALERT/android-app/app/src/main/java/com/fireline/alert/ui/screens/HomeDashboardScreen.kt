package com.fireline.alert.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.History
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.fireline.alert.data.model.AlertEntity
import com.fireline.alert.data.remote.ConnectionState
import com.fireline.alert.ui.LocalizedStrings
import com.fireline.alert.ui.theme.*

private fun sevRank(sev: String): Int = when (sev.uppercase()) {
    "CRITICAL" -> 4
    "HIGH" -> 3
    "MODERATE", "MEDIUM" -> 2
    else -> 1
}

@Composable
fun HomeDashboardScreen(
    strings: LocalizedStrings,
    alerts: List<AlertEntity>,
    connectionState: ConnectionState,
    demoMode: Boolean,
    hasPermission: Boolean,
    serverUrl: String,
    lastSyncAt: String,
    onRequestPermission: () -> Unit,
    onSync: () -> Unit,
    onSelectAlert: (AlertEntity) -> Unit,
    onNavigateHistory: () -> Unit,
    onNavigateSettings: () -> Unit
) {
    val activeIncidents = alerts.filter { it.status == "ACTIVE" }
    val highestPriority = activeIncidents.maxByOrNull { sevRank(it.severity) }
    val recentAlerts = alerts.take(5)
    val modeLabel = when {
        demoMode -> strings.modeDemo
        connectionState == ConnectionState.CONNECTED -> strings.modeConnected
        else -> strings.modeOffline
    }
    val modeColor = when {
        demoMode -> EmergencyOrange
        connectionState == ConnectionState.CONNECTED -> SafeGreen
        else -> EmergencyRed
    }

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .background(NavyBg)
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column {
                    Text(strings.appTitle, style = MaterialTheme.typography.headlineSmall, color = SafeGreen)
                    Text(strings.appSubtitle, style = MaterialTheme.typography.labelMedium)
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    AssistChip(
                        onClick = onNavigateSettings,
                        label = { Text(modeLabel, color = modeColor, fontWeight = FontWeight.Bold) }
                    )
                    IconButton(onClick = onSync) {
                        Icon(Icons.Default.Refresh, contentDescription = "Sync Alerts", tint = SafeGreen)
                    }
                }
            }
        }

        item {
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                StatusCard(
                    title = strings.connectionLabel,
                    value = connectionState.name,
                    subtitle = serverUrl,
                    accent = if (connectionState == ConnectionState.CONNECTED) SafeGreen else EmergencyOrange,
                    modifier = Modifier.weight(1f)
                )
                StatusCard(
                    title = strings.activeIncidents,
                    value = "${activeIncidents.size}",
                    subtitle = "${strings.lastSync}: ${lastSyncAt.take(19)}",
                    accent = if (activeIncidents.isNotEmpty()) EmergencyRed else SafeGreen,
                    modifier = Modifier.weight(1f)
                )
            }
        }

        highestPriority?.let { top ->
            item {
                Text(strings.highestPriority, style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(6.dp))
                AlertSummaryCard(alert = top, onClick = { onSelectAlert(top) })
            }
        }

        item {
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedButton(onClick = onNavigateHistory, modifier = Modifier.weight(1f)) {
                    Icon(Icons.Default.History, contentDescription = null, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(6.dp))
                    Text(strings.navHistory)
                }
                OutlinedButton(onClick = onNavigateSettings, modifier = Modifier.weight(1f)) {
                    Icon(Icons.Default.Settings, contentDescription = null, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(6.dp))
                    Text(strings.navSettings)
                }
            }
        }

        item {
            Card(
                colors = CardDefaults.cardColors(containerColor = NavyCard),
                border = BorderStroke(1.dp, if (hasPermission) NavyBorder else EmergencyRed)
            ) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(12.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Row(modifier = Modifier.weight(1f), verticalAlignment = Alignment.CenterVertically) {
                        Icon(
                            Icons.Default.Notifications,
                            contentDescription = null,
                            tint = if (hasPermission) SafeGreen else EmergencyRed
                        )
                        Spacer(Modifier.width(8.dp))
                        Text(
                            if (hasPermission) strings.permissionGranted else strings.permissionDisabled,
                            style = MaterialTheme.typography.bodyMedium
                        )
                    }
                    if (!hasPermission) {
                        Button(onClick = onRequestPermission) { Text(strings.enable) }
                    }
                }
            }
        }

        item {
            Text("${strings.recentAlerts} (${recentAlerts.size})", style = MaterialTheme.typography.titleMedium)
        }

        if (recentAlerts.isEmpty()) {
            item {
                Card(
                    colors = CardDefaults.cardColors(containerColor = NavySurface),
                    border = BorderStroke(1.dp, NavyBorder)
                ) {
                    Column(modifier = Modifier.padding(16.dp)) {
                        Text(strings.noAlerts)
                    }
                }
            }
        } else {
            items(recentAlerts, key = { it.alertId }) { alert ->
                AlertSummaryCard(alert = alert, onClick = { onSelectAlert(alert) })
            }
        }
    }
}

@Composable
private fun StatusCard(
    title: String,
    value: String,
    subtitle: String,
    accent: androidx.compose.ui.graphics.Color,
    modifier: Modifier = Modifier
) {
    Card(
        modifier = modifier,
        colors = CardDefaults.cardColors(containerColor = NavyCard),
        border = BorderStroke(1.dp, NavyBorder)
    ) {
        Column(modifier = Modifier.padding(12.dp)) {
            Text(title, style = MaterialTheme.typography.labelMedium)
            Spacer(Modifier.height(4.dp))
            Text(value, color = accent, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(2.dp))
            Text(subtitle, style = MaterialTheme.typography.labelMedium, maxLines = 1)
        }
    }
}

@Composable
fun AlertSummaryCard(alert: AlertEntity, onClick: () -> Unit) {
    val sevColor = severityColor(alert.severity)
    Card(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick),
        colors = CardDefaults.cardColors(containerColor = NavyCard),
        border = BorderStroke(1.dp, sevColor.copy(alpha = 0.55f))
    ) {
        Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Default.Warning, contentDescription = null, tint = sevColor, modifier = Modifier.size(18.dp))
                    Spacer(Modifier.width(6.dp))
                    Text(alert.severity, color = sevColor, fontWeight = FontWeight.Bold)
                    if (alert.simulationMode) {
                        Spacer(Modifier.width(6.dp))
                        Text("DEMO / SIMULATION", color = EmergencyOrange, style = MaterialTheme.typography.labelMedium)
                    }
                }
                Text(alert.status, style = MaterialTheme.typography.labelMedium)
            }
            Text(alert.locationName, fontWeight = FontWeight.SemiBold)
            Text(alert.message, style = MaterialTheme.typography.bodyMedium, maxLines = 2)
            Text(
                "${alert.incidentId} • ${alert.alertId} • ${alert.detectedAt}",
                style = MaterialTheme.typography.labelMedium
            )
        }
    }
}
