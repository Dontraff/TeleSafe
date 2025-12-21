package com.telesafe.sentinel.parentcontrol.data.remote.dto

import com.google.gson.annotations.SerializedName

/**
 * DTO для отчета об использовании приложений
 */
data class AppUsageReportDto(
    @SerializedName("child_device_id")
    val childDeviceId: String,
    @SerializedName("date")
    val date: String, // YYYY-MM-DD
    @SerializedName("usage")
    val usage: List<AppUsageItemDto>
)

data class AppUsageItemDto(
    @SerializedName("package_name")
    val packageName: String,
    @SerializedName("app_name")
    val appName: String,
    @SerializedName("usage_time")
    val usageTime: Int // секунды
)

