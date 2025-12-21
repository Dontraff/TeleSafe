package com.telesafe.sentinel.parentcontrol.domain.model

import java.util.Date

/**
 * Модель местоположения устройства
 */
data class Location(
    val id: Long = 0,
    val latitude: Double,
    val longitude: Double,
    val accuracy: Float,
    val timestamp: Date,
    val address: String? = null,
    val synced: Boolean = false
)

