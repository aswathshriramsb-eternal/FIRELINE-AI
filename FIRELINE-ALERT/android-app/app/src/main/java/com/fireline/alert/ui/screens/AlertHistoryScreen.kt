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

@Composable
fun AlertHistoryScreen(
    strings: LocalizedStrings,
    alerts: List<AlertEntity>,
    onSelectAlert: (AlertEntity) -> Unit
) {
    var selectedSeverity by remember { mutableStateOf("ALL") }
    var searchQuery by remember { mutableStateOf("") }

    val filtered = remember(alerts, selectedSeverity, searchQuery) {
        val q = searchQuery.trim().lowercase()
        alerts.filter { alert ->
            val sevOk = selectedSeverity == "ALL" || alert.severity == selectedSeverity
            val qOk = q.isBlank() ||
                alert.incidentId.lowercase().contains(q) ||
                alert.locationName.lowercase().contains(q) ||
                alert.detectedAt.lowercase().contains(q)
            sevOk && qOk
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(NavyBg)
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Text(strings.historyTitle, style = MaterialTheme.typography.headlineSmall)

        LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            items(listOf("ALL", "CRITICAL", "HIGH", "MODERATE", "LOW")) { sev ->
                FilterChip(
                    selected = selectedSeverity == sev,
                    onClick = { selectedSeverity = sev },
                    label = { Text(sev) }
                )
            }
        }

        OutlinedTextField(
            value = searchQuery,
            onValueChange = { searchQuery = it },
            label = { Text(strings.searchHint) },
            singleLine = true,
            modifier = Modifier.fillMaxWidth()
        )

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
