package com.telesafe.sentinel.parentcontrol.service

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.os.Binder
import android.os.Build
import android.os.IBinder
import androidx.core.app.NotificationCompat
import com.telesafe.sentinel.MainActivity
import com.telesafe.sentinel.R
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

/**
 * Главный сервис родительского контроля, координирующий все подсервисы
 */
class ParentControlService : Service() {

    private val binder = LocalBinder()
    private val serviceScope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    private lateinit var locationTrackingService: LocationTrackingService
    private lateinit var appUsageTrackerService: AppUsageTrackerService
    private lateinit var geofenceManager: GeofenceManager

    private val _isRunning = MutableStateFlow<Boolean>(false)
    val isRunning: StateFlow<Boolean> = _isRunning

    inner class LocalBinder : Binder() {
        fun getService(): ParentControlService = this@ParentControlService
    }

    override fun onCreate() {
        super.onCreate()
        createNotificationChannel()
        geofenceManager = GeofenceManager(this)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_START -> startParentControl()
            ACTION_STOP -> stopParentControl()
        }
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder = binder

    override fun onDestroy() {
        super.onDestroy()
        stopParentControl()
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "Родительский контроль",
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                description = "Сервис родительского контроля Telesafe"
            }
            val notificationManager = getSystemService(NotificationManager::class.java)
            notificationManager.createNotificationChannel(channel)
        }
    }

    private fun createNotification(): Notification {
        val intent = Intent(this, MainActivity::class.java)
        val pendingIntent = PendingIntent.getActivity(
            this, 0, intent,
            PendingIntent.FLAG_IMMUTABLE
        )

        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setContentTitle("Telesafe: Родительский контроль")
            .setContentText("Сервис активен")
            .setSmallIcon(R.drawable.ic_launcher_foreground)
            .setContentIntent(pendingIntent)
            .setOngoing(true)
            .build()
    }

    private fun startParentControl() {
        if (_isRunning.value) return

        startForeground(NOTIFICATION_ID, createNotification())

        // Запускаем отслеживание местоположения
        val locationIntent = Intent(this, LocationTrackingService::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            startForegroundService(locationIntent)
        } else {
            startService(locationIntent)
        }

        // Запускаем мониторинг приложений
        val appUsageIntent = Intent(this, AppUsageTrackerService::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            startForegroundService(appUsageIntent)
        } else {
            startService(appUsageIntent)
        }

        _isRunning.value = true
    }

    private fun stopParentControl() {
        if (!_isRunning.value) return

        // Останавливаем подсервисы
        stopService(Intent(this, LocationTrackingService::class.java))
        stopService(Intent(this, AppUsageTrackerService::class.java))

        _isRunning.value = false
        stopForeground(true)
        stopSelf()
    }

    /**
     * Получить менеджер геозон
     */
    fun getGeofenceManager(): GeofenceManager {
        return geofenceManager
    }

    /**
     * Проверить, запущен ли сервис
     */
    fun isServiceRunning(): Boolean {
        return _isRunning.value
    }

    companion object {
        private const val CHANNEL_ID = "parent_control_channel"
        private const val NOTIFICATION_ID = 1000
        const val ACTION_START = "com.telesafe.sentinel.PARENT_CONTROL_START"
        const val ACTION_STOP = "com.telesafe.sentinel.PARENT_CONTROL_STOP"
    }
}

