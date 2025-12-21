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
import com.telesafe.sentinel.parentcontrol.domain.model.TimeLimit
import com.telesafe.sentinel.parentcontrol.domain.model.TimeLimitType
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import java.util.*

/**
 * Сервис для принудительного ограничения времени использования устройства
 */
class TimeLimitEnforcerService : Service() {

    private val binder = LocalBinder()
    private val serviceScope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    private val _activeLimits = MutableStateFlow<List<TimeLimit>>(emptyList())
    val activeLimits: StateFlow<List<TimeLimit>> = _activeLimits

    private val _timeLimitStatus = MutableStateFlow<Map<String, TimeLimitStatus>>(emptyMap())
    val timeLimitStatus: StateFlow<Map<String, TimeLimitStatus>> = _timeLimitStatus

    private var enforcementJob: Job? = null
    private var appUsageTracker: AppUsageTrackerService? = null

    inner class LocalBinder : Binder() {
        fun getService(): TimeLimitEnforcerService = this@TimeLimitEnforcerService
    }

    override fun onCreate() {
        super.onCreate()
        createNotificationChannel()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        startForeground(NOTIFICATION_ID, createNotification())
        startEnforcement()
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder = binder

    override fun onDestroy() {
        super.onDestroy()
        stopEnforcement()
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "Контроль времени",
                NotificationManager.IMPORTANCE_HIGH
            ).apply {
                description = "Контроль времени использования устройства"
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
            .setContentTitle("Telesafe: Контроль времени")
            .setContentText("Мониторинг времени использования")
            .setSmallIcon(R.drawable.ic_launcher_foreground)
            .setContentIntent(pendingIntent)
            .setOngoing(true)
            .build()
    }

    private fun startEnforcement() {
        enforcementJob = serviceScope.launch {
            while (isActive) {
                checkTimeLimits()
                delay(ENFORCEMENT_CHECK_INTERVAL_MS)
            }
        }
    }

    private fun stopEnforcement() {
        enforcementJob?.cancel()
    }

    private suspend fun checkTimeLimits() {
        val currentTime = System.currentTimeMillis()
        val calendar = Calendar.getInstance()
        val currentHour = calendar.get(Calendar.HOUR_OF_DAY)
        val currentMinute = calendar.get(Calendar.MINUTE)
        val currentDayOfWeek = calendar.get(Calendar.DAY_OF_WEEK)
        
        val statusMap = mutableMapOf<String, TimeLimitStatus>()

        _activeLimits.value.forEach { limit ->
            if (!limit.enabled) return@forEach

            when (limit.type) {
                TimeLimitType.DAILY -> {
                    // Проверяем общий суточный лимит
                    val usedMinutes = getTotalUsageToday() / 60_000 // конвертируем в минуты
                    val remaining = limit.limitMinutes - usedMinutes
                    val isExceeded = usedMinutes >= limit.limitMinutes
                    val isBlocked = isExceeded

                    statusMap["daily"] = TimeLimitStatus(
                        limit = limit,
                        usedMinutes = usedMinutes.toInt(),
                        remainingMinutes = remaining.toInt().coerceAtLeast(0),
                        isExceeded = isExceeded,
                        isBlocked = isBlocked
                    )

                    if (isBlocked) {
                        blockDevice()
                    }
                }
                TimeLimitType.APP_SPECIFIC -> {
                    // Проверяем лимит для конкретного приложения
                    limit.packageName?.let { packageName ->
                        val usedMinutes = getAppUsage(packageName) / 60_000
                        val remaining = limit.limitMinutes - usedMinutes
                        val isExceeded = usedMinutes >= limit.limitMinutes
                        val isBlocked = isExceeded

                        statusMap[packageName] = TimeLimitStatus(
                            limit = limit,
                            usedMinutes = usedMinutes.toInt(),
                            remainingMinutes = remaining.toInt().coerceAtLeast(0),
                            isExceeded = isExceeded,
                            isBlocked = isBlocked
                        )

                        if (isBlocked) {
                            blockApp(packageName)
                        }
                    }
                }
                TimeLimitType.SCHEDULE -> {
                    // Проверяем расписание
                    val currentTimeStr = String.format("%02d:%02d", currentHour, currentMinute)
                    val scheduleStart = limit.scheduleStart ?: return@forEach
                    val scheduleEnd = limit.scheduleEnd ?: return@forEach
                    
                    val isInSchedule = isTimeInRange(currentTimeStr, scheduleStart, scheduleEnd)
                    val isDayAllowed = limit.daysOfWeek.contains(currentDayOfWeek)

                    val isBlocked = isInSchedule && isDayAllowed

                    statusMap["schedule_${limit.id}"] = TimeLimitStatus(
                        limit = limit,
                        usedMinutes = 0,
                        remainingMinutes = 0,
                        isExceeded = false,
                        isBlocked = isBlocked
                    )

                    if (isBlocked) {
                        blockDevice()
                    }
                }
            }
        }

        _timeLimitStatus.value = statusMap
    }

    private fun isTimeInRange(current: String, start: String, end: String): Boolean {
        val currentMinutes = timeToMinutes(current)
        val startMinutes = timeToMinutes(start)
        val endMinutes = timeToMinutes(end)

        return if (startMinutes <= endMinutes) {
            currentMinutes >= startMinutes && currentMinutes <= endMinutes
        } else {
            // Расписание переходит через полночь
            currentMinutes >= startMinutes || currentMinutes <= endMinutes
        }
    }

    private fun timeToMinutes(time: String): Int {
        val parts = time.split(":")
        return parts[0].toInt() * 60 + parts[1].toInt()
    }

    private fun getTotalUsageToday(): Long {
        // Получаем общее время использования за сегодня
        // Интеграция с AppUsageTrackerService
        return appUsageTracker?.getTotalUsageToday()?.value ?: 0L
    }

    private fun getAppUsage(packageName: String): Long {
        // Получаем время использования конкретного приложения
        return appUsageTracker?.getAppUsage(packageName) ?: 0L
    }

    private fun blockDevice() {
        // Блокируем устройство (переводим на экран блокировки)
        // Требует специальных разрешений (Device Admin или Accessibility Service)
        // В реальной реализации используйте DevicePolicyManager или AccessibilityService
    }

    private fun blockApp(packageName: String) {
        // Блокируем конкретное приложение
        // Требует Accessibility Service или Device Admin
        // В реальной реализации используйте AccessibilityService для закрытия приложения
    }

    /**
     * Установить лимиты времени
     */
    fun setTimeLimits(limits: List<TimeLimit>) {
        _activeLimits.value = limits
    }

    /**
     * Установить ссылку на AppUsageTrackerService
     */
    fun setAppUsageTracker(tracker: AppUsageTrackerService) {
        appUsageTracker = tracker
    }

    /**
     * Получить статус лимита времени
     */
    fun getTimeLimitStatus(limitId: String): TimeLimitStatus? {
        return _timeLimitStatus.value[limitId]
    }

    companion object {
        private const val CHANNEL_ID = "time_limit_enforcer_channel"
        private const val NOTIFICATION_ID = 1003
        private const val ENFORCEMENT_CHECK_INTERVAL_MS = 30000L // 30 секунд
    }
}

/**
 * Статус лимита времени
 */
data class TimeLimitStatus(
    val limit: TimeLimit,
    val usedMinutes: Int,
    val remainingMinutes: Int,
    val isExceeded: Boolean,
    val isBlocked: Boolean
)

