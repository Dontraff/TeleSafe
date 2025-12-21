package com.telesafe.sentinel.parentcontrol.data.remote.dto

import com.google.gson.annotations.SerializedName

/**
 * DTO для местоположения
 */
data class LocationDto(
    @SerializedName("child_device_id")
    val childDeviceId: String,
    @SerializedName("latitude")
    val latitude: Double,
    @SerializedName("longitude")
    val longitude: Double,
    @SerializedName("accuracy")
    val accuracy: Float,
    @SerializedName("timestamp")
    val timestamp: String // ISO 8601 format
)

