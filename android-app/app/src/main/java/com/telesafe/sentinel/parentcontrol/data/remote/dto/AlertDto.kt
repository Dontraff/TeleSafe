package com.telesafe.sentinel.parentcontrol.data.remote.dto

import com.google.gson.annotations.SerializedName

/**
 * DTO для уведомления
 */
data class AlertDto(
    @SerializedName("id")
    val id: Long? = null,
    @SerializedName("child_device_id")
    val childDeviceId: String,
    @SerializedName("alert_type")
    val alertType: String, // "low_battery", "geofence_exit", etc.
    @SerializedName("message")
    val message: String,
    @SerializedName("severity")
    val severity: String, // "low", "medium", "high"
    @SerializedName("timestamp")
    val timestamp: String, // ISO 8601 format
    @SerializedName("read")
    val read: Boolean = false,
    @SerializedName("metadata")
    val metadata: Map<String, String> = emptyMap()
)

