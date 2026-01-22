package com.telesafe.guard.notifications

import android.app.Notification
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import com.telesafe.guard.domain.ScreenAnalyzer
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.launch
import java.util.concurrent.ConcurrentHashMap

/**
 * Анализирует PUSH-уведомления (например, Telegram) через NotificationListenerService.
 *
 * Важно:
 * - Пользователь должен вручную включить доступ к уведомлениям для TeleSafe в настройках.
 * - Мы игнорируем уведомления самого TeleSafe, чтобы не уйти в цикл.
 * - Дедуп по hash текста на короткое окно, чтобы не спамить анализом.
 */
class TeleSafeNotificationListenerService : NotificationListenerService() {

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)
    private lateinit var analyzer: ScreenAnalyzer

    // hash -> lastSeenMillis
    private val recent = ConcurrentHashMap<Int, Long>()
    private val dedupWindowMs = 8_000L

    override fun onCreate() {
        super.onCreate()
        analyzer = ScreenAnalyzer(
            notificationHelper = NotificationHelper(this),
            context = this
        )
    }

    override fun onDestroy() {
        scope.cancel()
        super.onDestroy()
    }

    override fun onNotificationPosted(sbn: StatusBarNotification?) {
        if (sbn == null) return

        val pkg = sbn.packageName ?: return
        // Не анализируем собственные уведомления
        if (pkg == packageName) return

        // MVP: только Telegram
        if (pkg != "org.telegram.messenger") return

        val text = extractText(sbn.notification) ?: return
        if (text.isBlank()) return

        val h = text.hashCode()
        val now = System.currentTimeMillis()
        val last = recent[h]
        if (last != null && (now - last) < dedupWindowMs) return
        recent[h] = now

        cleanupOld(now)

        scope.launch {
            // Прогоняем через тот же анализатор, что и для Accessibility
            analyzer.processScreenText(text, pkg)
        }
    }

    private fun cleanupOld(now: Long) {
        // лёгкая уборка, чтобы map не рос
        for ((k, v) in recent) {
            if (now - v > dedupWindowMs * 6) {
                recent.remove(k)
            }
        }
    }

    private fun extractText(n: Notification?): String? {
        if (n == null) return null
        val e = n.extras ?: return null

        val title = e.getCharSequence(Notification.EXTRA_TITLE)?.toString()?.trim().orEmpty()
        val text = e.getCharSequence(Notification.EXTRA_TEXT)?.toString()?.trim().orEmpty()
        val bigText = e.getCharSequence(Notification.EXTRA_BIG_TEXT)?.toString()?.trim().orEmpty()
        val subText = e.getCharSequence(Notification.EXTRA_SUB_TEXT)?.toString()?.trim().orEmpty()

        // Собираем наиболее информативный вариант
        val body = when {
            bigText.isNotBlank() -> bigText
            text.isNotBlank() -> text
            else -> ""
        }

        val parts = listOf(title, subText, body).filter { it.isNotBlank() }
        if (parts.isEmpty()) return null
        return parts.joinToString(separator = "\n")
    }
}

