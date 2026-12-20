package com.fireline.alert

import android.Manifest
import android.content.Intent
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.History
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Map
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import com.fireline.alert.notifications.NotificationHelper
import com.fireline.alert.ui.AppStrings
import com.fireline.alert.ui.MainViewModel
import com.fireline.alert.ui.screens.*
import com.fireline.alert.ui.theme.FirelineAlertTheme
import com.fireline.alert.ui.theme.NavySurface

class MainActivity : ComponentActivity() {
    private val viewModel: MainViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        NotificationHelper.ensureChannels(this)
        handleAlertIntent(intent)

        setContent {
            FirelineAlertTheme {
                val alerts by viewModel.alerts.collectAsState()
                val connectionState by viewModel.connectionState.collectAsState()
                val settings by viewModel.settings.collectAsState()
                val selectedAlert by viewModel.selectedAlert.collectAsState()
                val statusBanner by viewModel.statusBanner.collectAsState()
                val hasPermission by viewModel.hasNotificationPermission.collectAsState()
                val lastSyncAt by viewModel.lastSyncAt.collectAsState()
                val localities by viewModel.localities.collectAsState()
                val strings = remember(settings.language) { AppStrings.of(settings.language) }

                var currentTab by remember { mutableIntStateOf(0) }
                val snackbarHostState = remember { SnackbarHostState() }

                val permissionLauncher = rememberLauncherForActivityResult(
                    contract = ActivityResultContracts.RequestPermission()
                ) {
                    viewModel.refreshPermissionStatus()
                }

                LaunchedEffect(Unit) {
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU && !hasPermission) {
                        permissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
                    }
                }

                LaunchedEffect(statusBanner) {
                    val msg = statusBanner ?: return@LaunchedEffect
                    snackbarHostState.showSnackbar(msg)
                    viewModel.clearBanner()
                }

                Scaffold(
                    snackbarHost = { SnackbarHost(snackbarHostState) },
                    bottomBar = {
                        NavigationBar(containerColor = NavySurface) {
                            val tabs = listOf(
                                Triple(0, strings.navHome, Icons.Default.Home),
                                Triple(1, strings.navLive, Icons.Default.Warning),
                                Triple(2, strings.navMap, Icons.Default.Map),
                                Triple(3, strings.navHistory, Icons.Default.History),
                                Triple(4, strings.navSettings, Icons.Default.Settings)
                            )
                            tabs.forEach { (idx, label, icon) ->
                                NavigationBarItem(
                                    selected = currentTab == idx,
                                    onClick = { currentTab = idx },
                                    icon = { Icon(icon, contentDescription = label) },
                                    label = { Text(label) }
                                )
                            }
                        }
                    }
                ) { innerPadding ->
                    Box(modifier = Modifier.padding(innerPadding)) {
                        when (currentTab) {
                            0 -> HomeDashboardScreen(
                                strings = strings,
                                alerts = alerts,
                                connectionState = connectionState,
                                demoMode = settings.demoMode,
                                hasPermission = hasPermission,
                                serverUrl = settings.httpBaseUrl,
                                lastSyncAt = lastSyncAt,
                                onRequestPermission = {
                                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                                        permissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
                                    }
                                },
                                onSync = viewModel::syncNow,
                                onSelectAlert = viewModel::selectAlert,
                                onNavigateHistory = { currentTab = 3 },
                                onNavigateSettings = { currentTab = 4 }
                            )
                            1 -> LiveAlertsScreen(strings = strings, alerts = alerts, onSelectAlert = viewModel::selectAlert)
                            2 -> IncidentMapScreen(strings = strings, alerts = alerts, connectionState = connectionState, onSelectAlert = viewModel::selectAlert)
                            3 -> AlertHistoryScreen(strings = strings, alerts = alerts, onSelectAlert = viewModel::selectAlert)
                            4 -> SettingsScreen(
                                strings = strings,
                                settings = settings,
                                localities = localities,
                                onUpdateSettings = viewModel::updateSettings,
                                onSubscribeCommunity = viewModel::subscribeCommunityArea,
                                onTestConnection = viewModel::testConnection,
                                onReconnect = viewModel::reconnect,
                                onTestNotification = viewModel::sendTestNotification,
                                onTriggerDemoAlert = viewModel::triggerDemoAlert
                            )
                        }
                    }
                }

                selectedAlert?.let { alert ->
                    IncidentDetailDialog(
                        strings = strings,
                        alert = alert,
                        onDismiss = { viewModel.selectAlert(null) },
                        onAcknowledge = viewModel::acknowledgeAlert
                    )
                }
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handleAlertIntent(intent)
    }

    private fun handleAlertIntent(intent: Intent?) {
        val alertId = intent?.getStringExtra(NotificationHelper.EXTRA_ALERT_ID)
        if (!alertId.isNullOrBlank()) {
            viewModel.openAlertById(alertId)
        }
    }
}
