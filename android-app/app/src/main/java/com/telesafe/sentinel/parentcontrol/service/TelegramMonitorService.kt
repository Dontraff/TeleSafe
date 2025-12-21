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
import com.telesafe.sentinel.service.ApiService
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch

/**
 * Сервис для мониторинга Telegram сообщений и получения уведомлений об угрозах
 */
class TelegramMonitorService : Service() {
    
    private val binder = LocalBinder()
    private val serviceScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val apiService = ApiService()
    
    private val _threatsDetected = MutableStateFlow<Int>(0)
    val threatsDetected: StateFlow<Int> = _threatsDetected
    
    private val _lastThreat = MutableStateFlow<String?>(null)
    val lastThreat: StateFlow<String?> = _lastThreat
    
    private var childDeviceId: String = ""
    private var backendUrl: String = ""
    
    inner class LocalBinder : Binder() {
        fun getService(): TelegramMonitorService = this@TelegramMonitorService
    }
    
    override fun onCreate() {
        super.onCreate()
        createNotificationChannel()
        
        // Получаем настройки
        val prefs = getSharedPreferences("settings", Context.MODE_PRIVATE)
        childDeviceId = prefs.getString("child_device_id", "device_${System.currentTimeMillis()}") 
            ?: "device_${System.currentTimeMillis()}"
        // Для эмулятора: http://10.0.2.2:8020, для реального устройства: http://YOUR_IP:8020
        backendUrl = prefs.getString("backend_url", "http://10.0.2.2:8020") ?: "http://10.0.2.2:8020"
    }
    
    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        startForeground(NOTIFICATION_ID, createNotification())
        startMonitoring()
        return START_STICKY
    }
    
    override fun onBind(intent: Intent?): IBinder = binder
    
    override fun onDestroy() {
        super.onDestroy()
    }
    
    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "Мониторинг Telegram",
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                description = "Мониторинг сообщений и файлов в Telegram"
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
            .setContentTitle("Telesafe: Мониторинг Telegram")
            .setContentText("Анализ сообщений активен")
            .setSmallIcon(R.drawable.ic_launcher_foreground)
            .setContentIntent(pendingIntent)
            .setOngoing(true)
            .build()
    }
    
    private fun startMonitoring() {
        serviceScope.launch {
            while (true) {
                try {
                    // Проверяем новые уведомления об угрозах
                    val alerts = apiService.getAlerts(backendUrl, childDeviceId, unreadOnly = true)
                    
                    // Фильтруем только угрозы из Telegram
                    val telegramThreats = alerts.filter { alert ->
                        val alertType = alert.optString("alert_type", "")
                        alertType in listOf(
                            "telegram_fraud",
                            "telegram_bullying",
                            "telegram_grooming",
                            "dangerous_file",
                            "suspicious_telegram"
                        )
                    }
                    
                    if (telegramThreats.isNotEmpty()) {
                        _threatsDetected.value = telegramThreats.size
                        val latestThreat = telegramThreats.first()
                        _lastThreat.value = latestThreat.optString("message", "")
                        
                        // Показываем уведомление
                        val notificationService = NotificationService(this@TelegramMonitorService)
                        val severity = latestThreat.optString("severity", "medium")
                        val alertType = latestThreat.optString("alert_type", "")
                        val title = when (alertType) {
                            "telegram_fraud" -> "⚠️ Мошенничество в Telegram"
                            "telegram_bullying" -> "⚠️ Буллинг в Telegram"
                            "telegram_grooming" -> "🚨 Опасный контакт"
                            "dangerous_file" -> "🚨 Опасный файл"
                            else -> "⚠️ Угроза в Telegram"
                        }
                        notificationService.showThreatAlert(
                            title,
                            latestThreat.optString("message", ""),
                            severity,
                            latestThreat.optLong("id", 0)
                        )
                    }
                } catch (e: Exception) {
                    android.util.Log.e("TelegramMonitorService", "Ошибка мониторинга", e)
                }
                
                delay(10000) // Проверяем каждые 10 секунд
            }
        }
    }
    
    companion object {
        private const val CHANNEL_ID = "telegram_monitor"
        private const val NOTIFICATION_ID = 2001
    }
}

