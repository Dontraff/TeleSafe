package com.telesafe.sentinel.parentcontrol.domain.model

/**
 * Полные настройки родительского контроля
 */
data class ParentControlSettings(
    val childDeviceId: String,
    val parentDeviceId: String? = null,
    val ageProfile: AgeProfile,
    val dailyTimeLimit: Int, // минуты
    val bedtimeStart: String, // HH:mm
    val bedtimeEnd: String,   // HH:mm
    val webFilterEnabled: Boolean,
    val appBlockingEnabled: Boolean,
    val locationTrackingEnabled: Boolean,
    val telegramMonitoringEnabled: Boolean,
    val blockedApps: List<String> = emptyList(), // package names
    val timeLimits: List<TimeLimit> = emptyList(),
    val geofences: List<Geofence> = emptyList()
)

/**
 * Геозона (виртуальная граница)
 */
data class Geofence(
    val id: String,
    val name: String,
    val latitude: Double,
    val longitude: Double,
    val radius: Float, // метры
    val type: GeofenceType
)

enum class GeofenceType {
    HOME,      // Дом
    SCHOOL,    // Школа
    CUSTOM     // Пользовательская
}

