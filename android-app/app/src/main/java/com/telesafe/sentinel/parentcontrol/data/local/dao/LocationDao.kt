package com.telesafe.sentinel.parentcontrol.data.local.dao

import androidx.room.*
import com.telesafe.sentinel.parentcontrol.data.local.entities.LocationEntity
import kotlinx.coroutines.flow.Flow

/**
 * DAO для работы с местоположениями
 */
@Dao
interface LocationDao {
    @Query("SELECT * FROM locations ORDER BY timestamp DESC")
    fun getAllLocations(): Flow<List<LocationEntity>>

    @Query("SELECT * FROM locations WHERE timestamp >= :startTime AND timestamp <= :endTime ORDER BY timestamp DESC")
    fun getLocationsByTimeRange(startTime: Long, endTime: Long): Flow<List<LocationEntity>>

    @Query("SELECT * FROM locations WHERE synced = 0 ORDER BY timestamp ASC LIMIT :limit")
    suspend fun getUnsyncedLocations(limit: Int = 100): List<LocationEntity>

    @Query("SELECT * FROM locations ORDER BY timestamp DESC LIMIT 1")
    suspend fun getLastLocation(): LocationEntity?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertLocation(location: LocationEntity): Long

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertLocations(locations: List<LocationEntity>)

    @Update
    suspend fun updateLocation(location: LocationEntity)

    @Query("UPDATE locations SET synced = 1 WHERE id IN (:ids)")
    suspend fun markAsSynced(ids: List<Long>)

    @Query("DELETE FROM locations WHERE timestamp < :beforeTime")
    suspend fun deleteOldLocations(beforeTime: Long)

    @Query("DELETE FROM locations")
    suspend fun deleteAllLocations()
}

