package com.telesafe.sentinel.parentcontrol.domain.model

import java.util.Date

/**
 * Модель использования приложения
 */
data class AppUsage(
    val id: Long = 0,
    val packageName: String,
    val appName: String,
    val usageTime: Long, // в миллисекундах
    val date: Date,
    val synced: Boolean = false
)

/**
 * Сводка использования приложений за день
 */
data class DailyAppUsageSummary(
    val date: Date,
    val totalUsageTime: Long, // общее время в миллисекундах
    val appUsages: List<AppUsage>,
    val topApps: List<AppUsage> // топ-5 приложений
)

