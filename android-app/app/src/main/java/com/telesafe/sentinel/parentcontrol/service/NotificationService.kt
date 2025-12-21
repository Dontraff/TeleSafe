package com.telesafe.sentinel.parentcontrol.service

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.os.Build
import androidx.core.app.NotificationCompat
import com.telesafe.sentinel.R
import com.telesafe.sentinel.parentcontrol.NotificationsActivity

/**
 * Сервис для показа уведомлений родителю
 */
class NotificationService(private val context: Context) {
    
    private val notificationManager: NotificationManager =
        context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
    
    companion object {
        private const val CHANNEL_ID = "telesafe_alerts"
        private const val CHANNEL_NAME = "Уведомления Telesafe"
        private const val NOTIFICATION_ID_BASE = 1000
    }
    
    init {
        createNotificationChannel()
    }
    
    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                CHANNEL_NAME,
                NotificationManager.IMPORTANCE_HIGH
            ).apply {
                description = "Уведомления о безопасности ребенка"
                enableVibration(true)
                enableLights(true)
            }
            notificationManager.createNotificationChannel(channel)
        }
    }
    
    /**
     * Показать уведомление об угрозе
     */
    fun showThreatAlert(
        title: String,
        message: String,
        severity: String = "medium",
        alertId: Long = 0
    ) {
        val intent = Intent(context, NotificationsActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK
            putExtra("alert_id", alertId)
        }
        
        val pendingIntent = PendingIntent.getActivity(
            context,
            alertId.toInt(),
            intent,
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        )
        
        val priority = when (severity) {
            "critical" -> NotificationCompat.PRIORITY_MAX
            "high" -> NotificationCompat.PRIORITY_HIGH
            "medium" -> NotificationCompat.PRIORITY_DEFAULT
            else -> NotificationCompat.PRIORITY_LOW
        }
        
        val icon = when (severity) {
            "critical" -> android.R.drawable.ic_dialog_alert
            "high" -> android.R.drawable.ic_dialog_info
            else -> R.drawable.ic_launcher_foreground
        }
        
        val notification = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(icon)
            .setContentTitle(title)
            .setContentText(message)
            .setStyle(NotificationCompat.BigTextStyle().bigText(message))
            .setPriority(priority)
            .setContentIntent(pendingIntent)
            .setAutoCancel(true)
            .setDefaults(Notification.DEFAULT_ALL)
            .build()
        
        notificationManager.notify((NOTIFICATION_ID_BASE + alertId).toInt(), notification)
    }
    
    /**
     * Показать уведомление о местоположении
     */
    fun showLocationAlert(location: String, address: String? = null) {
        val message = if (address != null) {
            "$location\n$address"
        } else {
            location
        }
        
        val notification = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_menu_mylocation)
            .setContentTitle("Новое местоположение")
            .setContentText(message)
            .setPriority(NotificationCompat.PRIORITY_LOW)
            .setAutoCancel(true)
            .build()
        
        notificationManager.notify(NOTIFICATION_ID_BASE + 1, notification)
    }
    
    /**
     * Показать уведомление о низком заряде батареи
     */
    fun showBatteryAlert(batteryLevel: Int) {
        val notification = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_lock_idle_low_battery)
            .setContentTitle("Низкий заряд батареи")
            .setContentText("У ребенка осталось $batteryLevel% заряда")
            .setPriority(NotificationCompat.PRIORITY_DEFAULT)
            .setAutoCancel(true)
            .build()
        
        notificationManager.notify(NOTIFICATION_ID_BASE + 2, notification)
    }
    
    /**
     * Отменить все уведомления
     */
    fun cancelAll() {
        notificationManager.cancelAll()
    }
}

