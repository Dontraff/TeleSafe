package com.telesafe.sentinel.parentcontrol.data.local.entities

import androidx.room.Entity
import androidx.room.PrimaryKey

/**
 * Entity для хранения местоположений в локальной БД
 */
@Entity(tableName = "locations")
data class LocationEntity(
    @PrimaryKey(autoGenerate = true)
    val id: Long = 0,
    val latitude: Double,
    val longitude: Double,
    val accuracy: Float,
    val timestamp: Long,
    val address: String? = null,
    val synced: Boolean = false
)

