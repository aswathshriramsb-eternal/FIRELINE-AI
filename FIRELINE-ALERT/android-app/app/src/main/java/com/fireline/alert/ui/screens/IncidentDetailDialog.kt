package com.fireline.alert.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.fireline.alert.data.model.AlertEntity
import com.fireline.alert.ui.LocalizedStrings
import com.fireline.alert.ui.theme.*

@Composable
fun IncidentDetailDialog(
    strings: LocalizedStrings,
    alert: AlertEntity,
    onDismiss: () -> Unit,
    onAcknowledge: (String) -> Unit
) {
    val sevColor = severityColor(alert.severity)
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = NavyCard,
        title = {
            Column {
                Text(
                    text = if (alert.simulationMode) "[DEMO / SIMULATION] ${alert.channel} · ${alert.severity}" else "${alert.channel} · ${alert.severity} ALERT",
                    color = sevColor,
                    fontWeight = FontWeight.Bold
                )
                Text(alert.locationName, style = MaterialTheme.typography.titleMedium)
            }
        },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                DetailRow("Alert ID", alert.alertId)
                DetailRow("Incident ID", alert.incidentId)
                DetailRow("Channel", alert.channel)
                DetailRow("Event Type", alert.eventType)
                DetailRow("Source", alert.source)
                DetailRow("Mode", if (alert.simulationMode) "DEMO / SIMULATION" else "Observed")
                DetailRow("Status", alert.status)
                DetailRow("Zone", alert.affectedZone)
                DetailRow("Coordinates", "${alert.latitude}, ${alert.longitude}")
                DetailRow("Detected At", alert.detectedAt)
                alert.approvedBy?.let { DetailRow("Approved By", it) }
                alert.matchExplanation?.let {
                    Text("Geo-Match: $it", style = MaterialTheme.typography.labelMedium, color = SafeGreen)
                }
                Spacer(Modifier.height(4.dp))
                Text(alert.message, style = MaterialTheme.typography.bodyMedium)
                if (alert.messageTa.isNotBlank() && alert.messageTa != alert.message) {
                    Text(alert.messageTa, style = MaterialTheme.typography.labelMedium)
                }
            }
        },
        confirmButton = {
            if (alert.channel == "OPERATIONS" && alert.status != "ACKNOWLEDGED") {
                Button(onClick = { onAcknowledge(alert.alertId) }) {
                    Text(strings.acknowledge)
                }
            } else if (alert.status == "ACKNOWLEDGED") {
                Text(strings.acknowledged, color = SafeGreen, fontWeight = FontWeight.SemiBold)
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) {
                Text(strings.close)
            }
        }
    )
}

@Composable
private fun DetailRow(label: String, value: String) {
    Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
        Text(label, style = MaterialTheme.typography.labelMedium)
        Text(value, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Medium)
    }
}
