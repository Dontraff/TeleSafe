package com.telesafe.sentinel.parentcontrol.service

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.app.usage.UsageEvents
import android.app.usage.UsageStatsManager
import android.content.Context
import android.content.Intent
import android.os.Binder
import android.os.Build
import android.os.IBinder
import androidx.core.app.NotificationCompat
import com.telesafe.sentinel.MainActivity
import com.telesafe.sentinel.R
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import java.util.*

/**
 * Сервис для отслеживания использования приложений
 */
class AppUsageTrackerService : Service() {

    private val binder = LocalBinder()
    private val serviceScope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    private lateinit var usageStatsManager: UsageStatsManager

    private val _dailyUsage = MutableStateFlow<Map<String, Long>>(emptyMap())
    val dailyUsage: StateFlow<Map<String, Long>> = _dailyUsage

    private val _totalUsageToday = MutableStateFlow<Long>(0)
    val totalUsageToday: StateFlow<Long> = _totalUsageToday

    private var trackingJob: Job? = null

    inner class LocalBinder : Binder() {
        fun getService(): AppUsageTrackerService = this@AppUsageTrackerService
    }

    override fun onCreate() {
        super.onCreate()
        createNotificationChannel()
        usageStatsManager = getSystemService(Context.USAGE_STATS_SERVICE) as UsageStatsManager
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        startForeground(NOTIFICATION_ID, createNotification())
        startTracking()
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder = binder

    override fun onDestroy() {
        super.onDestroy()
        stopTracking()
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "Мониторинг приложений",
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                description = "Отслеживание использования приложений"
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
            .setContentTitle("Telesafe: Мониторинг приложений")
            .setContentText("Отслеживание использования активно")
            .setSmallIcon(R.drawable.ic_launcher_foreground)
            .setContentIntent(pendingIntent)
            .setOngoing(true)
            .build()
    }

    private fun startTracking() {
        trackingJob = serviceScope.launch {
            while (isActive) {
                updateUsageStats()
                delay(TRACKING_INTERVAL_MS)
            }
        }
    }

    private fun stopTracking() {
        trackingJob?.cancel()
    }

    private fun updateUsageStats() {
        val endTime = System.currentTimeMillis()
        val startTime = getStartOfDay()

        val usageMap = mutableMapOf<String, Long>()
        var totalUsage = 0L

        try {
            val usageEvents = usageStatsManager.queryEvents(startTime, endTime)
            val eventMap = mutableMapOf<String, Long>()

            while (usageEvents.hasNextEvent()) {
                val event = UsageEvents.Event()
                usageEvents.getNextEvent(event)

                when (event.eventType) {
                    UsageEvents.Event.ACTIVITY_RESUMED -> {
                        eventMap[event.packageName] = event.timeStamp
                    }
                    UsageEvents.Event.ACTIVITY_PAUSED -> {
                        val startTime = eventMap[event.packageName]
                        if (startTime != null) {
                            val duration = event.timeStamp - startTime
                            usageMap[event.packageName] = (usageMap[event.packageName] ?: 0) + duration
                            totalUsage += duration
                            eventMap.remove(event.packageName)
                        }
                    }
                }
            }

            // Обрабатываем активные приложения
            val currentTime = System.currentTimeMillis()
            eventMap.forEach { (packageName, startTime) ->
                val duration = currentTime - startTime
                usageMap[packageName] = (usageMap[packageName] ?: 0) + duration
                totalUsage += duration
            }

            _dailyUsage.value = usageMap
            _totalUsageToday.value = totalUsage
            
            // Сохраняем в локальную БД
            serviceScope.launch {
                try {
                    val database = com.telesafe.sentinel.parentcontrol.data.local.database.ParentControlDatabase.getDatabase(this@AppUsageTrackerService)
                    val date = java.text.SimpleDateFormat("yyyy-MM-dd", java.util.Locale.getDefault()).format(java.util.Date())
                    val packageManager = this@AppUsageTrackerService.packageManager
                    
                    usageMap.forEach { (packageName, usageTime) ->
                        val appName = try {
                            packageManager.getApplicationLabel(packageManager.getApplicationInfo(packageName, 0)).toString()
                        } catch (e: Exception) {
                            packageName
                        }
                        
                        val usageEntity = com.telesafe.sentinel.parentcontrol.data.local.entities.AppUsageEntity(
                            packageName = packageName,
                            appName = appName,
                            usageTime = usageTime,
                            date = date,
                            synced = false
                        )
                        database.appUsageDao().insertUsage(usageEntity)
                    }
                } catch (e: Exception) {
                    android.util.Log.e("AppUsageTrackerService", "Ошибка сохранения в БД", e)
                }
            }
        } catch (e: Exception) {
            e.printStackTrace()
        }
    }

    /**
     * Получить статистику использования за день
     */
    fun getDailyUsageStats(): Map<String, Long> {
        return _dailyUsage.value
    }

    /**
     * Получить общее время использования за сегодня
     */
    fun getTotalUsageToday(): Long {
        return _totalUsageToday.value
    }

    /**
     * Получить статистику использования для конкретного приложения
     */
    fun getAppUsage(packageName: String): Long {
        return _dailyUsage.value[packageName] ?: 0
    }

    /**
     * Получить топ N приложений по использованию
     */
    fun getTopApps(limit: Int = 10): List<Pair<String, Long>> {
        return _dailyUsage.value.toList()
            .sortedByDescending { it.second }
            .take(limit)
    }

    private fun getStartOfDay(): Long {
        val calendar = Calendar.getInstance()
        calendar.set(Calendar.HOUR_OF_DAY, 0)
        calendar.set(Calendar.MINUTE, 0)
        calendar.set(Calendar.SECOND, 0)
        calendar.set(Calendar.MILLISECOND, 0)
        return calendar.timeInMillis
    }

    companion object {
        private const val CHANNEL_ID = "app_usage_tracking_channel"
        private const val NOTIFICATION_ID = 1002
        private const val TRACKING_INTERVAL_MS = 60000L // 1 минута
    }
}

