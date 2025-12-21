package com.telesafe.sentinel.parentcontrol.domain.model

import java.util.Date

/**
 * Тип уведомления
 */
enum class AlertType {
    LOW_BATTERY,              // Низкий заряд батареи
    GEOFENCE_EXIT,            // Выход из геозоны
    GEOFENCE_ENTER,           // Вход в геозону
    TIME_LIMIT_EXCEEDED,      // Превышен лимит времени
    APP_BLOCKED_ATTEMPT,      // Попытка запустить заблокированное приложение
    SUSPICIOUS_TELEGRAM,      // Подозрительная активность в Telegram
    WEB_BLOCKED,              // Попытка открыть заблокированный сайт
    UNKNOWN_NUMBER_CALL        // Звонок с неизвестного номера
}

/**
 * Уровень серьезности уведомления
 */
enum class AlertSeverity {
    LOW,      // Информационное
    MEDIUM,   // Важное
    HIGH      // Критическое
}

/**
 * Модель уведомления для родителя
 */
data class Alert(
    val id: Long = 0,
    val childDeviceId: String,
    val alertType: AlertType,
    val message: String,
    val severity: AlertSeverity,
    val timestamp: Date,
    val read: Boolean = false,
    val metadata: Map<String, String> = emptyMap() // Дополнительные данные
)

