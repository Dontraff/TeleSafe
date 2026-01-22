package com.telesafe.guard.notifications

import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.graphics.Color
import androidx.core.app.NotificationCompat
import com.telesafe.guard.R
import com.telesafe.guard.domain.RiskResult

class NotificationHelper(private val context: Context) {

    private val manager =
        context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager

    private val channelId = "telesafe_risk_channel"

    init {
        createChannel()
    }

    private fun createChannel() {
        val channel = NotificationChannel(
            channelId,
            "TeleSafe предупреждения",
            NotificationManager.IMPORTANCE_HIGH
        ).apply {
            description = "Уведомления о возможной социальной инженерии"
            enableLights(true)
            lightColor = Color.RED
        }
        manager.createNotificationChannel(channel)
    }

    fun showRiskNotification(packageName: String, risk: RiskResult) {
        val title = "Возможная попытка мошенничества"
        val text = when {
            risk.riskScore >= 0.8f -> "Высокий риск: не сообщайте коды и пароли, не подтверждайте переводы."
            risk.riskScore >= 0.6f -> "Повышенный риск: перепроверьте собеседника, не спешите выполнять инструкции."
            else -> "Подозрительная активность замечена."
        }

        val notification = NotificationCompat.Builder(context, channelId)
            .setSmallIcon(android.R.drawable.ic_dialog_alert)
            .setContentTitle(title)
            .setContentText(text)
            .setStyle(
                NotificationCompat.BigTextStyle().bigText(
                    "$text\n\nПриложение: $packageName\nПричина: ${risk.reason}"
                )
            )
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setAutoCancel(true)
            .build()

        manager.notify(1001, notification)
    }
}

