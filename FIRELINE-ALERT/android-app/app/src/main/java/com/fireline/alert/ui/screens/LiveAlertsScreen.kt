package com.fireline.alert.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.fireline.alert.data.model.AlertEntity
import com.fireline.alert.ui.LocalizedStrings
import com.fireline.alert.ui.theme.NavyBg

private fun priorityWeight(sev: String): Int = when (sev.uppercase()) {
    "CRITICAL" -> 4
    "HIGH" -> 3
    "MODERATE", "MEDIUM" -> 2
    else -> 1
}

@Composable
fun LiveAlertsScreen(
    strings: LocalizedStrings,
    alerts: List<AlertEntity>,
    onSelectAlert: (AlertEntity) -> Unit
) {
    var filter by remember { mutableStateOf("ALL") }
    val filtered = remember(alerts, filter) {
        alerts.filter { a ->
            when (filter) {
                "CRITICAL" -> a.severity == "CRITICAL"
                "HIGH" -> a.severity == "HIGH"
                "MODERATE" -> a.severity == "MODERATE" || a.severity == "MEDIUM"
                "LOW" -> a.severity == "LOW"
                "ACKNOWLEDGED" -> a.status == "ACKNOWLEDGED"
                "UNACKNOWLEDGED" -> a.status != "ACKNOWLEDGED"
                else -> true
            }
        }.sortedWith(compareByDescending<AlertEntity> { priorityWeight(it.severity) }.thenByDescending { it.detectedAt })
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(NavyBg)
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Text("${strings.liveAlertsTitle} (${filtered.size})", style = MaterialTheme.typography.headlineSmall)
        LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            items(listOf("ALL", "CRITICAL", "HIGH", "MODERATE", "LOW", "ACKNOWLEDGED", "UNACKNOWLEDGED")) { opt ->
                FilterChip(selected = filter == opt, onClick = { filter = opt }, label = { Text(opt) })
            }
        }

        if (filtered.isEmpty()) {
            Text(strings.noAlerts, style = MaterialTheme.typography.bodyMedium)
        } else {
            LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                items(filtered, key = { it.alertId }) { alert ->
                    AlertSummaryCard(alert = alert, onClick = { onSelectAlert(alert) })
                }
            }
        }
    }
}
