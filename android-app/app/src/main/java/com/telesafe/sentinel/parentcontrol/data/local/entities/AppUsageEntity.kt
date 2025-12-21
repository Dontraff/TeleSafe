package com.telesafe.sentinel.parentcontrol.data.local.entities

import androidx.room.Entity
import androidx.room.PrimaryKey

/**
 * Entity для хранения статистики использования приложений
 */
@Entity(tableName = "app_usage")
data class AppUsageEntity(
    @PrimaryKey(autoGenerate = true)
    val id: Long = 0,
    val packageName: String,
    val appName: String,
    val usageTime: Long, // в миллисекундах
    val date: String, // YYYY-MM-DD
    val synced: Boolean = false
)

