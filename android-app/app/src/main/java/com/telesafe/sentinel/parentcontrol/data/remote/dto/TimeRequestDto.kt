package com.telesafe.sentinel.parentcontrol.data.remote.dto

import com.google.gson.annotations.SerializedName

/**
 * DTO для запроса дополнительного времени
 */
data class TimeRequestDto(
    @SerializedName("child_device_id")
    val childDeviceId: String,
    @SerializedName("requested_minutes")
    val requestedMinutes: Int,
    @SerializedName("reason")
    val reason: String? = null
)

data class TimeRequestResponseDto(
    @SerializedName("ok")
    val ok: Boolean,
    @SerializedName("approved")
    val approved: Boolean,
    @SerializedName("granted_minutes")
    val grantedMinutes: Int? = null,
    @SerializedName("message")
    val message: String
)

