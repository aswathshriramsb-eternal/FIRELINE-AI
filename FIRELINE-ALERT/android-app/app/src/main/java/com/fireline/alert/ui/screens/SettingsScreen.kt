package com.fireline.alert.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.fireline.alert.data.local.AppSettings
import com.fireline.alert.ui.LocalizedStrings
import com.fireline.alert.ui.theme.*

@Composable
fun SettingsScreen(
    strings: LocalizedStrings,
    settings: AppSettings,
    onUpdateSettings: ((AppSettings) -> AppSettings) -> Unit,
    onTestConnection: () -> Unit,
    onReconnect: () -> Unit,
    onTestNotification: () -> Unit,
    onTriggerDemoAlert: (String, String, Double, Double, String) -> Unit
) {
    var host by remember(settings.serverHost) { mutableStateOf(settings.serverHost) }
    var port by remember(settings.serverPort) { mutableStateOf(settings.serverPort.toString()) }
    var demoLocation by remember { mutableStateOf("Coonoor Ridge Sector B") }
    var demoSeverity by remember { mutableStateOf("HIGH") }
    var demoMessage by remember { mutableStateOf("Simulated wildfire spread approaching road corridor.") }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(NavyBg)
            .verticalScroll(rememberScrollState())
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Text(strings.settingsTitle, style = MaterialTheme.typography.headlineSmall)

        Card(
            colors = CardDefaults.cardColors(containerColor = NavyCard),
            border = BorderStroke(1.dp, NavyBorder)
        ) {
            Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("Backend Connection (Local Wi-Fi / LAN)", style = MaterialTheme.typography.titleMedium)
                OutlinedTextField(
                    value = host,
                    onValueChange = { host = it },
                    label = { Text("Backend IP / Hostname (e.g. 192.168.1.42 or 10.0.2.2)") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                OutlinedTextField(
                    value = port,
                    onValueChange = { port = it.filter(Char::isDigit) },
                    label = { Text("Port (default 8010)") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(onClick = onTestConnection, modifier = Modifier.weight(1f)) {
                        Text(strings.testConnection)
                    }
                    Button(
                        onClick = {
                            val parsedPort = port.toIntOrNull()?.coerceIn(1, 65535) ?: 8010
                            onUpdateSettings { it.copy(serverHost = host.trim(), serverPort = parsedPort) }
                            onReconnect()
                        },
                        modifier = Modifier.weight(1f)
                    ) {
                        Text(strings.saveReconnect)
                    }
                }
            }
        }

        Card(
            colors = CardDefaults.cardColors(containerColor = NavyCard),
            border = BorderStroke(1.dp, NavyBorder)
        ) {
            Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Notifications, Theme & Language", style = MaterialTheme.typography.titleMedium)
                SwitchRow("Enable Fire Alert Notifications", settings.notificationsEnabled) { checked ->
                    onUpdateSettings { it.copy(notificationsEnabled = checked) }
                }
                SwitchRow("Critical Alert Sound & Vibration", settings.criticalSoundEnabled) { checked ->
                    onUpdateSettings { it.copy(criticalSoundEnabled = checked) }
                }
                SwitchRow("Foreground Monitoring Service (Local Wi-Fi)", settings.foregroundMonitoringEnabled) { checked ->
                    onUpdateSettings { it.copy(foregroundMonitoringEnabled = checked) }
                }
                SwitchRow("Demo Mode Badge", settings.demoMode) { checked ->
                    onUpdateSettings { it.copy(demoMode = checked) }
                }

                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    listOf("en" to "English", "ta" to "தமிழ் (Tamil)").forEach { (code, label) ->
                        FilterChip(
                            selected = settings.language == code,
                            onClick = { onUpdateSettings { it.copy(language = code) } },
                            label = { Text(label) }
                        )
                    }
                }

                OutlinedButton(onClick = onTestNotification, modifier = Modifier.fillMaxWidth()) {
                    Text("Send Local Test Notification")
                }
            }
        }

        Card(
            colors = CardDefaults.cardColors(containerColor = NavyCard),
            border = BorderStroke(1.dp, EmergencyOrange)
        ) {
            Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("DEMO MODE — Simulated Alert Trigger", color = EmergencyOrange, style = MaterialTheme.typography.titleMedium)
                Text(
                    "Triggers POST /api/demo/trigger-alert (clearly labelled DEMO / SIMULATION; never sends public warnings).",
                    style = MaterialTheme.typography.labelMedium
                )
                OutlinedTextField(
                    value = demoLocation,
                    onValueChange = { demoLocation = it },
                    label = { Text("Location Name") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    listOf("MODERATE", "HIGH", "CRITICAL").forEach { sev ->
                        FilterChip(
                            selected = demoSeverity == sev,
                            onClick = { demoSeverity = sev },
                            label = { Text(sev) }
                        )
                    }
                }
                OutlinedTextField(
                    value = demoMessage,
                    onValueChange = { demoMessage = it },
                    label = { Text("Alert Message") },
                    modifier = Modifier.fillMaxWidth()
                )
                Button(
                    onClick = { onTriggerDemoAlert(demoLocation, demoSeverity, 11.353, 76.7959, demoMessage) },
                    colors = ButtonDefaults.buttonColors(containerColor = EmergencyRed),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text(strings.triggerDemo)
                }
            }
        }

        Card(
            colors = CardDefaults.cardColors(containerColor = NavySurface),
            border = BorderStroke(1.dp, NavyBorder)
        ) {
            Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("About FIRELINE ALERT", style = MaterialTheme.typography.titleMedium)
                Text("Version 1.0.0 • Standalone Nilgiris Wildfire Early Warning Companion", style = MaterialTheme.typography.labelMedium)
                Text("Room DB + OkHttp WebSocket + Retrofit + NotificationManager", style = MaterialTheme.typography.labelMedium)
            }
        }
    }
}

@Composable
private fun SwitchRow(label: String, checked: Boolean, onCheckedChange: (Boolean) -> Unit) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically
    ) {
        Text(label, modifier = Modifier.weight(1f))
        Switch(checked = checked, onCheckedChange = onCheckedChange)
    }
}
