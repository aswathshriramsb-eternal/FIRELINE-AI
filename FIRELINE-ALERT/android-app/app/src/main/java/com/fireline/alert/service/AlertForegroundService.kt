package com.fireline.alert.service

import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.os.IBinder
import androidx.core.app.NotificationCompat
import com.fireline.alert.MainActivity
import com.fireline.alert.data.repository.AlertRepository
import com.fireline.alert.notifications.NotificationHelper

class AlertForegroundService : Service() {
    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        NotificationHelper.ensureChannels(this)
        val openIntent = Intent(this, MainActivity::class.java)
        val pi = PendingIntent.getActivity(
            this,
            0,
            openIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )

        val notification = NotificationCompat.Builder(this, NotificationHelper.CHANNEL_MONITORING)
            .setSmallIcon(android.R.drawable.ic_menu_compass)
            .setContentTitle("FIRELINE ALERT Monitoring Active")
            .setContentText("Listening for wildfire alerts on local WebSocket.")
            .setOngoing(true)
            .setContentIntent(pi)
            .build()

        startForeground(1001, notification)
        RepositoryProvider.get(applicationContext).connectAndSync()
        return START_STICKY
    }
}

object RepositoryProvider {
    @Volatile
    private var instance: AlertRepository? = null

    fun get(context: Context): AlertRepository {
        return instance ?: synchronized(this) {
            instance ?: AlertRepository(context.applicationContext).also { instance = it }
        }
    }
}
