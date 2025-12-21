package com.telesafe.sentinel.parentcontrol.data.remote.dto

import com.google.gson.annotations.SerializedName

/**
 * DTO для настроек родительского контроля
 */
data class ParentControlSettingsDto(
    @SerializedName("child_device_id")
    val childDeviceId: String,
    @SerializedName("parent_device_id")
    val parentDeviceId: String? = null,
    @SerializedName("age_profile")
    val ageProfile: String, // "preschooler", "teenager", etc.
    @SerializedName("daily_time_limit")
    val dailyTimeLimit: Int, // минуты
    @SerializedName("bedtime_start")
    val bedtimeStart: String, // HH:mm
    @SerializedName("bedtime_end")
    val bedtimeEnd: String,   // HH:mm
    @SerializedName("web_filter_enabled")
    val webFilterEnabled: Boolean,
    @SerializedName("app_blocking_enabled")
    val appBlockingEnabled: Boolean,
    @SerializedName("location_tracking_enabled")
    val locationTrackingEnabled: Boolean,
    @SerializedName("telegram_monitoring_enabled")
    val telegramMonitoringEnabled: Boolean,
    @SerializedName("blocked_apps")
    val blockedApps: List<String> = emptyList(),
    @SerializedName("time_limits")
    val timeLimits: List<TimeLimitDto> = emptyList(),
    @SerializedName("geofences")
    val geofences: List<GeofenceDto> = emptyList()
)

data class TimeLimitDto(
    @SerializedName("type")
    val type: String, // "daily", "app_specific", "schedule"
    @SerializedName("package_name")
    val packageName: String? = null,
    @SerializedName("limit_minutes")
    val limitMinutes: Int,
    @SerializedName("schedule_start")
    val scheduleStart: String? = null,
    @SerializedName("schedule_end")
    val scheduleEnd: String? = null,
    @SerializedName("days_of_week")
    val daysOfWeek: List<Int> = emptyList(),
    @SerializedName("enabled")
    val enabled: Boolean = true
)

data class GeofenceDto(
    @SerializedName("id")
    val id: String,
    @SerializedName("name")
    val name: String,
    @SerializedName("latitude")
    val latitude: Double,
    @SerializedName("longitude")
    val longitude: Double,
    @SerializedName("radius")
    val radius: Float,
    @SerializedName("type")
    val type: String // "home", "school", "custom"
)

