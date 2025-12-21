package com.telesafe.sentinel.parentcontrol.domain.model

/**
 * Тип лимита времени
 */
enum class TimeLimitType {
    DAILY,           // Общий суточный лимит
    APP_SPECIFIC,    // Лимит для конкретного приложения
    SCHEDULE         // Расписание (например, блокировка в учебное время)
}

/**
 * Модель лимита времени
 */
data class TimeLimit(
    val id: Long = 0,
    val type: TimeLimitType,
    val packageName: String? = null, // null для общего лимита
    val limitMinutes: Int,
    val scheduleStart: String? = null, // HH:mm формат
    val scheduleEnd: String? = null,   // HH:mm формат
    val daysOfWeek: Set<Int> = setOf(1, 2, 3, 4, 5, 6, 7), // 1=Понедельник, 7=Воскресенье
    val enabled: Boolean = true
)

/**
 * Текущий статус лимита времени
 */
data class TimeLimitStatus(
    val limit: TimeLimit,
    val usedMinutes: Int,
    val remainingMinutes: Int,
    val isExceeded: Boolean,
    val isBlocked: Boolean // заблокировано ли сейчас
)

